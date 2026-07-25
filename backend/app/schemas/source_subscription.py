"""Source subscription request schemas."""
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class CreateSourceSubscriptionSchema(BaseModel):
    name: str
    url: str
    userAgent: Optional[str] = None
    nodeCacheTtlSeconds: int = Field(default=86400, ge=600, le=604800)

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("name must not be empty")
        return v.strip()

    @field_validator("url")
    @classmethod
    def url_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("url must not be empty")
        return v.strip()


class UpdateSourceSubscriptionSchema(BaseModel):
    name: Optional[str] = None
    url: Optional[str] = None
    userAgent: Optional[str] = None
    enabled: Optional[bool] = None
    nodeCacheTtlSeconds: Optional[int] = Field(default=None, ge=600, le=604800)

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v):
        if v is None:
            return v
        if not v.strip():
            raise ValueError("name must not be empty")
        return v.strip()

    @field_validator("url")
    @classmethod
    def url_not_empty(cls, v):
        if v is None:
            return v
        if not v.strip():
            raise ValueError("url must not be empty")
        return v.strip()
