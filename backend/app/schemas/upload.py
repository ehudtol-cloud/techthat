from pydantic import BaseModel


class UploadOut(BaseModel):
    """Result of an image upload: the hosted URL and its Cloudinary public id."""

    url: str
    publicId: str
