# SkinCheck

Upload a photo of a skin concern and get a structured, plain-language read on what
the visible features are consistent with — plus how urgently it's worth having a
clinician look at it.

**This is a triage aid, not a diagnosis.** The model can be wrong and cannot rule
anything out, including skin cancer. Every response carries that disclaimer.

- **Frontend** — React 18 + Vite (plain JavaScript)
- **Backend** — Flask (JSON API)
- **AI** — Google Gemini vision, via the `google-genai` SDK

### A note on the model version

There is no Gemini 3.5. The backend defaults to `gemini-2.5-flash` (vision-capable,
fast, cheap) and the model id is read from the `GEMINI_MODEL` environment variable,
so switching to `gemini-2.5-pro` or any newer id is a one-line config change with
no code edits.

## Quick start

Two terminals. You'll need a Gemini API key from
[Google AI Studio](https://aistudio.google.com/apikey).

### Backend

```bash
cd skin-analyzer/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # then put your key in GEMINI_API_KEY
python app.py               # http://localhost:5001
```

### Frontend

```bash
cd skin-analyzer/frontend
npm install
npm run dev                 # http://localhost:5173
```

The Vite dev server proxies `/api/*` to the Flask server, so there's nothing to
configure for local development. Open http://localhost:5173.

## How it works

1. The browser posts the photo to `POST /api/analyze` as multipart form data.
2. Flask validates it, applies the EXIF orientation, re-encodes from raw pixels
   (which drops metadata, including GPS), and downscales the longest edge to
   1536 px.
3. The image goes to Gemini with a system instruction that constrains it to
   visible evidence and a JSON response schema, so output shape is guaranteed
   rather than parsed out of prose.
4. Confidences are clamped to 0–1 and findings sorted highest-first before the
   response is returned.

Images are held in memory for the duration of the request and never written to
disk or logged.

## API

### `GET /api/health`

```json
{ "status": "ok", "model": "gemini-2.5-flash", "gemini_key_configured": true, "max_upload_mb": 10 }
```

### `POST /api/analyze`

Accepts either multipart (`image` file field, optional `note` text field) or JSON
(`{"image": "data:image/jpeg;base64,...", "note": "..."}`).

```jsonc
{
  "is_skin_image": true,
  "image_quality": { "rating": "good", "notes": "Sharp and evenly lit." },
  "observations": ["A raised, dome-shaped papule roughly 6 mm across."],
  "findings": [
    {
      "condition": "Benign melanocytic nevus",
      "confidence": 0.62,
      "summary": "A harmless cluster of pigment cells.",
      "why_it_fits": "Even color and a smooth, regular border.",
      "typical_treatment": "None needed unless it changes."
    }
  ],
  "severity": "mild",                    // minimal | mild | moderate | severe | unclear
  "urgency": { "level": "routine", "rationale": "..." },  // self_care | routine | soon | urgent
  "red_flags": [],
  "self_care": ["Photograph it monthly to track change."],
  "questions_for_clinician": ["Should this be measured at my next visit?"],
  "disclaimer": "...",
  "model": "gemini-2.5-flash",
  "elapsed_ms": 2140,
  "request_id": "a1b2c3d4e5f6"
}
```

Errors return `{"error": "...", "request_id": "..."}` with status 400 (bad image),
413 (too large), 429 (rate limited), 502 (Gemini unreachable), or 500.

## Configuration

Backend, in `backend/.env`:

| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | — | Required. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Any vision-capable Gemini model id. |
| `GEMINI_TEMPERATURE` | `0.2` | Lower keeps structured output stable. |
| `PORT` | `5001` | Flask port. |
| `FLASK_DEBUG` | `0` | `1` also returns error details in responses. |
| `MAX_UPLOAD_MB` | `10` | Rejected above this with a 413. |
| `MAX_IMAGE_EDGE` | `1536` | Longest edge after downscaling. |
| `CORS_ORIGINS` | localhost:5173 | Comma-separated allowed origins. |

Frontend, in `frontend/.env`:

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | Empty in dev (the proxy handles it); the API origin in production. |
| `VITE_BACKEND_URL` | Where the dev-server proxy forwards `/api`. |

## Tests

```bash
cd skin-analyzer/backend && .venv/bin/python test_api.py
```

Eight smoke tests cover the routes, both upload encodings, image validation,
downscaling, and confidence normalization. Gemini is stubbed, so they need no API
key and cost nothing.

## Production

```bash
cd skin-analyzer/frontend && npm run build     # static files in dist/
cd skin-analyzer/backend  && gunicorn -w 4 -b 0.0.0.0:5001 app:app
```

Serve `frontend/dist` from any static host and point `VITE_API_BASE_URL` at the
Flask origin. Set `CORS_ORIGINS` to the real frontend origin — do not leave it on
localhost. The built-in rate limit (20 requests/minute per IP) is per-process and
in-memory; behind multiple workers, put a real limiter or a proxy rate limit in
front of it.
