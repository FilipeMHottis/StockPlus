#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ "${1:-}" == "--reset-db" ]]; then
  "$SCRIPT_DIR/test-db.sh" --reset-db
else
  "$SCRIPT_DIR/test-db.sh"
fi

"$SCRIPT_DIR/test-backend.sh"
