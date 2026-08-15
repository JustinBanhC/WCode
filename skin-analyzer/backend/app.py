"""Flask API for the skin photo analyzer."""

import base64
import binascii
import logging
import re
import time
import uuid
from collections import defaultdict, deque
from threading import Lock

from flask import Flask, g, jsonify, request
from flask_cors import CORS

from config import Config
from gemini_client import GeminiError, analyze_skin_image
from image_utils import ImageError, prepare_image

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("skin-analyzer")

DISCLAIMER = (
    "This is an AI assistant, not a doctor. It cannot diagnose you, it can be "
    "wrong, and it cannot rule anything out. Use it to decide whether to get "
    "seen — not instead of getting seen. If a spot is changing, bleeding, "
    "spreading quickly, or you feel unwell, contact a clinician now."
)

DATA_URL_RE = re.compile(r"^data:(image/[a-zA-Z0-9.+-]+);base64,", re.IGNORECASE)

RATE_LIMIT_REQUESTS = 20
RATE_LIMIT_WINDOW_SECONDS = 60

_hits: dict[str, deque] = defaultdict(deque)
_hits_lock = Lock()


def _rate_limited(key: str) -> bool:
    now = time.monotonic()
    with _hits_lock:
        bucket = _hits[key]
        while bucket and now - bucket[0] > RATE_LIMIT_WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_REQUESTS:
            return True
        bucket.append(now)
        return False


def _extract_image() -> bytes:
    """Pull raw image bytes from either a multipart upload or a JSON data URL."""
    if "image" in request.files:
        return request.files["image"].read()

    payload = request.get_json(silent=True) or {}
    encoded = payload.get("image")
    if not isinstance(encoded, str) or not encoded:
        raise ImageError("No image provided. Send a file field named 'image'.")

    encoded = DATA_URL_RE.sub("", encoded.strip())
    try:
        return base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ImageError("Image data is not valid base64.") from exc


def _note() -> str:
    if request.files:
        return request.form.get("note", "")
    payload = request.get_json(silent=True) or {}
    note = payload.get("note", "")
    return note if isinstance(note, str) else ""


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH
    CORS(app, origins=Config.CORS_ORIGINS, max_age=3600)

    @app.before_request
    def assign_request_id():
        g.request_id = uuid.uuid4().hex[:12]

    @app.get("/api/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "model": Config.GEMINI_MODEL,
                "gemini_key_configured": bool(Config.GEMINI_API_KEY),
                "max_upload_mb": Config.MAX_UPLOAD_MB,
            }
        )

    @app.post("/api/analyze")
    def analyze():
        client_key = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown")
        if _rate_limited(client_key.split(",")[0].strip()):
            return (
                jsonify(
                    {
                        "error": "Too many requests. Wait a minute and try again.",
                        "request_id": g.request_id,
                    }
                ),
                429,
            )

        started = time.monotonic()
        raw = _extract_image()
        image_bytes, mime_type, meta = prepare_image(raw)

        logger.info(
            "[%s] analyzing %s %dx%d (%d bytes)",
            g.request_id,
            mime_type,
            meta["width"],
            meta["height"],
            meta["bytes"],
        )

        result = analyze_skin_image(image_bytes, mime_type, note=_note())
        result["disclaimer"] = DISCLAIMER
        result["request_id"] = g.request_id
        result["image"] = meta
        result["elapsed_ms"] = round((time.monotonic() - started) * 1000)

        logger.info(
            "[%s] done in %dms, %d finding(s)",
            g.request_id,
            result["elapsed_ms"],
            len(result.get("findings", [])),
        )
        return jsonify(result)

    @app.errorhandler(ImageError)
    def handle_image_error(exc: ImageError):
        return jsonify({"error": str(exc), "request_id": getattr(g, "request_id", None)}), 400

    @app.errorhandler(GeminiError)
    def handle_gemini_error(exc: GeminiError):
        logger.error("[%s] %s", getattr(g, "request_id", "-"), exc)
        return jsonify({"error": str(exc), "request_id": getattr(g, "request_id", None)}), 502

    @app.errorhandler(413)
    def handle_too_large(_exc):
        return (
            jsonify({"error": f"Image is larger than {Config.MAX_UPLOAD_MB} MB."}),
            413,
        )

    @app.errorhandler(404)
    def handle_not_found(_exc):
        return jsonify({"error": "Not found."}), 404

    @app.errorhandler(Exception)
    def handle_unexpected(exc: Exception):
        logger.exception("[%s] unhandled error", getattr(g, "request_id", "-"))
        return (
            jsonify(
                {
                    "error": "Something went wrong analyzing that image.",
                    "detail": str(exc) if Config.DEBUG else None,
                    "request_id": getattr(g, "request_id", None),
                }
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)
