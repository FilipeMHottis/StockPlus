# Database Model

> Versão: 1.1
>
> SGBD alvo: **PostgreSQL**
>
> Implementação SQL: [database/init/01_schema.sql](database/init/01_schema.sql) (schema em `snake_case` plural), [database/init/02_essential_seed.sql](database/init/02_essential_seed.sql) (dados essenciais) e [database/seeds/test_data.sql](database/seeds/test_data.sql) (dados fictícios de teste). Veja o guia de execução em [database/README.md](database/README.md).
>
> Este documento define todas as tabelas do banco de dados, seu propósito, relações, constraints e campos usados pelo Sistema de Gestão de Vendas (Stock Plus).

---

## Padrões (Standards)

### Primary Key

Salvo em tabelas associativas puras (ex.: `ProductTag`), cada tabela usa:

| Field | Type | Constraints |
|-------|------|-------------|
| id    | UUID | PRIMARY KEY |

### Campos Padrões e Política de Exclusão

- **Tabelas de cadastro/configuração** (`Category`, `PriceTier`, `CategoryPrice`, `Product`, `Tag`, `Customer`, `PaymentMethod`, `OrderStatus`, `StockMovementReason`, `User`) utilizam `active BOOLEAN NOT NULL DEFAULT true`, `created_at TIMESTAMP NOT NULL` e `updated_at TIMESTAMP NOT NULL`.
- **Soft Delete:** Registros referenciados por vendas, movimentações ou auditoria não devem ser removidos fisicamente (`DELETE`); devem ser inativados com `active = false`.
- **Tabelas transacionais/imutáveis ou associativas** (`SaleOrder`, `SaleOrderPayment`, `OrderItem`, `StockMovement`, `AuditLog`, `ProductTag`, `Setting`) declaram explicitamente seus campos de controle temporal (`created_at` / `updated_at`) e não utilizam `active` quando o ciclo de vida é controlado por status (`OrderStatus`) ou por imutabilidade de histórico.

---

## Category

### Descrição - Category

Representa a categoria comercial de um produto.

Exemplos:

- Tradicional
- Gourmet
- Recheado
- Light
- Alcoólico
- Napolitano

O preço de venda **NÃO** é armazenado na tabela `Product`. Os preços pertencem à `Category` combinada com `PriceTier`.

### Relacionamentos - Category

- `Category (1) ------ (N) Product`
- `Category (1) ------ (N) CategoryPrice`
- `Category (1) ------ (N) OrderItem` (snapshot histórico da categoria no item vendido)

### Campos - Category

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| name | VARCHAR(100) | NOT NULL, UNIQUE | Nome da categoria |
| description | TEXT | NULL | Descrição opcional |
| color | VARCHAR(20) | NULL | Cor para exibição na UI |
| icon | VARCHAR(100) | NULL | Ícone para exibição na UI |
| display_order | INTEGER | NOT NULL DEFAULT 0 | Ordem de exibição |
| active | BOOLEAN | NOT NULL DEFAULT true | Registro ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## PriceTier

### Descrição - PriceTier

Define faixas de quantidade usadas para calcular preços de venda de acordo com a quantidade total do pedido.

Exemplo:

| minimum_quantity | maximum_quantity | Faixa |
|------------------|------------------|-------|
| 1 | 19 | 1 - 19 unidades |
| 20 | 49 | 20 - 49 unidades |
| 50 | NULL | 50+ unidades |

**Regras de integridade:**

- `minimum_quantity >= 1`.
- Quando preenchido, `maximum_quantity >= minimum_quantity`.
- Apenas a última faixa (aberta) deve possuir `maximum_quantity IS NULL`.
- As faixas ativas não podem se sobrepor nem deixar lacunas entre quantidades inteiras consecutivas.

### Relacionamentos - PriceTier

- `PriceTier (1) ------ (N) CategoryPrice`
- `PriceTier (1) ------ (N) OrderItem` (snapshot histórico da faixa aplicada)

### Campos - PriceTier

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| minimum_quantity | INTEGER | NOT NULL, CHECK (>= 1) | Quantidade mínima da faixa |
| maximum_quantity | INTEGER | NULL, CHECK (>= minimum_quantity) | Quantidade máxima (`NULL` para faixa aberta) |
| display_order | INTEGER | NOT NULL DEFAULT 0 | Ordem de exibição |
| active | BOOLEAN | NOT NULL DEFAULT true | Faixa ativa |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## CategoryPrice

