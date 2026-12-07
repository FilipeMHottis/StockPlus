# ⚡ Stock Plus — Scripts de Automação

Scripts organizados por sistema operacional (**Windows** PowerShell e **Linux/macOS** Bash), com subpasta `test/` dedicada para execução das suítes de testes automatizados. Todos detectam automaticamente **Docker** ou **Podman**.

---

## 📁 Estrutura

```text
scripts/
├── README.md
├── windows/
│   ├── db-init.ps1            # Sobe PostgreSQL normal (porta 5432)
│   ├── db-test.ps1            # Sobe PostgreSQL de teste (porta 5433)
│   ├── backend-start.ps1      # Inicia API FastAPI (-Mode test | prod, -Docker, -ResetDb)
│   └── test/
│       ├── test-db.ps1        # Sobe banco de teste e roda pytest em database/tests
│       ├── test-backend.ps1   # Sobe banco de teste e roda pytest em backend/tests
│       └── test-all.ps1       # Executa todas as suítes (banco + backend)
└── linux/
    ├── db-init.sh             # Sobe PostgreSQL normal (porta 5432)
    ├── db-test.sh             # Sobe PostgreSQL de teste (porta 5433)
    ├── backend-start.sh       # Inicia API FastAPI (--mode test | prod, --docker, --reset-db)
    └── test/
        ├── test-db.sh         # Sobe banco de teste e roda pytest em database/tests
        ├── test-backend.sh    # Sobe banco de teste e roda pytest em backend/tests
        └── test-all.sh        # Executa todas as suítes (banco + backend)
```

---

## 🪟 Windows (PowerShell)

Execute sempre a partir da **raiz do repositório**:

```powershell
# Banco de Dados
./scripts/windows/db-init.ps1              # Normal (porta 5432)
./scripts/windows/db-init.ps1 -Reset       # Recria banco normal do zero
./scripts/windows/db-test.ps1              # Teste (porta 5433 + dados fictícios)
./scripts/windows/db-test.ps1 -Reset       # Recria banco de teste do zero

# Backend FastAPI
./scripts/windows/backend-start.ps1 -Mode test          # Modo teste (reload + admin.teste/teste123)
./scripts/windows/backend-start.ps1 -Mode prod          # Versão final local
./scripts/windows/backend-start.ps1 -Mode prod -Docker  # Versão final em containers (PostgreSQL + API)

# Testes Automatizados (pytest)
./scripts/windows/test/test-db.ps1         # Testa schema e SQL do banco
./scripts/windows/test/test-backend.ps1    # Testa rotas e regras da API FastAPI
./scripts/windows/test/test-all.ps1        # Executa todos os testes do projeto
```

---

## 🐧 Linux / macOS (Bash)

*(Se necessário na primeira vez, dê permissão de execução com `chmod +x scripts/linux/*.sh scripts/linux/test/*.sh`.)*

```bash
# Banco de Dados
./scripts/linux/db-init.sh                 # Normal (porta 5432)
./scripts/linux/db-init.sh --reset         # Recria banco normal do zero
./scripts/linux/db-test.sh                 # Teste (porta 5433 + dados fictícios)
./scripts/linux/db-test.sh --reset         # Recria banco de teste do zero

# Backend FastAPI
./scripts/linux/backend-start.sh --mode test          # Modo teste (reload + admin.teste/teste123)
./scripts/linux/backend-start.sh --mode prod          # Versão final local
./scripts/linux/backend-start.sh --mode prod --docker # Versão final em containers (PostgreSQL + API)

# Testes Automatizados (pytest)
./scripts/linux/test/test-db.sh            # Testa schema e SQL do banco
./scripts/linux/test/test-backend.sh       # Testa rotas e regras da API FastAPI
./scripts/linux/test/test-all.sh           # Executa todos os testes do projeto
```
