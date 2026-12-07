# 📦 Stock Plus

> Sistema de gestão de vendas e controle de estoque desenvolvido para operações de pequeno porte.

O projeto foi desenvolvido com foco em **simplicidade, velocidade, automação e facilidade de manutenção**, evitando funcionalidades desnecessárias para o negócio.

---

## 📸 Demonstração

> Espaço reservado para imagens, GIFs e vídeos de apresentação do sistema. Basta salvar os arquivos em `docs/media/` e descomentar os blocos abaixo.

### 🖼️ Capturas de Tela

| Tela de Vendas (PDV) | Gestão de Estoque |
| :---: | :---: |
| *Espaço reservado para foto (`docs/media/pdv-vendas.png`)* | *Espaço reservado para foto (`docs/media/estoque.png`)* |
<!--
| ![Tela de Vendas](docs/media/pdv-vendas.png) | ![Gestão de Estoque](docs/media/estoque.png) |
-->

### 🎞️ GIF — Fluxo de Venda Rápida

> *Espaço reservado para GIF animado (`docs/media/venda-rapida.gif`)*
<!--
![Demonstração do fluxo de venda](docs/media/venda-rapida.gif)
-->

### 🎥 Vídeo Demonstrativo

> *Espaço reservado para vídeo (`docs/media/demo.mp4` ou link externo)*
<!--
https://github.com/usuario/repo/assets/video-demo.mp4
-->

---

## 🎯 Objetivo

O **Stock Plus** é um sistema de vendas voltado principalmente para **comercialização em quantidade**.

Principais objetivos:

- 🏷️ Gerenciar produtos, categorias e tags.
- 📊 Controlar saldo e movimentações de estoque com rastreabilidade.
- ⚡ Registrar vendas rapidamente (com **cliente opcional** e **múltiplas formas de pagamento**).
- 🧮 Calcular preços automaticamente de acordo com a quantidade total da venda.
- 💳 Gerenciar diferentes formas de pagamento e suas taxas.
- 👤 Controlar clientes (quando identificados).
- 📝 Registrar alterações importantes através de auditoria (`AuditLog`).
- 🖥️ Disponibilizar o sistema em múltiplas plataformas.

---

## 🛠️ Plataformas e Tecnologias

### 📱 Aplicação Cliente
Desenvolvida em **Flutter**, com suporte para:
- 🪟 **Windows**
- 🐧 **Linux**
- 🤖 **Android**

### ⚙️ Backend
Desenvolvido em **Python com FastAPI**, executado em servidor **Linux**, responsável pelas regras de negócio, autenticação, estoque, vendas e configurações.

### 🗄️ Banco de Dados
Utiliza **PostgreSQL 16** (orquestrado via **Docker Compose** na raiz do projeto), aproveitando suporte nativo a `UUID`, `ENUM`, `JSONB`, transações ACID e constraints de integridade.

---

## 🏗️ Arquitetura

O projeto separa a aplicação cliente do backend e do banco de dados:

```text
┌──────────────────────────────┐
│        📱 Flutter App        │
│                              │
│  Windows │ Linux │ Android   │
└──────────────┬───────────────┘
               │
               │ REST API (HTTPS/JSON)
               ▼
┌──────────────────────────────┐
│   ⚙️ Backend (FastAPI)       │
│                              │
│  • Regras de negócio         │
│  • Autenticação              │
│  • Estoque                   │
│  • Vendas                    │
│  • Configurações             │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│   🗄️ Database (PostgreSQL)   │
└──────────────────────────────┘
```

---

## 🚀 Modo de Usar

### 📋 Pré-requisitos

- **Docker** (com Docker Compose) ou **Podman** (com `podman compose`) — os scripts em `scripts/` detectam automaticamente qual runtime está instalado
- *Alternativamente:* PostgreSQL 16+ instalado localmente (veja instruções manuais em [database/README.md](database/README.md))

### 🔀 Modos disponíveis para o Banco de Dados

O [docker-compose.yml](docker-compose.yml) na raiz disponibiliza **dois ambientes independentes** (eles podem até rodar ao mesmo tempo sem conflito de porta ou volume):

| Modo | Serviço | Arquivo `.env` | Porta | Banco / Usuário | O que carrega na criação |
| :--- | :--- | :--- | :---: | :--- | :--- |
| 🟢 **Init Normal** | `postgres` | `.env` *(opcional, baseado em `.env.example`)* | `5432` | `stockplus` / `stockplus` | Schema completo (17 tabelas) + **apenas dados essenciais** (`Open`, `Finished`, `Cancelled`, `Sale`, `Order Cancellation`) |
| 🧪 **Teste** | `postgres-test` | `.env.test` *(já configurado)* | `5433` | `stockplus_test` / `stockplus_test` | Schema completo + dados essenciais + **dados fictícios completos** (`database/seeds/test_data.sql`) |

