# 🗄️ Stock Plus - Banco de Dados (PostgreSQL)

Scripts de criação do schema e dados do banco **PostgreSQL 16**, seguindo a especificação oficial de [../database.md](../database.md).

A orquestração com Docker fica na raiz do projeto ([../docker-compose.yml](../docker-compose.yml)).

---

## 📁 Estrutura

```text
database/
├── .gitignore
├── README.md
├── requirements-test.txt      # Dependências Python para testes do banco
├── init/
│   ├── 01_schema.sql          # Extensões, ENUMs, 17 tabelas, constraints, índices e triggers
│   └── 02_essential_seed.sql  # Apenas dados essenciais (OrderStatus e motivos automáticos)
├── seeds/
│   └── test_data.sql          # Dados fictícios completos para ambiente de testes
└── tests/
    ├── conftest.py                            # Conexão via .env.test e isolamento por rollback
    ├── test_01_schema_structure.py            # Valida 17 tabelas, colunas, ENUMs, índices e triggers
    ├── test_02_seed_and_constraints.py        # Valida seeds, constraints e triggers de integridade
    └── test_03_sales_and_stock_operations.py  # Simula venda sem cliente, pagamento múltiplo e estorno
```

---

## 🚀 Modo de Usar (na raiz do projeto)

Existem **dois modos independentes** para iniciar o banco de dados (os scripts em `scripts/` funcionam automaticamente tanto com **Docker** quanto com **Podman**):

| Modo | Comando (Docker) | Script Windows | Script Linux/macOS | Porta | Banco |
| :--- | :--- | :--- | :--- | :---: | :--- |
| 🟢 **Init Normal** | `docker compose up -d postgres` | `./scripts/windows/db-init.ps1` | `./scripts/linux/db-init.sh` | `5432` | `stockplus` |
| 🧪 **Teste** | `docker compose --env-file .env.test --profile test up -d postgres-test` | `./scripts/windows/db-test.ps1` | `./scripts/linux/db-test.sh` | `5433` | `stockplus_test` |

### 1️⃣ Modo Normal (`init`)

Sobe o banco limpo apenas com o schema e os dados estruturais indispensáveis (`Open`, `Finished`, `Cancelled`, `Sale` e `Order Cancellation`):

1. *(Opcional)* Crie `.env` na raiz a partir de [../.env.example](../.env.example) para customizar credenciais/porta.
2. Execute:
   ```bash
   docker compose up -d postgres
   ```
3. Para apagar o volume e recriar do zero em desenvolvimento:
   - Windows: `./scripts/windows/db-init.ps1 -Reset`
   - Linux/macOS: `./scripts/linux/db-init.sh --reset`

**Credenciais padrão (`.env.example`):**
- **Host:** `localhost` | **Porta:** `5432`
- **Database:** `stockplus` | **User:** `stockplus` | **Password:** `stockplus_dev_password`

### 2️⃣ Modo de Teste (`test`)

Sobe um banco totalmente isolado (volume `stockplus_test_pgdata` na porta `5433`) usando o arquivo [../.env.test](../.env.test) já configurado, executando em sequência:
1. `01_schema.sql` (estrutura completa)
2. `02_essential_seed.sql` (status e motivos essenciais)
3. `99_test_data.sql` (espelho de [seeds/test_data.sql](seeds/test_data.sql) com dados fictícios)

Execute:
```bash
docker compose --env-file .env.test --profile test up -d postgres-test
```

Para limpar o banco de teste e recarregar os dados fictícios do zero:
- Windows: `./scripts/windows/db-test.ps1 -Reset`
- Linux/macOS: `./scripts/linux/db-test.sh --reset`

**Credenciais padrão (`.env.test`):**
- **Host:** `localhost` | **Porta:** `5433`
- **Database:** `stockplus_test` | **User:** `stockplus_test` | **Password:** `stockplus_test_password`

> **💡 Dica:** No PostgreSQL em Docker, os scripts de `/docker-entrypoint-initdb.d` rodam apenas na primeira criação do volume. Se alterar qualquer arquivo `.sql`, use `-Reset` (Windows) ou `--reset` (Linux/macOS) para recriar o banco.

---

## 🔍 Verificando o Banco em Execução

```bash
# Listar tabelas no banco normal
docker compose exec postgres psql -U stockplus -d stockplus -c "\dt"

# Listar tabelas e vendas fictícias no banco de teste
docker compose --profile test exec postgres-test psql -U stockplus_test -d stockplus_test -c "\dt"
docker compose --profile test exec postgres-test psql -U stockplus_test -d stockplus_test -c "SELECT id, total_quantity, total_amount, total_fee_amount FROM sale_orders;"
```

---

## 🧪 Testes Automatizados em Python (`database/tests/`)

A pasta `database/tests/` contém testes em **Python (`pytest` + `pg8000`)** que se conectam exclusivamente ao banco de teste (`.env.test`, porta `5433`) e usam `ROLLBACK` automático ao final de cada teste para não alterar os dados iniciais.

1. Execute o atalho que já sobe o banco de teste e roda o `pytest`:
   - Windows: `./scripts/windows/test/test-db.ps1`
   - Linux/macOS: `./scripts/linux/test/test-db.sh`
2. *(Primeira vez)* Se ainda não criou a `.venv` de testes do banco:
   ```powershell
   python -m venv database/.venv
   database/.venv/Scripts/python.exe -m pip install -r database/requirements-test.txt
   ```
3. Ou execute o `pytest` manualmente:
   ```powershell
   database/.venv/Scripts/python.exe -m pytest database/tests -v
   ```

---

## 🛠️ Inicialização Manual (PostgreSQL Local sem Docker)

Caso utilize PostgreSQL instalado diretamente na máquina:

```bash
psql -U postgres -c "CREATE DATABASE stockplus;"
psql -U postgres -d stockplus -f database/init/01_schema.sql
psql -U postgres -d stockplus -f database/init/02_essential_seed.sql

# Apenas se quiser popular dados fictícios de teste:
psql -U postgres -d stockplus -f database/seeds/test_data.sql
```

---

## 🗺️ Mapeamento de Tabelas (`database.md` → PostgreSQL)

Para seguir o padrão PostgreSQL/SQLAlchemy e evitar conflito com palavras reservadas (como `User`), as entidades do [../database.md](../database.md) foram criadas em `snake_case` plural:

| Entidade (`database.md`) | Tabela PostgreSQL |
| :--- | :--- |
| `Category` | `categories` |
| `PriceTier` | `price_tiers` |
| `CategoryPrice` | `category_prices` |
| `Product` | `products` |
| `Tag` | `tags` |
| `ProductTag` | `product_tags` |
| `Customer` | `customers` |
| `PaymentMethod` | `payment_methods` |
| `OrderStatus` | `order_statuses` |
| `User` | `users` |
| `SaleOrder` | `sale_orders` |
| `SaleOrderPayment` | `sale_order_payments` |
| `OrderItem` | `order_items` |
| `StockMovementReason` | `stock_movement_reasons` |
| `StockMovement` | `stock_movements` |
| `Setting` | `settings` |
| `AuditLog` | `audit_logs` |
