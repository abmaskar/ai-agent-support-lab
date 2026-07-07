#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=== AI Engineer – Environment Setup ==="

# 1. Virtual environment
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate
echo "Python: $(python --version)"

# 2. Upgrade pip
pip install --upgrade pip -q

# 3. Install stage (default: base = Stage 2)
STAGE="${1:-base}"
case "$STAGE" in
  base)    REQ="requirements/base.txt" ;;
  stage3)  REQ="requirements/stage3.txt" ;;
  stage45) REQ="requirements/stage4-5.txt" ;;
  all)     REQ="requirements/stage4-5.txt" ;;
  *)
    echo "Usage: ./scripts/setup.sh [base|stage3|stage45|all]"
    exit 1
    ;;
esac

echo "Installing: $REQ"
pip install -r "$REQ"

# 4. .env file
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo ""
  echo "Created .env from .env.example"
  echo ">>> Edit .env and add your API keys before running experiments <<<"
fi

# 5. Data directories
mkdir -p data/chroma data/documents logs notebooks

echo ""
echo "=== Setup complete ==="
echo "Activate:  source .venv/bin/activate"
echo "Verify:    python scripts/check_env.py"