---

### 1️⃣ Subindo o Banco no Modo Normal (`init`)

Ideal para uso real ou desenvolvimento limpo sem dados fictícios:

1. *(Opcional)* Copie o modelo de variáveis para personalizar usuário, senha ou porta:
   ```bash
   cp .env.example .env
   ```
2. Inicie o container:
   ```bash
   docker compose up -d postgres
   ```
   **Ou usando os scripts em `scripts/`:**
   - **Windows (PowerShell):**
     ```powershell
     ./scripts/windows/db-init.ps1
     # Para apagar o volume e recriar do zero:
     ./scripts/windows/db-init.ps1 -Reset
     ```
   - **Linux / macOS:**
     ```bash
     ./scripts/linux/db-init.sh
     # Para apagar o volume e recriar do zero:
     ./scripts/linux/db-init.sh --reset
     ```

---

### 2️⃣ Subindo o Banco no Modo de Teste (`test`)

Ideal para testar consultas, APIs e regras de negócio usando o arquivo [.env.test](.env.test) já configurado com dados fictícios:

```bash
docker compose --env-file .env.test --profile test up -d postgres-test
```

**Ou usando os scripts em `scripts/`:**
- **Windows (PowerShell):**
  ```powershell
  ./scripts/windows/db-test.ps1
  # Para resetar o banco de teste e recarregar os dados fictícios do zero:
  ./scripts/windows/db-test.ps1 -Reset
  ```
- **Linux / macOS:**
  ```bash
  ./scripts/linux/db-test.sh
  # Para resetar o banco de teste e recarregar os dados fictícios do zero:
  ./scripts/linux/db-test.sh --reset
  ```

#### 🧪 O que vem no banco de teste (`database/seeds/test_data.sql`)
- 👥 **3 usuários fictícios:** `admin.teste` (`ADMIN`), `gerente.teste` (`MANAGER`) e `caixa.teste` (`OPERATOR`).
- 🏷️ **4 categorias e 3 faixas de preço:** `Tradicional`, `Gourmet`, `Recheado`, `Light` nas faixas `1-19`, `20-49` e `50+`.
- 🍦 **4 produtos e 3 tags:** com estoque inicial consistente e histórico de produção.
- 💳 **4 formas de pagamento:** `Dinheiro`, `Pix`, `Cartão de Débito` (1,99%) e `Cartão de Crédito` (4,99% + R$ 0,50).
- 🧾 **2 vendas de exemplo:** uma **venda rápida sem cliente** com **pagamento múltiplo (Pix + Débito)** na faixa `20-49`, e uma venda **com cliente e desconto** na faixa `1-19`.

---

### 🛠️ Comandos úteis do Docker

```bash
# Ver status dos containers
docker compose --profile test ps

# Acompanhar logs do banco normal ou de teste
docker compose logs -f postgres
docker compose --profile test logs -f postgres-test

# Acessar o psql no banco normal
docker compose exec postgres psql -U stockplus -d stockplus

# Acessar o psql no banco de teste
docker compose --profile test exec postgres-test psql -U stockplus_test -d stockplus_test

# Parar os containers mantendo os dados
docker compose --profile test down
```

---

## 📁 Estrutura do Projeto

> **Nota:** A estrutura de pastas e `.gitignore` já está criada. Os arquivos de código-fonte (`main.py`, `pyproject.toml`, `main.dart`) serão adicionados nas próximas etapas.

```text
STOCK-PLUS/
│
├── .env.example              # Modelo de variáveis do ambiente normal
├── .env.test                 # Variáveis pré-configuradas para o banco de teste
├── .gitignore
├── docker-compose.yml        # Orquestração Docker (postgres e postgres-test)
├── README.md
├── database.md
│
├── backend/                  # ⚙️ API Python + FastAPI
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
├── app/                      # 📱 Cliente Flutter (Windows, Linux, Android)
│   ├── .gitignore
│   ├── lib/
│   │   ├── core/
│   │   ├── data/
│   │   ├── models/
│   │   ├── services/
│   │   ├── features/
│   │   └── main.dart
│   ├── test/
│   ├── android/
│   ├── linux/
│   └── windows/
│
├── database/                 # 🗄️ Schemas SQL, seeds e testes Python
│   ├── .gitignore
│   ├── README.md
│   ├── requirements-test.txt
│   ├── init/
│   │   ├── 01_schema.sql
│   │   └── 02_essential_seed.sql
│   ├── seeds/
│   │   └── test_data.sql
│   └── tests/
│       ├── conftest.py
│       ├── test_01_schema_structure.py
│       ├── test_02_seed_and_constraints.py
│       └── test_03_sales_and_stock_operations.py
│
├── docs/                     # 📚 Documentação e mídia (prints/vídeos/GIFs)
│   ├── architecture/
│   ├── api/
│   └── media/
│
└── scripts/                  # ⚡ Atalhos organizados por SO (banco, backend e testes)
    ├── README.md
    ├── windows/
    │   ├── backend-start.ps1
    │   ├── db-init.ps1
    │   ├── db-test.ps1
    │   └── test/
    │       ├── test-all.ps1
    │       ├── test-backend.ps1
    │       └── test-db.ps1
    └── linux/
        ├── backend-start.sh
        ├── db-init.sh
        ├── db-test.sh
        └── test/
            ├── test-all.sh
            ├── test-backend.sh
            └── test-db.sh
```

