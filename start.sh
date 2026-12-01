#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="${HOME}/.local/share/mise/installs/node/latest/bin:${HOME}/.local/bin:${PATH}"

cd "$ROOT_DIR"

if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "[StudyLens] Error: 'uv' is required but was not found on PATH." >&2
  echo "Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "[StudyLens] Provisioning Python 3.12 virtual environment via uv..."
  uv sync --python 3.12
fi

if [ ! -f "frontend/dist/index.html" ]; then
  if ! command -v npm >/dev/null 2>&1; then
    echo "[StudyLens] Error: 'npm' (Node.js) is required to build frontend/dist." >&2
    exit 1
  fi
  echo "[StudyLens] Building React frontend bundle..."
  (
    cd frontend
    if [ ! -d "node_modules" ]; then
      npm ci || npm install
    fi
    npm run build
  )
fi

if ! command -v tesseract >/dev/null 2>&1; then
  echo "[StudyLens] Warning: 'tesseract' binary not found on PATH. Scanned-PDF OCR fallback will be skipped." >&2
fi

echo "[StudyLens] Ensuring sample PDFs and YOLOv8m-DocLayNet weights are ready..."
uv run python -m ml.download_weights
uv run python -m ml.build_sample_pdfs

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
echo "[StudyLens] Starting server at http://${HOST}:${PORT}"
exec uv run uvicorn backend.app.main:app --host "$HOST" --port "$PORT"
