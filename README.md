# Stock Plus

Sistema de gestão de vendas e controle de estoque desenvolvido para operações de pequeno porte.

O projeto foi desenvolvido com foco em **simplicidade, velocidade, automação e facilidade de manutenção**, evitando funcionalidades desnecessárias para o negócio.

---

## Objetivo

O Stock Plus é um sistema de vendas voltado principalmente para comercialização em quantidade.

O sistema possui como principais objetivos:

- Gerenciar produtos e categorias.
- Controlar estoque com rastreabilidade completa.
- Registrar vendas de forma ágil (com cliente opcional e múltiplas formas de pagamento).
- Calcular preços automaticamente de acordo com a quantidade total da venda.
- Gerenciar diferentes formas de pagamento e suas taxas.
- Controlar clientes (quando identificados).
- Registrar movimentações de estoque.
- Registrar alterações importantes através de auditoria.
- Disponibilizar o sistema em diferentes plataformas.

---

## Plataformas e Tecnologias

### Aplicação Cliente

A aplicação será desenvolvida utilizando **Flutter** e terá suporte para:

- Windows
- Linux
- Android

### Backend

O backend será desenvolvido em **Python com FastAPI**, executado em um computador **Linux**, e será responsável pelas regras de negócio, autenticação e comunicação entre a aplicação e o banco de dados.

### Banco de Dados

O sistema utilizará **PostgreSQL**, aproveitando suporte nativo a `UUID`, `ENUM`, `JSONB`, transações ACID e constraints de integridade.

---

## Arquitetura

O projeto utiliza uma arquitetura separando a aplicação cliente do backend:

```text
┌──────────────────────────────┐
│          Flutter App         │
│                              │
│ Windows │ Linux │ Android    │
└──────────────┬───────────────┘
               │
               │ REST API (HTTPS/JSON)
               ▼
┌──────────────────────────────┐
│     Backend (FastAPI)        │
│                              │
│ Regras de negócio            │
│ Autenticação                 │
│ Estoque                      │
│ Vendas                       │
│ Configurações                │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│     Database (PostgreSQL)    │
└──────────────────────────────┘
```

---

## Estrutura do Projeto

> **Nota:** Esta estrutura representa a organização inicial do projeto. Os arquivos de código-fonte e configuração (`main.py`, `pyproject.toml`, `main.dart`) serão criados nas próximas etapas.

```text
STOCK-PLUS/
│
├── .gitignore
├── README.md
├── database.md
│
├── backend/
│   ├── .gitignore
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── pyproject.toml
│   └── README.md
│
├── app/
│   ├── .gitignore
│   ├── lib/
│   │   ├── core/
│   │   ├── data/
│   │   ├── models/
│   │   ├── services/
│   │   ├── features/
│   │   └── main.dart
│   │
│   ├── test/
│   ├── android/
│   ├── linux/
│   └── windows/
│
├── docs/
│   ├── architecture/
│   └── api/
│
└── scripts/
```

---

## Banco de Dados

A estrutura do banco de dados está documentada em:

`database.md`

O arquivo define:

- Tabelas, tipos e constraints (`NOT NULL`, `UNIQUE`, `CHECK`, `DEFAULT`).
- Relacionamentos e chaves estrangeiras.
- Estrutura de preços por categoria e faixa de quantidade.
- Pagamentos múltiplos por venda e snapshot histórico de taxas/custos.
- Controle de estoque e vínculo com pedidos.
- Auditoria e configurações globais.

O `database.md` deve ser considerado a referência oficial para o modelo de dados do sistema.

---

## Principais Recursos

### Produtos

- Cadastro de produtos.
- Categorias.
- Código de barras opcional.
- Descrição e imagem opcionais.
- Tags.
- Custo unitário (`unit_cost`).
- Controle de estoque.

### Vendas

- Registro rápido de vendas (cliente opcional para agilidade no atendimento).
- Venda de múltiplos produtos.
- Cálculo automático de preços por faixa de quantidade total do pedido.
- Descontos e acréscimos em valor monetário.
- **Múltiplas formas de pagamento** em uma mesma venda (ex.: Pix + Cartão, Dinheiro + Pix).
- Cálculo automático e registro histórico das taxas de pagamento.

### Preços

Os preços são definidos por categoria e pela quantidade total da venda.

Exemplo:

```text
1 - 19 unidades
20 - 49 unidades
50+ unidades
```

A quantidade total da venda determina a faixa de preço utilizada para os produtos.

### Estoque

O estoque possui:

- Saldo atual por produto.
- Histórico imutável de movimentações.
- Motivos de movimentação (produção, venda, cancelamento, perda, degustação, consumo interno, ajustes).
- Vínculo opcional com o pedido (`SaleOrder`) para rastreabilidade de baixas e estornos.
- Registro do usuário responsável pela movimentação.

### Auditoria

Alterações importantes realizadas no sistema são registradas através da tabela `AuditLog`.

---

## Princípios do Projeto

O desenvolvimento do Stock Plus segue alguns princípios:

### Simplicidade

Não adicionar funcionalidades sem uma necessidade real.

### Especialização

O sistema deve ser otimizado para o fluxo real do negócio, em vez de tentar funcionar como um ERP genérico.

### Manutenção

O código deve permanecer organizado e fácil de modificar.

### Segurança

Operações importantes devem possuir autenticação e rastreabilidade.

### Automação

Sempre que uma informação puder ser calculada automaticamente, o sistema deve evitar trabalho manual.

---

## Status do Projeto

🚧 Em desenvolvimento

### Atualmente

- [x] Definição inicial do modelo de banco de dados
- [x] Definição das tabelas principais e relacionamentos
- [x] Revisão do modelo (cliente opcional, pagamento múltiplo, snapshots históricos)
- [x] Estrutura inicial do projeto
- [ ] Configuração do backend (Python + FastAPI)
- [ ] Configuração do banco de dados (PostgreSQL + Alembic)
- [ ] Estrutura inicial do Flutter
- [ ] Sistema de autenticação
- [ ] Cadastro de produtos
- [ ] Controle de estoque
- [ ] Sistema de vendas
- [ ] Relatórios

---

## Documentação

| Documento | Descrição |
|-----------|-----------|
| `README.md` | Visão geral do projeto |
| `database.md` | Modelo e relacionamentos do banco de dados |

---

## Licença

Projeto privado.
