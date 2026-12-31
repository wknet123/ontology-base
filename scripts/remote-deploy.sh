#!/usr/bin/env bash
set -euo pipefail
REMOTE="${REMOTE:-rtx4090}"
DIR="${REMOTE_DIR:-/data/myrepos/ontology-base}"
bash "$(dirname "$0")/remote-sync.sh"
ssh "$REMOTE" "cd $DIR && { [ -f .env ] || cp .env.example .env; } && docker compose up -d --build"
