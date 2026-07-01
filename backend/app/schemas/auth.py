"""Auth request schemas."""
from pydantic import BaseModel, field_validator


class LoginSchema(BaseModel):
    username: str
    password: str

    @field_validator("username", "password")
    @classmethod
    def not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Field must not be empty")
        return v
