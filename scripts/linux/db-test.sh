#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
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

if [[ "${1:-}" == "--reset" ]]; then
  "$RUNTIME" compose --env-file .env.test --profile test stop postgres-test || true
  "$RUNTIME" compose --env-file .env.test --profile test rm -f postgres-test || true
  "$RUNTIME" volume rm -f stockplus_test_pgdata || true
fi

"$RUNTIME" compose --env-file .env.test --profile test up -d postgres-test
