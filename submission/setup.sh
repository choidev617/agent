#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "Setup complete."
echo "Optional full-data download is intentionally skipped by default."
echo "Run with: ./run.sh --sample or ./run.sh --medicaid <path> --leie <path> --nppes <path>"
