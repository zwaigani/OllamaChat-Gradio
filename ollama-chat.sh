#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$SCRIPT_DIR"
VENV_DIR="$APP_DIR/.venv"
APP_PY="$APP_DIR/ollama_chat.py"

# 必要ならここで環境変数を固定
export OLLAMA_BASE_URL="${OLLAMA_BASE_URL:-http://127.0.0.1:11434}"
export GRADIO_SERVER_NAME="${GRADIO_SERVER_NAME:-0.0.0.0}"
export GRADIO_SERVER_PORT="${GRADIO_SERVER_PORT:-7861}"

cd "$APP_DIR"

# Backward-compat: older filename
if [[ ! -f "$APP_PY" ]]; then
	APP_PY="$APP_DIR/ollma.py"
fi

if [[ ! -f "$APP_PY" ]]; then
	echo "[error] app not found: $APP_PY" >&2
	exit 1
fi

if [[ ! -d "$VENV_DIR" ]]; then
	echo "[info] creating venv: $VENV_DIR" >&2
	python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

echo "[info] installing dependencies (if needed)" >&2
python -m pip -q install --upgrade pip >/dev/null
if [[ -f "$APP_DIR/requirements.txt" ]]; then
	python -m pip -q install -r "$APP_DIR/requirements.txt" >/dev/null
else
	python -m pip -q install gradio requests >/dev/null
fi

echo "[info] checking Ollama: $OLLAMA_BASE_URL" >&2
python - <<'PY'
import os
import sys
import requests

base = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
try:
	r = requests.get(f"{base}/api/tags", timeout=3)
	r.raise_for_status()
except Exception as e:
	print(f"[error] cannot reach Ollama at {base}: {type(e).__name__}: {e}", file=sys.stderr)
	print("        start Ollama first (e.g. `ollama serve`) and ensure the URL is correct.", file=sys.stderr)
	sys.exit(1)
PY

python "$APP_PY"
