#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 not found. Install it with: sudo apt install python3 python3-venv python3-pip"
  exit 1
fi

if [ ! -d .venv ]; then
  if ! python3 -m venv .venv; then
    rm -rf .venv
    echo "Could not create a virtual environment."
    echo "On Ubuntu/Debian run: sudo apt install python3-venv python3-pip"
    exit 1
  fi
fi

. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo
echo "Setup complete. Start the tool with: bash run_linux.sh"
