# ⚙️ Stock Plus — Backend (FastAPI + PostgreSQL)

API REST do **Stock Plus**, construída em **Python + FastAPI + SQLAlchemy 2.0 + Alembic**, seguindo uma arquitetura enxuta e reutilizável (DRY) com autenticação JWT + Argon2id, controle de acesso por papel (RBAC), auditoria automática (`AuditLog`) e documentação interativa OpenAPI/Swagger.

---

## 📁 Estrutura

```text
backend/
├── .env.example              # Modelo de configuração para produção/dev local
├── .gitignore
├── Dockerfile                # Imagem leve (python:3.12-slim) com usuário não-root
├── pyproject.toml            # Dependências e configuração pytest/setuptools
├── alembic.ini               # Configuração de migrações Alembic
├── alembic/
│   └── env.py
├── app/
│   ├── main.py               # App FastAPI, CORS, /health e OpenAPI
│   ├── core/
│   │   ├── config.py         # Settings via Pydantic Settings (.env)
│   │   ├── database.py       # Engine SQLAlchemy 2.0, Session e Base
│   │   ├── security.py       # Argon2id (pwdlib), JWT (PyJWT) e RBAC (require_roles)
│   │   ├── serializers.py    # Serializador genérico para JSONB (AuditLog)
│   │   └── seed_admin.py     # CLI para admin inicial e usuários de teste
│   ├── models/               # Modelos ORM espelhando todas as 17 tabelas
│   ├── schemas/              # Schemas Pydantic v2 (entrada, saída e paginação)
│   ├── services/
│   │   ├── audit_service.py  # Registro reutilizável em audit_logs
│   │   ├── crud_base.py      # CRUDBase genérico (paginação, busca, soft delete, audit)
│   │   ├── stock_service.py  # Baixa/entrada atômica com lock (FOR UPDATE)
│   │   └── sale_service.py   # Faixa automática, pagamento múltiplo e cancelamento
│   └── api/
│       ├── crud_router.py    # Fábrica reutilizável de endpoints CRUD REST
│       └── v1/               # Rotas /api/v1 (auth, products, stock, sales, audit, CRUDs)
└── tests/
    ├── conftest.py                     # Fixture isolada via savepoint no banco de teste
    ├── test_01_auth_and_users.py       # Healthcheck, JWT, usuários, RBAC e erros 401/403/409/422/503
    ├── test_02_catalog_and_crud.py     # Categorias, faixas, preços, produtos, clientes, settings e AuditLog
    ├── test_03_stock_operations.py     # Entradas, saídas, estoque negativo configurável e bloqueios
    └── test_04_sales_operations.py     # Simulação de faixas, venda sem cliente, pagamento múltiplo e estorno
```

---

## ⚡ Instalação Inicial (uma única vez)

Na raiz do projeto:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -e "backend[dev]"
```

*(No Linux/macOS, use `backend/.venv/bin/python -m pip install -e "backend[dev]"`.)*

---

## 🧪 Modo de Teste (Recomendado para Desenvolver e Testar)

Para testar tudo com dados fictícios prontos (produtos, categorias, faixas de preço, clientes e vendas de exemplo) **sem encostar no banco principal**, use o script pronto na raiz:

- **Windows (PowerShell):**
  ```powershell
  ./scripts/windows/backend-start.ps1 -Mode test
  # Use -ResetDb para recriar o banco de teste limpo antes de subir:
  ./scripts/windows/backend-start.ps1 -Mode test -ResetDb
  ```
- **Linux / macOS:**
  ```bash
  ./scripts/linux/backend-start.sh --mode test
  # Use --reset-db para recriar o banco de teste limpo antes de subir:
  ./scripts/linux/backend-start.sh --mode test --reset-db
  ```

Esse comando automaticamente:
1. Sobe o container `stockplus-postgres-test` (usando `../.env.test`, porta `5433`, com `test_data.sql`).
2. Configura `DATABASE_URL` apontando para o banco de teste.
3. Ativa a senha `teste123` nos usuários fictícios para login imediato no Swagger (`/docs`).
4. Inicia o servidor FastAPI com `--reload` em `http://127.0.0.1:8000/docs`.

**Credenciais prontas no modo de teste:**
- **Admin:** `admin.teste` / `teste123`
- **Gerente:** `gerente.teste` / `teste123`
- **Operador (Caixa):** `caixa.teste` / `teste123`

---

## 🚀 Modo Versão Final / Produção

Usa o banco limpo (`db-init`, porta `5432`, apenas com status e motivos essenciais):

1. Copie e ajuste as variáveis (principalmente `SECRET_KEY` e `DATABASE_URL`):
   ```bash
   cp backend/.env.example backend/.env
   ```
2. Crie seu usuário administrador real (uma vez):
   ```powershell
   cd backend
   .venv/Scripts/python.exe -m app.core.seed_admin --name "Administrador" --username admin --password "SUA_SENHA_FORTE"
   ```
3. Inicie o backend:
   - **Localmente sem reload:**
     - Windows: `./scripts/windows/backend-start.ps1 -Mode prod`
     - Linux/macOS: `./scripts/linux/backend-start.sh --mode prod`
   - **Tudo em containers (PostgreSQL + Backend via Docker/Podman):**
     - Windows: `./scripts/windows/backend-start.ps1 -Mode prod -Docker`
     - Linux/macOS: `./scripts/linux/backend-start.sh --mode prod --docker`

### 📖 Documentação Interativa (Swagger / ReDoc)
Com a API em execução:
- **Swagger UI:** `http://127.0.0.1:8000/docs` *(clique em **Authorize** para autenticar com `username` e `password`)*
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **Healthcheck:** `http://127.0.0.1:8000/health`

---

## 🧪 Rodando a Suíte de Testes Automatizados (`pytest`)

Os testes conectam automaticamente ao banco de teste (`../.env.test`, porta `5433`) usando savepoints com `ROLLBACK` automático ao final de cada teste:

- **Atalho Windows:** `./scripts/windows/test/test-backend.ps1` (ou `test-all.ps1`)
- **Atalho Linux/macOS:** `./scripts/linux/test/test-backend.sh` (ou `test-all.sh`)

Ou manualmente:
```powershell
./scripts/windows/db-test.ps1
cd backend
.venv/Scripts/python.exe -m pytest -v
```
