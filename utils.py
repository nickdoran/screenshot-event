"""Helpers for preparing images to send to the OpenAI API."""
import base64
from pathlib import Path

IMAGE_MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".webp": "image/webp",
}


def is_image(file_path: Path | str) -> bool:
    """Return True if the file has a supported image extension."""
    return Path(file_path).suffix.lower() in IMAGE_MIME_TYPES


def encode_image(file_path: Path | str) -> str:
    """Return the image as a base64 data URL (data:<mime>;base64,<data>)."""
    file_path = Path(file_path)
    mime_type = IMAGE_MIME_TYPES.get(file_path.suffix.lower(), "image/png")
    image_base64 = base64.b64encode(file_path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{image_base64}"