---

## 🗄️ Banco de Dados

A modelagem oficial está documentada em [database.md](database.md) e implementada em SQL PostgreSQL na pasta `database/init/`:

- 📋 17 tabelas com `UUID`, `ENUM`s, `CHECK` constraints, índices e triggers.
- 💰 Estrutura de preços por categoria e faixa de quantidade.
- 💳 Pagamentos múltiplos por venda (`SaleOrderPayment`) e snapshot histórico de taxas/custos.
- 📦 Controle de estoque atômico com histórico imutável e vínculo opcional com `SaleOrder`.
- 🔍 Auditoria (`AuditLog`) e configurações globais (`Setting`).

---

## ✨ Principais Recursos

### 🏷️ Produtos
- Cadastro com categoria, tags, descrição e imagem opcionais.
- Código de barras opcional (`UNIQUE` parcial quando informado).
- Custo unitário (`unit_cost`) e saldo atual em estoque (`stock_quantity`).

### 🛒 Vendas
- **Atendimento ágil:** cliente opcional (`customer_id NULL`) para vendas rápidas de balcão.
- Venda de múltiplos produtos com cálculo automático de preços pela quantidade total do pedido.
- Descontos e acréscimos em valor monetário (R$).
- **Múltiplas formas de pagamento** em uma mesma venda (ex.: Pix + Cartão, Dinheiro + Pix).
- Cálculo automático e snapshot histórico das taxas de pagamento e custos.

### 📊 Preços por Faixa
Os preços são definidos por **categoria** e pela **quantidade total da venda**:

```text
 1 - 19 unidades
20 - 49 unidades
50+     unidades
```

### 📦 Estoque
- Saldo atual por produto atualizado de forma transacional.
- Histórico imutável de movimentações (`StockMovement`).
- Motivos configuráveis (produção, venda, cancelamento, perda, degustação, consumo interno, ajustes).
- Vínculo com `SaleOrder` para rastrear baixas e estornos.

### 🛡️ Auditoria
- Alterações importantes registradas em `AuditLog` com estado anterior e novo (`old_data` / `new_data` em `JSONB`).

---

## 🧭 Princípios do Projeto

- **🪶 Simplicidade:** não adicionar funcionalidades sem necessidade real.
- **🎯 Especialização:** otimizado para o fluxo real do negócio em vez de um ERP genérico.
- **🔧 Manutenção:** código organizado e fácil de evoluir.
- **🔐 Segurança:** operações importantes com autenticação e rastreabilidade.
- **🤖 Automação:** tudo o que puder ser calculado automaticamente evita trabalho manual.

---

## 📊 Status do Projeto

🚧 **Em desenvolvimento**

- [x] Definição inicial e revisão do modelo de banco de dados ([database.md](database.md))
- [x] Estrutura inicial do projeto e `.gitignore`
- [x] Estrutura do banco de dados (Docker Compose na raiz, schema SQL, init essencial, modo de teste e testes Python)
- [x] Configuração do backend (Python + FastAPI + SQLAlchemy + Alembic + JWT/Argon2id + testes)
- [ ] Estrutura inicial do Flutter
- [x] Sistema de autenticação (API JWT + Argon2id + RBAC)
- [x] Cadastro de produtos e preços (API)
- [x] Controle de estoque (API)
- [x] Sistema de vendas (API: cliente opcional + pagamento múltiplo + estorno)
- [ ] Relatórios

---

## 📚 Documentação

| Documento | Descrição |
| :--- | :--- |
| [README.md](README.md) | Visão geral, demonstração e modo de usar do projeto |
| [database.md](database.md) | Modelo conceitual e especificação das 17 tabelas |
| [database/README.md](database/README.md) | Guia detalhado dos modos `init` e `test` e mapeamento SQL |
| [backend/README.md](backend/README.md) | Guia da API Python + FastAPI (modo teste, produção e testes) |
| [scripts/README.md](scripts/README.md) | Guia de todos os scripts (`windows/`, `linux/` e `test/`) |

---

## 🔒 Licença

Projeto privado.
