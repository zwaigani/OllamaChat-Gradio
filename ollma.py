import json
import os
from typing import Any, Dict, Iterable, List

import gradio as gr
import requests


OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
DEFAULT_SYSTEM_PROMPT = os.environ.get("OLLAMA_SYSTEM_PROMPT", "")
DEFAULT_TEMPERATURE = float(os.environ.get("OLLAMA_TEMPERATURE", "0.2"))


def list_models() -> List[str]:
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        models = data.get("models", [])
        names: List[str] = []
        for m in models:
            name = m.get("name")
            if isinstance(name, str) and name.strip():
                names.append(name.strip())
        names = sorted(set(names))
        return names or [DEFAULT_MODEL]
    except Exception:
        return [DEFAULT_MODEL]


def content_to_text(content: Any) -> str:
    """
    Gradio Chatbotのcontentは、文字列のこともあれば
    [{"type":"text","text":"..."}] みたいな “パーツ配列” のこともある。
    ここで「表示＆Ollama送信用にテキストへ」寄せる。
    """
    if content is None:
        return ""
    if isinstance(content, str):
        return content

    # たまに dict で来るケースも救う
    if isinstance(content, dict):
        # Gradio系でありがちなキー
        if "text" in content and isinstance(content["text"], str):
            return content["text"]
        if "content" in content and isinstance(content["content"], str):
            return content["content"]
        return ""

    # Gradioの“パーツ配列”をテキストにする
    if isinstance(content, list):
        parts: List[str] = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
                continue
            if isinstance(part, dict):
                # 例: {"type":"text","text":"..."}
                t = part.get("type")
                if t == "text" and isinstance(part.get("text"), str):
                    parts.append(part["text"])
                # 互換っぽいキーも拾う
                elif isinstance(part.get("content"), str):
                    parts.append(part["content"])
        return "".join(parts)

    # それ以外は無理に文字列化しない（見た目が崩れるので空に寄せる）
    return ""


def normalize_messages(value: Any) -> List[Dict[str, str]]:
    """
    gr.Chatbot が受け取る/返す messages 形式に正規化:
    [{"role": "...", "content": "..."} , ...]
    """
    if value is None:
        return []

    # すでにmessages形式（contentがパーツ配列でもここでテキストにする）
    if isinstance(value, list) and (len(value) == 0 or isinstance(value[0], dict)):
        out: List[Dict[str, str]] = []
        for item in value:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            if role not in ("user", "assistant", "system", "tool"):
                continue
            text = content_to_text(item.get("content")).strip()
            out.append({"role": str(role), "content": text})
        return out

    # tuple形式が混じって来た場合: [(user, assistant), ...]
    if isinstance(value, list):
        out2: List[Dict[str, str]] = []
        for item in value:
            if isinstance(item, (tuple, list)) and len(item) == 2:
                u = content_to_text(item[0]).strip()
                a = content_to_text(item[1]).strip()
                if u:
                    out2.append({"role": "user", "content": u})
                if a:
                    out2.append({"role": "assistant", "content": a})
        return out2

    return []


def build_ollama_messages(system_prompt: str, chat_messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """
    Ollama /api/chat に送る messages を作る。
    - system prompt は先頭に挿入
    - content が空のメッセージは送らない（400対策）
    """
    messages: List[Dict[str, str]] = []

    sp = (system_prompt or "").strip()
    if sp:
        messages.append({"role": "system", "content": sp})

    for m in chat_messages:
        role = m.get("role")
        content = content_to_text(m.get("content")).strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    return messages


def iter_ollama_chat_stream(payload: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    url = f"{OLLAMA_BASE_URL}/api/chat"
    resp = requests.post(url, json=payload, stream=True, timeout=(10, 600))
    if resp.status_code >= 400:
        raise RuntimeError(f"Ollama /api/chat failed: {resp.status_code} {resp.text}")

    for line in resp.iter_lines(decode_unicode=True):
        if not line:
            continue
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def chat_stream(
    user_text: str,
    chatbot_value: Any,
    model: str,
    system_prompt: str,
    temperature: float,
):
    chat = normalize_messages(chatbot_value)

    user_text = (user_text or "").strip()
    if not user_text:
        yield chat
        return

    model = (model or "").strip() or DEFAULT_MODEL

    # UIにユーザー発言を追加
    chat.append({"role": "user", "content": user_text})
    # streaming用assistant枠（UI用）。Ollamaへ送るときは空を落とすので安全。
    chat.append({"role": "assistant", "content": ""})
    yield chat

    try:
        ollama_messages = build_ollama_messages(system_prompt, chat)

        payload = {
            "model": model,
            "messages": ollama_messages,
            "stream": True,
            "keep_alive": "3m", 
            "options": {"temperature": float(temperature)},
        }

        assistant_text = ""
        for chunk in iter_ollama_chat_stream(payload):
            if isinstance(chunk, dict) and "error" in chunk:
                raise RuntimeError(f"Ollama error: {chunk.get('error')}")

            msg = (chunk or {}).get("message") or {}
            delta = msg.get("content")
            # Ollama側のdeltaも念のため content_to_text を通す
            delta_text = content_to_text(delta)
            if isinstance(delta_text, str) and delta_text:
                assistant_text += delta_text
                chat[-1]["content"] = assistant_text
                yield chat

            if chunk.get("done") is True:
                break

        chat[-1]["content"] = assistant_text
        yield chat

    except Exception as e:
        chat[-1]["content"] = f"[error] {type(e).__name__}: {e}"
        yield chat


def refresh_models():
    models = list_models()
    return gr.Dropdown(choices=models, value=models[0])


def main():
    server_port = int(os.environ.get("GRADIO_SERVER_PORT", "7860"))
    server_name = os.environ.get("GRADIO_SERVER_NAME", "0.0.0.0")

    initial_models = list_models()
    initial_model_value = initial_models[0] if initial_models else DEFAULT_MODEL

    with gr.Blocks(title="Ollama Chat (Gradio)") as demo:
        gr.Markdown("### Ollama Chat (Gradio)")
        gr.Markdown("Chat with your local Ollama server.")

        with gr.Row():
            model_dd = gr.Dropdown(
                label="Model",
                choices=initial_models,
                value=initial_model_value,
                interactive=True,
            )
            refresh_btn = gr.Button("Refresh models")

        system_tb = gr.Textbox(
            label="System prompt (optional)",
            value=DEFAULT_SYSTEM_PROMPT,
            placeholder="Example: Answer in Japanese. Do not use English or Chinese.",
            lines=3,
        )

        temp = gr.Slider(
            label="Temperature",
            minimum=0.0,
            maximum=1.5,
            step=0.1,
            value=DEFAULT_TEMPERATURE,
        )

        chatbot = gr.Chatbot(label="Chat")
        msg = gr.Textbox(label="Message", placeholder="Type and press Enter")
        gr.ClearButton([msg, chatbot])

        refresh_btn.click(fn=refresh_models, inputs=None, outputs=model_dd)

        msg.submit(
            fn=chat_stream,
            inputs=[msg, chatbot, model_dd, system_tb, temp],
            outputs=[chatbot],
        ).then(lambda: "", None, msg)

    demo.launch(
        server_name=server_name,
        server_port=server_port,
        share=False,
        show_error=True,
        debug=True,
    )


if __name__ == "__main__":
    main()