"""Validation and preprocessing for uploaded photos."""

import io

from PIL import Image, ImageOps, UnidentifiedImageError

from config import Config


class ImageError(ValueError):
    """Raised when an upload is not a usable image."""


def prepare_image(raw: bytes) -> tuple[bytes, str, dict]:
    """Validate, strip metadata, and downscale an upload.

    Returns the JPEG/PNG bytes to send upstream, its mime type, and a small
    dict of metadata for the response.
    """
    if not raw:
        raise ImageError("The uploaded file is empty.")

    if len(raw) > Config.MAX_CONTENT_LENGTH:
        raise ImageError(f"Image is larger than {Config.MAX_UPLOAD_MB} MB.")

    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageError("That file is not a readable image.") from exc

    detected = Image.MIME.get(image.format or "", "")
    if detected not in Config.ALLOWED_MIME_TYPES:
        allowed = ", ".join(sorted(t.split("/")[1] for t in Config.ALLOWED_MIME_TYPES))
        raise ImageError(f"Unsupported image type. Use one of: {allowed}.")

    original_size = image.size

    # Honor the EXIF orientation flag, then drop metadata (including GPS) by
    # re-encoding from raw pixels.
    image = ImageOps.exif_transpose(image)

    has_alpha = image.mode in ("RGBA", "LA", "P")
    image = image.convert("RGBA" if has_alpha else "RGB")

    longest = max(image.size)
    if longest > Config.MAX_IMAGE_EDGE:
        scale = Config.MAX_IMAGE_EDGE / longest
        new_size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        image = image.resize(new_size, Image.LANCZOS)

    buffer = io.BytesIO()
    if has_alpha:
        image.save(buffer, format="PNG", optimize=True)
        mime = "image/png"
    else:
        image.save(buffer, format="JPEG", quality=88, optimize=True)
        mime = "image/jpeg"

    meta = {
        "original_width": original_size[0],
        "original_height": original_size[1],
        "width": image.width,
        "height": image.height,
        "bytes": buffer.tell(),
    }
    return buffer.getvalue(), mime, meta
