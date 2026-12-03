import asyncio
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.auth.deps import get_current_user
from app.models.user import User
from app.schemas.upload import UploadOut
from app.services.uploads import ALLOWED_CONTENT_TYPES, MAX_UPLOAD_BYTES, upload_image

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("", response_model=UploadOut)
async def upload_app_image(
    file: UploadFile = File(...),
    appId: str = Form(..., pattern=r"^[0-9a-fA-F]{24}$"),
    kind: Literal["icons", "screenshots"] = Form(...),
    user: User = Depends(get_current_user),
):
    """Stores an app icon or screenshot on Cloudinary under `<appId>/<kind>`.

    Returns the hosted URL, which the client saves in the app's `logo` or `screenshots`.
    Input: multipart file (JPEG, PNG, WebP, or GIF, 5 MB max), appId, kind.
    Errors: 401 when not signed in. 415 for unsupported image types, 413 when the file
    exceeds 5 MB, 503 when Cloudinary is not configured.
    """
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail="Unsupported image type")

    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image must be 5 MB or smaller")

    # The Cloudinary SDK call blocks, so run it off the event loop.
    result = await asyncio.to_thread(upload_image, data, f"{appId}/{kind}")
    return UploadOut(**result)
