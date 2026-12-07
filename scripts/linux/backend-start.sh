#!/usr/bin/env bash
set -euo pipefail

MODE="test"
USE_DOCKER=false
RESET_DB=false
PORT=8000

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      MODE="${2:-}"
      shift 2
      ;;
    --docker)
      USE_DOCKER=true
      shift
      ;;
    --reset-db)
      RESET_DB=true
      shift
      ;;
    --port)
      PORT="${2:-8000}"
      shift 2
      ;;
    *)
      echo "Uso: $0 [--mode test|prod] [--docker] [--reset-db] [--port 8000]" >&2
      exit 1
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
cd "$ROOT_DIR"

if command -v docker >/dev/null 2>&1; then
  RUNTIME="docker"
elif command -v podman >/dev/null 2>&1; then
  RUNTIME="podman"
  export PODMAN_COMPOSE_WARNING_LOGS=false
else
  echo "Erro: nem 'docker' nem 'podman' foi encontrado no PATH." >&2
  exit 1
fi

if [[ "$MODE" == "prod" && "$USE_DOCKER" == true ]]; then
  echo "Subindo PostgreSQL + Backend em container (modo produção)..."
  "$RUNTIME" compose --profile api up -d --build
  exit 0
fi

VENV_PYTHON="$BACKEND_DIR/.venv/bin/python"
if [[ ! -x "$VENV_PYTHON" ]]; then
  echo "Ambiente virtual não encontrado em '$VENV_PYTHON'." >&2
  exit 1
fi

if [[ "$MODE" == "test" ]]; then
  echo "Preparando banco de TESTE (.env.test, porta 5433)..."
  if [[ "$RESET_DB" == true ]]; then
    "$SCRIPT_DIR/db-test.sh" --reset
  else
    "$SCRIPT_DIR/db-test.sh"
  fi

  for _ in {1..20}; do
    if "$RUNTIME" exec stockplus-postgres-test pg_isready -U stockplus_test -d stockplus_test >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done

  set -a
  source "$ROOT_DIR/.env.test"
  set +a

  export APP_ENV="test"
  export DEBUG="true"
  export DATABASE_URL="postgresql+pg8000://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:${POSTGRES_TEST_PORT}/${POSTGRES_DB}"

  cd "$BACKEND_DIR"
  "$VENV_PYTHON" -m app.core.seed_admin --seed-test-users

  echo "Iniciando FastAPI em MODO DE TESTE -> http://127.0.0.1:${PORT}/docs"
  echo "Login de teste: admin.teste / teste123 (ou caixa.teste / teste123)"
  exec "$VENV_PYTHON" -m uvicorn app.main:app --reload --host 127.0.0.1 --port "$PORT"
elif [[ "$MODE" == "prod" ]]; then
  echo "Preparando banco NORMAL (porta 5432)..."
  if [[ "$RESET_DB" == true ]]; then
    "$SCRIPT_DIR/db-init.sh" --reset
  else
    "$SCRIPT_DIR/db-init.sh"
  fi

  if [[ ! -f "$BACKEND_DIR/.env" ]]; then
    echo "Aviso: backend/.env não encontrado; copie backend/.env.example em produção!" >&2
  fi

  export APP_ENV="production"
  export DEBUG="false"

  cd "$BACKEND_DIR"
  echo "Iniciando FastAPI em MODO PRODUÇÃO -> http://0.0.0.0:${PORT}/docs"
  exec "$VENV_PYTHON" -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
else
  echo "Modo inválido: '$MODE'. Use 'test' ou 'prod'." >&2
  exit 1
fi
