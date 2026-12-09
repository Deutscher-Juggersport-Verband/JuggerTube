"""Profilbilder: JPG, PNG, WebP, max. 2 MB, quadratisch auf 256x256 px zugeschnitten."""

import io
import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from .schemas import ValidationFailed

MAX_BYTES = 2 * 1024 * 1024
SIZE = (256, 256)
FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def _error(code: str, message: str) -> ValidationFailed:
    return ValidationFailed([{"field": "picture", "code": code, "message": message}])


def picture_dir() -> Path:
    path = Path(current_app.config["UPLOAD_FOLDER"]) / "pictures"
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_picture(file_storage) -> str:
    """Prüft, schneidet zu und speichert das Bild; liefert den Dateinamen."""
    if file_storage is None or not file_storage.filename:
        raise _error("missing", "No file uploaded")
    data = file_storage.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise _error("file_too_large", "File must not be larger than 2 MB")

    try:
        image = Image.open(io.BytesIO(data))
        image_format = image.format
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise _error("invalid_format", "Allowed formats: JPG, PNG, WebP") from None
    if image_format not in FORMATS:
        raise _error("invalid_format", "Allowed formats: JPG, PNG, WebP")

    image = ImageOps.exif_transpose(image)
    image = ImageOps.fit(image, SIZE, method=Image.Resampling.LANCZOS)
    if image_format == "JPEG" and image.mode != "RGB":
        image = image.convert("RGB")

    filename = f"{uuid.uuid4().hex}.{FORMATS[image_format]}"
    image.save(picture_dir() / filename, format=image_format)
    return filename


def delete_picture(filename: str | None) -> None:
    if filename:
        (picture_dir() / filename).unlink(missing_ok=True)
