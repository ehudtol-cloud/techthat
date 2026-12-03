from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.schemas.auth import Email


class ContactIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    email: Email
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
