"""Conversion request schemas."""
from typing import Optional, List
from pydantic import BaseModel, field_validator


class CreateConversionSchema(BaseModel):
    name: str
    sourceIds: List[str]
    ruleId: Optional[str] = None
    autoRenameNodes: bool = False
    tokenDays: Optional[int] = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("name must not be empty")
        return v.strip()

    @field_validator("sourceIds")
    @classmethod
    def sources_not_empty(cls, v):
        if not v:
            raise ValueError("sourceIds must not be empty")
        return v


class UpdateConversionSchema(BaseModel):
    name: Optional[str] = None
    sourceIds: Optional[List[str]] = None
    ruleId: Optional[str] = None
    autoRenameNodes: Optional[bool] = None


class TokenExpirationSchema(BaseModel):
    tokenDays: Optional[int] = None  # None means no expiry
