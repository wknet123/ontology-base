#!/usr/bin/env bash
set -euo pipefail
REMOTE="${REMOTE:-rtx4090}"
DIR="${REMOTE_DIR:-/data/myrepos/ontology-base}"
cd "$(dirname "$0")/.."
rsync -az \
  --exclude '.git' --exclude 'node_modules' --exclude 'dist' \
  --exclude '.venv' --exclude '__pycache__' --exclude '*.pyc' \
  --exclude '.env' --exclude '*.egg-info' --exclude '.DS_Store' \
  ./ "$REMOTE:$DIR/"
echo "synced -> $REMOTE:$DIR"
