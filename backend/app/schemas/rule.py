"""Rule request schemas."""
from typing import Optional
from pydantic import BaseModel, field_validator


class CreateRuleSchema(BaseModel):
    name: str
    content: str

    @field_validator("name", "content")
    @classmethod
    def not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Field must not be empty")
        return v


class UpdateRuleSchema(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    enabled: Optional[bool] = None


class ValidateRuleSchema(BaseModel):
    content: str