### Descrição - CategoryPrice

Armazena o preço de venda de uma `Category` para um `PriceTier` específico.

### Relacionamentos - CategoryPrice

- `Category (1) ------ (N) CategoryPrice`
- `PriceTier (1) ------ (N) CategoryPrice`

### Campos - CategoryPrice

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| category_id | UUID | NOT NULL, FK -> Category(id) | Categoria |
| price_tier_id | UUID | NOT NULL, FK -> PriceTier(id) | Faixa de preço |
| price | DECIMAL(10,2) | NOT NULL, CHECK (>= 0) | Preço unitário de venda |
| active | BOOLEAN | NOT NULL DEFAULT true | Registro ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

**Constraints adicionais:**

- `UNIQUE (category_id, price_tier_id)`

---

## Product

### Descrição - Product

Representa cada sabor/produto vendido.

Os produtos não armazenam preços de venda, apenas o custo unitário (`unit_cost`) e o saldo de estoque (`stock_quantity`).

**Regra de estoque:**

- O campo `stock_quantity` deve ser atualizado exclusivamente em conjunto com a criação de um registro em `StockMovement`, dentro da mesma transação de banco de dados (com lock de linha `SELECT ... FOR UPDATE` para evitar condições de corrida).

### Relacionamentos - Product

- `Category (1) ------ (N) Product`
- `Product (N) ------ (N) Tag` (via `ProductTag`)
- `Product (1) ------ (N) StockMovement`
- `Product (1) ------ (N) OrderItem`

