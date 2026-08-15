"""Gemini vision calls for skin image analysis."""

import json
import logging

from google import genai
from google.genai import types

from config import Config

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """\
You are a dermatology-informed visual triage assistant. You look at a photo of \
skin and describe what the visible features are consistent with.

Ground rules:
- You are NOT making a diagnosis. Everything you output is a possibility to \
discuss with a clinician, phrased as "consistent with" or "features suggest".
- Judge only what is actually visible. Do not invent history, symptoms, or lab \
findings that the photo cannot show.
- If the image is blurry, badly lit, too far away, cropped oddly, or does not \
show skin at all, say so in image_quality and keep findings sparse or empty \
rather than guessing.
- Use confidence honestly. Most single photos do not support high confidence. \
Reserve values above 0.75 for features that are visually unmistakable.
- Flag anything with red-flag features for urgent review: asymmetry, irregular \
borders, multiple or uneven colors, diameter above ~6mm, recent change, \
bleeding, non-healing ulceration, rapidly spreading redness, or signs of \
systemic infection.
- Write for a layperson. No unexplained jargon; if you use a clinical term, \
gloss it in plain words.
"""

USER_PROMPT = """\
Analyze this skin photo.

Return, in the required JSON shape:
- image_quality: whether the photo is good enough to assess, and what would \
make a retake better.
- observations: the objective visual features you can see (color, texture, \
border, distribution, size cues, surrounding skin).
- findings: up to 4 conditions the appearance is consistent with, most likely \
first, each with a plain-language explanation of why it fits this image.
- severity: overall visual severity across the findings.
- urgency: how soon a clinician should look at this.
- red_flags: specific concerning features you can see, or an empty list.
- self_care: general, non-prescription steps that are reasonable while \
awaiting professional review.
- questions_for_clinician: what the person should ask or mention at their visit.
"""

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "is_skin_image": {
            "type": "boolean",
            "description": "True only if the photo actually shows human skin.",
        },
        "image_quality": {
            "type": "object",
            "properties": {
                "rating": {"type": "string", "enum": ["good", "fair", "poor"]},
                "notes": {"type": "string"},
            },
            "required": ["rating", "notes"],
        },
        "observations": {"type": "array", "items": {"type": "string"}},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "condition": {"type": "string"},
                    "confidence": {"type": "number"},
                    "summary": {"type": "string"},
                    "why_it_fits": {"type": "string"},
                    "typical_treatment": {"type": "string"},
                },
                "required": ["condition", "confidence", "summary", "why_it_fits"],
            },
        },
        "severity": {
            "type": "string",
            "enum": ["minimal", "mild", "moderate", "severe", "unclear"],
        },
        "urgency": {
            "type": "object",
            "properties": {
                "level": {
                    "type": "string",
                    "enum": ["self_care", "routine", "soon", "urgent"],
                },
                "rationale": {"type": "string"},
            },
            "required": ["level", "rationale"],
        },
        "red_flags": {"type": "array", "items": {"type": "string"}},
        "self_care": {"type": "array", "items": {"type": "string"}},
        "questions_for_clinician": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "is_skin_image",
        "image_quality",
        "observations",
        "findings",
        "severity",
        "urgency",
        "red_flags",
        "self_care",
        "questions_for_clinician",
    ],
}


class GeminiError(RuntimeError):
    """Raised when Gemini cannot be reached or returns something unusable."""


_client = None


def get_client() -> genai.Client:
    """Lazily build the Gemini client so import never fails without a key."""
    global _client
    if _client is None:
        if not Config.GEMINI_API_KEY:
            raise GeminiError(
                "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        _client = genai.Client(api_key=Config.GEMINI_API_KEY)
    return _client


def analyze_skin_image(image_bytes: bytes, mime_type: str, note: str = "") -> dict:
    """Send one image to Gemini and return the parsed analysis."""
    client = get_client()

    prompt = USER_PROMPT
    if note:
        prompt += (
            "\n\nContext the person provided (treat as unverified self-report, "
            f"not fact): {note.strip()[:500]}"
        )

    try:
        response = client.models.generate_content(
            model=Config.GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=Config.GEMINI_TEMPERATURE,
                response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA,
            ),
        )
    except Exception as exc:  # noqa: BLE001 - surfaced to the client as a 502
        logger.exception("Gemini request failed")
        raise GeminiError(f"Gemini request failed: {exc}") from exc

    raw = (response.text or "").strip()
    if not raw:
        raise GeminiError(
            "Gemini returned an empty response. The image may have been blocked "
            "by a safety filter — try a different photo."
        )

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error("Gemini returned non-JSON output: %s", raw[:500])
        raise GeminiError("Gemini returned malformed JSON.") from exc

    return _normalize(payload)


def _normalize(payload: dict) -> dict:
    """Clamp and sort model output so the UI can render it without guarding."""
    findings = []
    for item in payload.get("findings") or []:
        try:
            confidence = float(item.get("confidence", 0))
        except (TypeError, ValueError):
            confidence = 0.0
        item["confidence"] = max(0.0, min(1.0, confidence))
        findings.append(item)

    findings.sort(key=lambda f: f["confidence"], reverse=True)
    payload["findings"] = findings[:4]
    payload["model"] = Config.GEMINI_MODEL
    return payload
