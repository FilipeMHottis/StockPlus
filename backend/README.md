# Stock Plus - Backend

API do sistema **Stock Plus**, desenvolvida em **Python com FastAPI** e banco de dados **PostgreSQL**.

## Estrutura Planejada

- `app/api/`: Rotas e endpoints HTTP (FastAPI routers).
- `app/core/`: Configurações, segurança, autenticação e conexão com banco de dados.
- `app/models/`: Modelos ORM (espelhando `../database.md`).
- `app/schemas/`: Schemas Pydantic para validação de entrada/saída.
- `app/services/`: Regras de negócio (cálculo de faixa de preço, estoque atômico, pagamentos múltiplos, auditoria).
- `alembic/`: Migrações de banco de dados.
- `tests/`: Testes automatizados com `pytest`.
