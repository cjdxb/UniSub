"""Conversion request schemas."""
from typing import Optional, List
from pydantic import BaseModel, field_validator
from app.services.output_formats import validate_output_format


class CreateConversionSchema(BaseModel):
    name: str
    sourceIds: List[str]
    ruleId: Optional[str] = None
    autoRenameNodes: bool = False
    outputFormat: str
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

    @field_validator("outputFormat")
    @classmethod
    def output_format_supported(cls, v):
        return validate_output_format(v)


class UpdateConversionSchema(BaseModel):
    name: Optional[str] = None
    sourceIds: Optional[List[str]] = None
    ruleId: Optional[str] = None
    autoRenameNodes: Optional[bool] = None
    outputFormat: Optional[str] = None

    @field_validator("outputFormat")
    @classmethod
    def output_format_supported(cls, v):
        return validate_output_format(v) if v is not None else v


class TokenExpirationSchema(BaseModel):
    tokenDays: Optional[int] = None  # None means no expiry
