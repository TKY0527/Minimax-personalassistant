# Minimax-personalassistant

A minimal chat web app that uses the Minimax chat completion API and plays
back each reply through the Minimax text-to-audio (T2A v2) API.

## Setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and fill in your Minimax credentials:

   ```bash
   cp .env.example .env
   ```

   - `MINIMAX_API_KEY` — your Minimax API key
   - `MINIMAX_GROUP_ID` — your Minimax group ID (required by the T2A endpoint)

3. Export the env vars (or use a loader like `python-dotenv`) and run:

   ```bash
   export $(grep -v '^#' .env | xargs)
   python app.py
   ```

4. Open http://localhost:5000 and chat. Toggle "Speak replies" to hear the
   assistant's responses, and change the voice ID if desired (e.g.
   `male-qn-qingse`, `female-shaonv`, `female-yujie`).

## Endpoints

- `POST /api/chat` — body `{ "messages": [{role, content}, ...] }`, returns `{ "reply": "..." }`.
- `POST /api/speak` — body `{ "text": "...", "voice_id": "..." }`, returns `{ "audio_hex": "...", "format": "mp3" }`.

The TTS endpoint returns audio bytes as a hex string (per the Minimax T2A v2
response shape); the frontend decodes it to a Blob and plays it via an
`<audio>` element.