### Campos - Product

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| category_id | UUID | NOT NULL, FK -> Category(id) | Categoria comercial |
| name | VARCHAR(150) | NOT NULL | Nome do produto/sabor |
| description | TEXT | NULL | Descrição opcional |
| barcode | VARCHAR(100) | NULL, UNIQUE (parcial `WHERE barcode IS NOT NULL`) | Código de barras opcional |
| unit_cost | DECIMAL(10,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Custo unitário atual |
| stock_quantity | INTEGER | NOT NULL DEFAULT 0 | Saldo atual em estoque |
| image | TEXT | NULL | Caminho/URL da imagem |
| display_order | INTEGER | NOT NULL DEFAULT 0 | Ordem de exibição |
| active | BOOLEAN | NOT NULL DEFAULT true | Produto ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## Tag

### Descrição - Tag

Palavras-chave usadas para organizar e buscar produtos.

Exemplos:

- Sem Açúcar
- Sem Lactose
- Promoção

### Relacionamentos - Tag

- `Tag (N) ------ (N) Product` (via `ProductTag`)

### Campos - Tag

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| name | VARCHAR(80) | NOT NULL, UNIQUE | Nome da tag |
| description | TEXT | NULL | Descrição opcional |
| active | BOOLEAN | NOT NULL DEFAULT true | Tag ativa |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## ProductTag

### Descrição - ProductTag

Tabela associativa muitos-para-muitos entre `Product` e `Tag`.

### Relacionamentos - ProductTag

- `Product (1) ------ (N) ProductTag`
- `Tag (1) ------ (N) ProductTag`

### Campos - ProductTag

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| product_id | UUID | PK, FK -> Product(id) | Produto |
| tag_id | UUID | PK, FK -> Tag(id) | Tag |
| created_at | TIMESTAMP | NOT NULL | Data da associação |

**Primary Key:** `(product_id, tag_id)`

---

## Customer

### Descrição - Customer

Armazena informações do cliente.

O vínculo de cliente em uma venda é **opcional** (`SaleOrder.customer_id NULL`), garantindo agilidade no atendimento de balcão quando o cliente não deseja se identificar ou informar CPF/documento.

### Relacionamentos - Customer

- `Customer (1) ------ (N) SaleOrder`

### Campos - Customer

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| name | VARCHAR(150) | NOT NULL | Nome do cliente |
| phone | VARCHAR(30) | NULL | Telefone opcional |
| email | VARCHAR(150) | NULL | E-mail opcional |
| notes | TEXT | NULL | Observações opcionais |
| document | VARCHAR(30) | NULL | CPF/CNPJ opcional |
| active | BOOLEAN | NOT NULL DEFAULT true | Cliente ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## PaymentMethod

### Descrição - PaymentMethod

Armazena todos os métodos de pagamento disponíveis (ex.: Dinheiro, Pix, Cartão de Débito, Cartão de Crédito).

Permite que as taxas de transação sejam calculadas automaticamente e registradas como snapshot em `SaleOrderPayment` no momento da venda.

### Relacionamentos - PaymentMethod

- `PaymentMethod (1) ------ (N) SaleOrderPayment`

### Campos - PaymentMethod

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| name | VARCHAR(80) | NOT NULL, UNIQUE | Nome da forma de pagamento |
| percentage_fee | DECIMAL(5,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Taxa percentual (%) |
| fixed_fee | DECIMAL(10,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Taxa fixa em R$ |
| settlement_days | INTEGER | NOT NULL DEFAULT 0, CHECK (>= 0) | Prazo de recebimento em dias |
| color | VARCHAR(20) | NULL | Cor para UI |
| icon | VARCHAR(100) | NULL | Ícone para UI |
| display_order | INTEGER | NOT NULL DEFAULT 0 | Ordem de exibição |
| active | BOOLEAN | NOT NULL DEFAULT true | Método ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## OrderStatus

### Descrição - OrderStatus

Define todos os status possíveis de um pedido.

Exemplos:

- Open
- Finished
- Cancelled

### Relacionamentos - OrderStatus

- `OrderStatus (1) ------ (N) SaleOrder`

### Campos - OrderStatus

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| name | VARCHAR(50) | NOT NULL, UNIQUE | Nome do status |
| color | VARCHAR(20) | NULL | Cor para UI |
| icon | VARCHAR(100) | NULL | Ícone para UI |
| display_order | INTEGER | NOT NULL DEFAULT 0 | Ordem de exibição |
| active | BOOLEAN | NOT NULL DEFAULT true | Status ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## SaleOrder

### Descrição - SaleOrder

Representa uma venda.

- O cliente (`customer_id`) é **opcional** (`NULL` permitido para vendas rápidas de balcão).
- Os pagamentos são registrados na tabela `SaleOrderPayment`, permitindo **múltiplas formas de pagamento** em uma mesma venda (ex.: parte em Pix + parte em Cartão).
- `discount` e `surcharge` representam valores monetários (R$).
- `total_amount` corresponde a `subtotal - discount + surcharge`.

### Relacionamentos - SaleOrder

- `Customer (1) ------ (N) SaleOrder` (opcional)
- `User (1) ------ (N) SaleOrder`
- `OrderStatus (1) ------ (N) SaleOrder`
- `SaleOrder (1) ------ (N) OrderItem`
- `SaleOrder (1) ------ (N) SaleOrderPayment`
- `SaleOrder (1) ------ (N) StockMovement` (opcional, para baixas e estornos do pedido)

### Campos - SaleOrder

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| customer_id | UUID | NULL, FK -> Customer(id) | Cliente opcional |
| user_id | UUID | NOT NULL, FK -> User(id) | Operador responsável |
| order_status_id | UUID | NOT NULL, FK -> OrderStatus(id) | Status do pedido |
| total_quantity | INTEGER | NOT NULL, CHECK (> 0) | Soma das quantidades dos itens |
| subtotal | DECIMAL(10,2) | NOT NULL, CHECK (>= 0) | Soma dos subtotais dos itens |
| discount | DECIMAL(10,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Desconto em R$ |
| surcharge | DECIMAL(10,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Acréscimo em R$ |
| total_amount | DECIMAL(10,2) | NOT NULL, CHECK (>= 0) | Valor final da venda (`subtotal - discount + surcharge`) |
| total_fee_amount | DECIMAL(10,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Soma das taxas dos pagamentos |
| notes | TEXT | NULL | Observações opcionais |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## SaleOrderPayment

### Descrição - SaleOrderPayment

Armazena cada parcela/forma de pagamento utilizada em uma `SaleOrder`, permitindo pagamento dividido em múltiplos métodos (ex.: Pix + Cartão, Dinheiro + Pix).

Registra também o **snapshot das taxas e prazo** vigentes no `PaymentMethod` no momento da venda, garantindo que alterações futuras nas taxas não distorçam relatórios históricos.

**Regras de integridade:**

- Quando o pedido estiver finalizado (`Finished`), a soma de `amount` de todos os `SaleOrderPayment` do pedido deve ser exatamente igual a `SaleOrder.total_amount`.
- `fee_amount = (amount * percentage_fee / 100) + fixed_fee`.
- `net_amount = amount - fee_amount`.

### Relacionamentos - SaleOrderPayment

- `SaleOrder (1) ------ (N) SaleOrderPayment`
- `PaymentMethod (1) ------ (N) SaleOrderPayment`

### Campos - SaleOrderPayment

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| order_id | UUID | NOT NULL, FK -> SaleOrder(id) | Pedido associado |
| payment_method_id | UUID | NOT NULL, FK -> PaymentMethod(id) | Forma de pagamento utilizada |
| amount | DECIMAL(10,2) | NOT NULL, CHECK (> 0) | Valor pago nesta forma |
| percentage_fee | DECIMAL(5,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Snapshot da taxa percentual (%) |
| fixed_fee | DECIMAL(10,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Snapshot da taxa fixa em R$ |
| fee_amount | DECIMAL(10,2) | NOT NULL DEFAULT 0, CHECK (>= 0) | Valor total da taxa calculada |
| net_amount | DECIMAL(10,2) | NOT NULL | Valor líquido (`amount - fee_amount`) |
| settlement_days | INTEGER | NOT NULL DEFAULT 0, CHECK (>= 0) | Snapshot do prazo de recebimento |
| created_at | TIMESTAMP | NOT NULL | Data de registro |

---

## OrderItem

### Descrição - OrderItem

Produtos vendidos em um pedido.

O preço unitário (`unit_price`) é calculado automaticamente de acordo com a `Category` do produto e o `PriceTier` correspondente ao `total_quantity` do pedido.

Armazena snapshots históricos (`category_id`, `price_tier_id`, `unit_cost`, `unit_price`) para preservar relatórios de faturamento e margem mesmo após alterações futuras no cadastro de produtos ou preços.

### Relacionamentos - OrderItem

- `SaleOrder (1) ------ (N) OrderItem`
- `Product (1) ------ (N) OrderItem`
- `Category (1) ------ (N) OrderItem`
- `PriceTier (1) ------ (N) OrderItem`

### Campos - OrderItem

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| order_id | UUID | NOT NULL, FK -> SaleOrder(id) | Pedido |
| product_id | UUID | NOT NULL, FK -> Product(id) | Produto vendido |
| category_id | UUID | NOT NULL, FK -> Category(id) | Snapshot da categoria aplicada |
| price_tier_id | UUID | NOT NULL, FK -> PriceTier(id) | Snapshot da faixa de preço aplicada |
| quantity | INTEGER | NOT NULL, CHECK (> 0) | Quantidade vendida |
| unit_cost | DECIMAL(10,2) | NOT NULL, CHECK (>= 0) | Snapshot do custo unitário na data da venda |
| unit_price | DECIMAL(10,2) | NOT NULL, CHECK (>= 0) | Preço unitário praticado |
| subtotal | DECIMAL(10,2) | NOT NULL, CHECK (>= 0) | `quantity * unit_price` |
| created_at | TIMESTAMP | NOT NULL | Data de criação |

---

## StockMovementReason

### Descrição - StockMovementReason

Define os motivos de movimentação de estoque e se o movimento é de entrada (`ENTRY`) ou saída (`EXIT`).

Exemplos:

- Production (`ENTRY`, `affects_stock = true`)
- Sale (`EXIT`, `affects_stock = true`)
- Order Cancellation (`ENTRY`, `affects_stock = true`)
- Loss (`EXIT`, `affects_stock = true`)
- Tasting (`EXIT`, `affects_stock = true`)
- Internal Consumption (`EXIT`, `affects_stock = true`)
- Stock Adjustment Entry (`ENTRY`, `affects_stock = true`)
- Stock Adjustment Exit (`EXIT`, `affects_stock = true`)

### Relacionamentos - StockMovementReason

- `StockMovementReason (1) ------ (N) StockMovement`

### Campos - StockMovementReason

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| name | VARCHAR(80) | NOT NULL, UNIQUE | Nome do motivo |
| movement_type | ENUM(ENTRY, EXIT) | NOT NULL | Direção da movimentação |
| affects_stock | BOOLEAN | NOT NULL DEFAULT true | Se altera `Product.stock_quantity` |
| display_order | INTEGER | NOT NULL DEFAULT 0 | Ordem de exibição |
| active | BOOLEAN | NOT NULL DEFAULT true | Motivo ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## StockMovement

### Descrição - StockMovement

Armazena toda mudança de estoque de forma **imutável** (não deve ser editada ou excluída; correções devem gerar um novo movimento compensatório).

Nenhuma alteração em `Product.stock_quantity` deve acontecer sem criar um `StockMovement`. Quando originada de uma venda ou cancelamento de venda, deve referenciar `sale_order_id`.

### Relacionamentos - StockMovement

- `Product (1) ------ (N) StockMovement`
- `User (1) ------ (N) StockMovement`
- `StockMovementReason (1) ------ (N) StockMovement`
- `SaleOrder (1) ------ (N) StockMovement` (opcional)

### Campos - StockMovement

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| product_id | UUID | NOT NULL, FK -> Product(id) | Produto movimentado |
| user_id | UUID | NOT NULL, FK -> User(id) | Usuário responsável |
| stock_movement_reason_id | UUID | NOT NULL, FK -> StockMovementReason(id) | Motivo da movimentação |
| sale_order_id | UUID | NULL, FK -> SaleOrder(id) | Pedido relacionado (quando aplicável) |
| quantity | INTEGER | NOT NULL, CHECK (> 0) | Quantidade movimentada (sempre positiva; sinal vem de `movement_type`) |
| notes | TEXT | NULL | Observações opcionais |
| created_at | TIMESTAMP | NOT NULL | Data da movimentação |

---

## User

### Descrição - User

Usuário do sistema.

Senhas devem ser armazenadas exclusivamente como hash forte (ex.: Argon2id ou bcrypt) em `password_hash`.

### Relacionamentos - User

- `User (1) ------ (N) SaleOrder`
- `User (1) ------ (N) StockMovement`
- `User (1) ------ (N) AuditLog`

### Campos - User

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| name | VARCHAR(150) | NOT NULL | Nome completo |
| username | VARCHAR(80) | NOT NULL, UNIQUE | Login único |
| password_hash | TEXT | NOT NULL | Hash seguro da senha |
| role | ENUM(ADMIN, MANAGER, OPERATOR) | NOT NULL | Papel/nível de acesso |
| active | BOOLEAN | NOT NULL DEFAULT true | Usuário ativo |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

---

## Setting

### Descrição - Setting

Armazena as configurações globais do sistema.

Nenhuma alteração no código-fonte deve ser necessária para valores configuráveis.

### Relacionamentos - Setting

None

### Campos - Setting

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| category | VARCHAR(80) | NOT NULL | Grupo da configuração |
| key | VARCHAR(100) | NOT NULL | Chave identificadora |
| value | TEXT | NOT NULL | Valor armazenado |
| value_type | ENUM(STRING, INTEGER, DECIMAL, BOOLEAN, JSON) | NOT NULL | Tipo para parsing no backend |
| description | TEXT | NULL | Descrição da configuração |
| editable | BOOLEAN | NOT NULL DEFAULT true | Se pode ser editada via UI |
| created_at | TIMESTAMP | NOT NULL | Data de criação |
| updated_at | TIMESTAMP | NOT NULL | Data de atualização |

**Constraints adicionais:**

- `UNIQUE (category, key)`

---

## AuditLog

### Descrição - AuditLog

Armazena todas as modificações importantes feitas no sistema de forma **imutável**.

Usado para identificar quem mudou o quê e quando. `user_id` pode ser `NULL` apenas quando a alteração for originada por rotina automática do sistema ou seed inicial.

### Relacionamentos - AuditLog

- `User (1) ------ (N) AuditLog` (opcional para rotinas de sistema)

### Campos - AuditLog

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Identificador único |
| user_id | UUID | NULL, FK -> User(id) | Usuário que executou a ação |
| table_name | VARCHAR(100) | NOT NULL | Nome da tabela afetada |
| record_id | UUID | NOT NULL | ID do registro afetado |
| action | ENUM(INSERT, UPDATE, DELETE) | NOT NULL | Tipo de operação |
| old_data | JSONB | NULL | Estado anterior (`NULL` em `INSERT`) |
| new_data | JSONB | NULL | Novo estado (`NULL` em `DELETE`) |
| created_at | TIMESTAMP | NOT NULL | Data/hora do evento |

---

## Resumo do Relacionamento

```text
Category
├── Product
├── CategoryPrice
└── OrderItem

PriceTier
├── CategoryPrice
└── OrderItem

Product
├── ProductTag
├── StockMovement
└── OrderItem

Tag
└── ProductTag

Customer (opcional na venda)
└── SaleOrder

OrderStatus
└── SaleOrder

SaleOrder
├── OrderItem
├── SaleOrderPayment
└── StockMovement (opcional)

PaymentMethod
└── SaleOrderPayment

StockMovementReason
└── StockMovement

User
├── SaleOrder
├── StockMovement
└── AuditLog
```
