#!/usr/bin/env bash
set -euo pipefail

LINUX_SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "$LINUX_SCRIPTS_DIR/../.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
cd "$ROOT_DIR"

if [[ "${1:-}" == "--reset-db" ]]; then
  "$LINUX_SCRIPTS_DIR/db-test.sh" --reset
else
  "$LINUX_SCRIPTS_DIR/db-test.sh"
fi

RUNTIME=$(command -v docker >/dev/null 2>&1 && echo "docker" || echo "podman")
for _ in {1..20}; do
  if "$RUNTIME" exec stockplus-postgres-test pg_isready -U stockplus_test -d stockplus_test >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

PYTEST_BIN="$BACKEND_DIR/.venv/bin/pytest"
if [[ ! -x "$PYTEST_BIN" ]]; then
  echo "Ambiente de testes do backend não encontrado em '$PYTEST_BIN'." >&2
  exit 1
fi

echo "Executando testes da API FastAPI (backend/tests)..."
cd "$BACKEND_DIR"
"$PYTEST_BIN" -v
