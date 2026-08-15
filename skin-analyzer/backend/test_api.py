"""Smoke tests that exercise the API without calling Gemini.

Run with:  python -m pytest test_api.py   (or plain `python test_api.py`)
"""

import io
import sys

from PIL import Image

import gemini_client
from app import create_app
from image_utils import ImageError, prepare_image

FAKE_RESULT = {
    "is_skin_image": True,
    "image_quality": {"rating": "good", "notes": "Sharp and evenly lit."},
    "observations": ["A round, raised, pink lesion about 5 mm across."],
    "findings": [
        {
            "condition": "Benign nevus",
            "confidence": 0.55,
            "summary": "A common mole.",
            "why_it_fits": "Even color and a regular border.",
            "typical_treatment": "No treatment needed unless it changes.",
        }
    ],
    "severity": "mild",
    "urgency": {"level": "routine", "rationale": "No urgent features are visible."},
    "red_flags": [],
    "self_care": ["Photograph it monthly to track change."],
    "questions_for_clinician": ["Should this be measured at my next visit?"],
    "model": "test-model",
}


def png_bytes(size=(64, 64), color=(200, 150, 140)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def client(monkeypatched=True):
    app = create_app()
    app.config.update(TESTING=True)
    if monkeypatched:
        gemini_client.analyze_skin_image = lambda *a, **k: dict(FAKE_RESULT)
        import app as app_module

        app_module.analyze_skin_image = lambda *a, **k: dict(FAKE_RESULT)
    return app.test_client()


def test_health():
    response = client().get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_analyze_multipart():
    data = {"image": (io.BytesIO(png_bytes()), "spot.png"), "note": "itchy"}
    response = client().post("/api/analyze", data=data, content_type="multipart/form-data")
    assert response.status_code == 200, response.get_data(as_text=True)

    body = response.get_json()
    assert body["findings"][0]["condition"] == "Benign nevus"
    assert body["disclaimer"]
    assert body["request_id"]
    assert body["image"]["width"] == 64


def test_analyze_base64():
    import base64

    payload = {"image": "data:image/png;base64," + base64.b64encode(png_bytes()).decode()}
    response = client().post("/api/analyze", json=payload)
    assert response.status_code == 200, response.get_data(as_text=True)
    assert response.get_json()["severity"] == "mild"


def test_rejects_non_image():
    data = {"image": (io.BytesIO(b"definitely not an image"), "notes.txt")}
    response = client().post("/api/analyze", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_rejects_missing_image():
    response = client().post("/api/analyze", json={})
    assert response.status_code == 400


def test_prepare_image_downscales_and_strips():
    prepared, mime, meta = prepare_image(png_bytes(size=(4000, 2000)))
    assert mime == "image/jpeg"
    assert max(meta["width"], meta["height"]) == 1536
    assert meta["original_width"] == 4000
    assert len(prepared) < 4000 * 2000


def test_prepare_image_rejects_garbage():
    try:
        prepare_image(b"nope")
    except ImageError:
        return
    raise AssertionError("expected ImageError")


def test_normalize_clamps_and_sorts():
    payload = {
        "findings": [
            {"condition": "a", "confidence": 0.2},
            {"condition": "b", "confidence": 4.0},
            {"condition": "c", "confidence": "bad"},
        ]
    }
    out = gemini_client._normalize(payload)
    assert [f["condition"] for f in out["findings"]] == ["b", "a", "c"]
    assert out["findings"][0]["confidence"] == 1.0
    assert out["findings"][2]["confidence"] == 0.0


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"FAIL {name}: {exc}")
    sys.exit(1 if failures else 0)
