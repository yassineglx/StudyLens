#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="/home/yassineglx/.local/share/mise/installs/node/latest/bin:/home/yassineglx/.local/bin:$PATH"

cd "$ROOT_DIR"

if [ ! -d "frontend/dist" ]; then
  echo "[StudyLens] Building frontend bundle..."
  (cd frontend && npm run build)
fi

echo "[StudyLens] Ensuring sample PDFs and YOLOv8m-DocLayNet weights are ready..."
uv run python -m ml.download_weights
uv run python -m ml.build_sample_pdfs

PORT="${PORT:-8000}"
echo "[StudyLens] Starting server at http://127.0.0.1:${PORT}"
exec uv run uvicorn backend.app.main:app --host 127.0.0.1 --port "$PORT"
