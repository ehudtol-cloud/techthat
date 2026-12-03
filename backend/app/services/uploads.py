"""Cloudinary image uploads. Files are stored in `<app id>/<kind>` folders."""

import io

import cloudinary
import cloudinary.uploader
from fastapi import HTTPException

from app.config import get_settings

ALLOWED_CONTENT_TYPES = frozenset({"image/png", "image/jpeg", "image/webp", "image/gif"})
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def upload_image(data: bytes, folder: str) -> dict[str, str]:
    """Uploads image bytes to Cloudinary (blocking call; run it in a worker thread).

    :param data: Raw image bytes, already validated for type and size.
    :param folder: Cloudinary folder path, e.g. `<app id>/icons`.
    :returns: Dict with `url` (HTTPS) and `publicId` of the stored image.
    :raises HTTPException: 503 when Cloudinary credentials are not configured.
    """
    settings = get_settings()
    if not (
        settings.cloudinary_cloud_name
        and settings.cloudinary_api_key
        and settings.cloudinary_api_secret
    ):
        raise HTTPException(status_code=503, detail="Image uploads are not configured")

    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
        secure=True,
    )
    result = cloudinary.uploader.upload(
        io.BytesIO(data),
        folder=folder,
        resource_type="image",
        unique_filename=True,
        overwrite=False,
    )
    return {"url": result["secure_url"], "publicId": result["public_id"]}
