#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ ! -f .venv/bin/activate ]; then
  echo "Run: bash setup_linux.sh first."
  exit 1
fi
. .venv/bin/activate
python app.py
