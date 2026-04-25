import os
from flask import Flask, jsonify, render_template, request
import requests

MINIMAX_BASE_URL = os.environ.get("MINIMAX_BASE_URL", "https://api.minimax.chat")
MINIMAX_API_KEY = os.environ.get("MINIMAX_API_KEY", "")
MINIMAX_GROUP_ID = os.environ.get("MINIMAX_GROUP_ID", "")
CHAT_MODEL = os.environ.get("MINIMAX_CHAT_MODEL", "MiniMax-Text-01")
TTS_MODEL = os.environ.get("MINIMAX_TTS_MODEL", "speech-02-hd")
DEFAULT_VOICE_ID = os.environ.get("MINIMAX_VOICE_ID", "male-qn-qingse")
SYSTEM_PROMPT = os.environ.get(
    "MINIMAX_SYSTEM_PROMPT",
    "You are a helpful, concise personal assistant.",
)

app = Flask(__name__)


def _require_credentials():
    missing = [k for k, v in {
        "MINIMAX_API_KEY": MINIMAX_API_KEY,
        "MINIMAX_GROUP_ID": MINIMAX_GROUP_ID,
    }.items() if not v]
    if missing:
        return jsonify({"error": f"Missing env vars: {', '.join(missing)}"}), 500
    return None


@app.route("/")
def index():
    return render_template("index.html", default_voice=DEFAULT_VOICE_ID)


@app.post("/api/chat")
def chat():
    err = _require_credentials()
    if err:
        return err

    payload = request.get_json(silent=True) or {}
    history = payload.get("messages", [])
    if not isinstance(history, list):
        return jsonify({"error": "messages must be a list"}), 400

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history

    resp = requests.post(
        f"{MINIMAX_BASE_URL}/v1/text/chatcompletion_v2",
        headers={
            "Authorization": f"Bearer {MINIMAX_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"model": CHAT_MODEL, "messages": messages},
        timeout=60,
    )

    if resp.status_code != 200:
        return jsonify({"error": "chat request failed", "detail": resp.text}), 502

    data = resp.json()
    try:
        reply = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return jsonify({"error": "unexpected chat response", "detail": data}), 502

    return jsonify({"reply": reply})


@app.post("/api/speak")
def speak():
    err = _require_credentials()
    if err:
        return err

    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"error": "text is required"}), 400

    voice_id = payload.get("voice_id") or DEFAULT_VOICE_ID

    resp = requests.post(
        f"{MINIMAX_BASE_URL}/v1/t2a_v2",
        params={"GroupId": MINIMAX_GROUP_ID},
        headers={
            "Authorization": f"Bearer {MINIMAX_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": TTS_MODEL,
            "text": text,
            "stream": False,
            "voice_setting": {
                "voice_id": voice_id,
                "speed": 1.0,
                "vol": 1.0,
                "pitch": 0,
            },
            "audio_setting": {
                "sample_rate": 32000,
                "bitrate": 128000,
                "format": "mp3",
                "channel": 1,
            },
        },
        timeout=60,
    )

    if resp.status_code != 200:
        return jsonify({"error": "tts request failed", "detail": resp.text}), 502

    data = resp.json()
    audio_hex = (data.get("data") or {}).get("audio")
    if not audio_hex:
        return jsonify({"error": "no audio in response", "detail": data}), 502

    # Minimax returns audio bytes as a hex string; hand it to the browser as a data URL.
    return jsonify({"audio_hex": audio_hex, "format": "mp3"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
