"""Admin request schemas."""
from typing import Optional
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator


class UpdateSystemSettingsSchema(BaseModel):
    siteName: Optional[str] = None
    siteSubtitle: Optional[str] = None
    siteUrl: Optional[str] = None
    outputCacheTtlSeconds: Optional[int] = Field(default=None, ge=0, le=86400)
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

    @field_validator("siteUrl")
    @classmethod
    def validate_site_url(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v:
            return ""
        if len(v) > 255:
            raise ValueError("siteUrl must be at most 255 characters")

        parsed = urlsplit(v)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise ValueError("siteUrl must be an absolute http/https URL")
        if parsed.username or parsed.password:
            raise ValueError("siteUrl must not contain credentials")
        if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
            raise ValueError("siteUrl must not contain a path, query, or fragment")
        if parsed.hostname is None or any(ch.isspace() for ch in parsed.netloc):
            raise ValueError("siteUrl contains an invalid host")
        try:
            parsed.port
        except ValueError as exc:
            raise ValueError("siteUrl contains an invalid port") from exc

        return f"{parsed.scheme.lower()}://{parsed.netloc}"


class UpdateSystemRuleSchema(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    enabled: Optional[bool] = None


class UpdateTemplateSchema(BaseModel):
    content: str
