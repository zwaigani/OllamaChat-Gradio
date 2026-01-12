![Ollama Chat (Gradio)](images/ollama-chat%28gradio%29.png)

# Ollama Chat (Gradio)

EN: Minimal Gradio chat UI for a local Ollama server.

JA: ローカルの Ollama に接続して、Gradio UI でチャットする最小構成のサンプルです。

**Selling point / 売り**: Targeting **< 8GB VRAM** setups by using **quantized 7B-class models** (e.g. 4-bit). Actual VRAM usage depends on the model, quantization, context length, drivers, etc.

## Features / できること

- Streaming responses via Ollama `/api/chat` / Ollama `/api/chat` を使ったストリーミング応答
- Model list fetch (`/api/tags`) + refresh / モデル一覧の取得（`/api/tags`）とリフレッシュ
- Adjust system prompt / temperature from the UI / System prompt / Temperature を UI から調整

## < 8GB VRAM tips / VRAM 8GB 未満で動かす目安

- Prefer quantized 7B models (lightweight tags provided by Ollama) / 7B の量子化モデル（Ollama 側で用意された軽量タグ）を選ぶ
- Keep the conversation shorter if generation is heavy / 生成が重いときは会話履歴を短めにする
- If you hit OOM, switch to a smaller or more aggressively quantized model / 起動・生成中に OOM になる場合は、より軽い量子化・小さいモデルに切り替える

## Requirements / 前提

- Linux
- Python 3.9+ (recommended: 3.10+) / Python 3.9+（推奨: 3.10+）
- Ollama running locally / Ollama が起動していること

## Run / 起動

1) Start Ollama / Ollama を起動

```bash
ollama serve
```

2) Pull a model (if needed) /（必要なら）モデルを用意

```bash
ollama pull qwen2.5:7b
```

3) Run from the repo root / このリポジトリのルートで起動

```bash
chmod +x ./ollama-chat.sh
./ollama-chat.sh
```

Note: The app entrypoint is `ollama_chat.py` (kept compatible with the older `ollma.py`).

By default, Gradio starts at `http://0.0.0.0:7861`.

## Environment variables / 環境変数

- `OLLAMA_BASE_URL`（default: `http://127.0.0.1:11434`）
- `OLLAMA_MODEL`（default: `qwen2.5:7b`）
- `OLLAMA_SYSTEM_PROMPT`（default: empty）
- `OLLAMA_TEMPERATURE`（default: `0.2`）
- `GRADIO_SERVER_NAME`（default: `0.0.0.0`）
- `GRADIO_SERVER_PORT`（default: `7861`）

Example / 例:

```bash
OLLAMA_MODEL=llama3.1:8b GRADIO_SERVER_PORT=7861 ./ollama-chat.sh
```

## Desktop launcher (optional) / Desktop launcher（任意）

`OllamaChat.desktop` assumes the current location is `$HOME/Downloads`.
If you move the files elsewhere, update the `Exec=` path accordingly.

Typically, placing the `.desktop` file under `~/.local/share/applications/` makes it appear in your app launcher.

## Notes / 注意

- Do not commit model weights; pull them via Ollama and follow each model's license.

## License

MIT License. See [LICENSE](LICENSE).

（日本語）MIT License（[LICENSE](LICENSE)）。

## Changelog / Releases

- Changes are tracked in [CHANGELOG.md](CHANGELOG.md).
- For a new release: update `CHANGELOG.md`, create a git tag (e.g. `v1.0.1`), then publish a GitHub Release for that tag.
