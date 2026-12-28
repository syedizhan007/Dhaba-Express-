"""Small, validated dish photos stored in SQL for serverless persistence."""

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError
from fastapi import HTTPException

MAX_UPLOAD_BYTES = 1_000_000
MAX_DIMENSION = 2000
SUPPORTED = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def sanitize_image(data: bytes, declared_type: str | None) -> tuple[bytes, str]:
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Photo must be 1 MB or less")
    if declared_type not in SUPPORTED.values():
        raise HTTPException(status_code=422, detail="Use a JPEG, PNG or WebP photo")
    try:
        with Image.open(BytesIO(data)) as image:
            actual = image.format
            if SUPPORTED.get(actual) != declared_type:
                raise ValueError("Image type does not match its content")
            if max(image.size) > MAX_DIMENSION or min(image.size) < 1:
                raise ValueError("Image dimensions must be 1–2000 pixels")
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image = ImageOps.exif_transpose(image)
            output = BytesIO()
            if image.mode in {"RGBA", "LA"} or "transparency" in image.info:
                image.convert("RGBA").save(output, format="PNG", optimize=True)
                mime = "image/png"
            else:
                image.convert("RGB").save(output, format="JPEG", quality=85, optimize=True)
                mime = "image/jpeg"
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(status_code=422, detail="Invalid image content") from error
    result = output.getvalue()
    if len(result) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Processed photo must be 1 MB or less")
    return result, mime
