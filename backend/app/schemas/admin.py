"""Admin request schemas."""
from typing import Optional, Any, Dict
from pydantic import BaseModel, field_validator


class UpdateSystemSettingsSchema(BaseModel):
    siteName: Optional[str] = None
    siteSubtitle: Optional[str] = None
    cacheTtlMinutes: Optional[int] = None
    requestTimeoutSeconds: Optional[int] = None
    maxSubscriptionSizeMb: Optional[float] = None
    maxNodeCount: Optional[int] = None
    fallbackToLastSuccess: Optional[bool] = None
    allowYamlPreview: Optional[bool] = None
    allowYamlDownload: Optional[bool] = None
    defaultTokenDays: Optional[int] = None
    maxTokenDays: Optional[int] = None
    defaultLocale: Optional[str] = None
    supportedLocales: Optional[list] = None

    @field_validator("siteName")
    @classmethod
    def validate_site_name(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("siteName must not be empty")
        if len(v) > 64:
            raise ValueError("siteName must be at most 64 characters")
        return v

    @field_validator("siteSubtitle")
    @classmethod
    def validate_site_subtitle(cls, v):
        if v is None:
            return v
        v = v.strip()
        if len(v) > 160:
            raise ValueError("siteSubtitle must be at most 160 characters")
        return v


class UpdateSystemRuleSchema(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    enabled: Optional[bool] = None


class UpdateTemplateSchema(BaseModel):
    content: str
