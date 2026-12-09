"""Image validation and transient in-memory preprocessing for WasteWise Agent."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB limit
MAX_DIMENSION_PX = 1600


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails format, size, or integrity checks."""


@dataclass
class PreparedImage:
    """In-memory validated image ready for preview and Vision LLM API submission."""

    raw_bytes: bytes
    mime_type: str
    base64_data: str
    width: int
    height: int
    original_filename: str


def validate_and_prepare_image(
    file_bytes: bytes,
    filename: str = "upload.jpg",
    *,
    max_bytes: int = MAX_IMAGE_BYTES,
) -> PreparedImage:
    """Validate uploaded image bytes without permanently writing them to disk."""
    if not file_bytes:
        raise ImageValidationError("The uploaded file is empty. Please choose a valid image.")

    if len(file_bytes) > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise ImageValidationError(
            f"Image file is too large ({len(file_bytes) / (1024 * 1024):.1f} MB). "
            f"Maximum allowed size is {max_mb:.0f} MB."
        )

    ext = Path(filename or "").suffix.lower()
    if ext and ext not in ALLOWED_EXTENSIONS:
        raise ImageValidationError(
            f"Unsupported file type '{ext}'. Please upload a JPG, JPEG, PNG, or WEBP image."
        )

    try:
        with Image.open(BytesIO(file_bytes)) as img:
            img.verify()
        with Image.open(BytesIO(file_bytes)) as img:
            detected_format = (img.format or "").upper()
            if detected_format not in ALLOWED_PIL_FORMATS:
                raise ImageValidationError(
                    f"Unsupported image format '{detected_format or 'unknown'}'. "
                    "Please upload a JPG, JPEG, PNG, or WEBP image."
                )

            img = ImageOps.exif_transpose(img)

            if max(img.size) > MAX_DIMENSION_PX:
                img.thumbnail((MAX_DIMENSION_PX, MAX_DIMENSION_PX), Image.Resampling.LANCZOS)

            if img.mode in ("RGBA", "LA", "P") and detected_format == "JPEG":
                img = img.convert("RGB")
            elif img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")

            output = BytesIO()
            if detected_format == "PNG":
                img.save(output, format="PNG", optimize=True)
                mime_type = "image/png"
            elif detected_format == "WEBP":
                img.save(output, format="WEBP", quality=88)
                mime_type = "image/webp"
            else:
                if img.mode != "RGB":
                    img = img.convert("RGB")
                img.save(output, format="JPEG", quality=88, optimize=True)
                mime_type = "image/jpeg"

            processed_bytes = output.getvalue()
            width, height = img.size
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            "The uploaded file could not be read as a valid image. Please try another JPG, PNG, or WEBP file."
        ) from exc

    encoded = base64.b64encode(processed_bytes).decode("ascii")
    return PreparedImage(
        raw_bytes=processed_bytes,
        mime_type=mime_type,
        base64_data=encoded,
        width=width,
        height=height,
        original_filename=filename or "upload",
    )
