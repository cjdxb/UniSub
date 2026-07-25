"""SourceSubscription model."""
import secrets
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.extensions import Base


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class SourceSubscription(Base):
    __tablename__ = "source_subscriptions"

    id = Column(
        String(32), primary_key=True, default=lambda: "src_" + secrets.token_urlsafe(16)
    )
    user_id = Column(String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(128), nullable=False)
    source_url_hash = Column(String(64), nullable=False)
    source_url_encrypted = Column(Text, nullable=False)
    url_display = Column(String(255), nullable=False)   # domain + redacted digest
    user_agent = Column(String(512), nullable=True)
    enabled = Column(Boolean, nullable=False, default=True)
    node_cache_ttl_seconds = Column(
        Integer,
        nullable=False,
        default=86400,
        server_default="86400",
    )

    last_fetch_at = Column(DateTime, nullable=True)
    last_error_code = Column(String(64), nullable=True)
    last_error_key = Column(String(128), nullable=True)
    last_error_params = Column(Text, nullable=True)     # JSON
    last_error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    # Relationships
    user = relationship("User", back_populates="source_subscriptions")
    conversion_sources = relationship(
        "ConversionSource", back_populates="source_subscription", cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.user_id,
            "name": self.name,
            "urlDisplay": self.url_display,
            "userAgent": self.user_agent,
            "enabled": self.enabled,
            "nodeCacheTtlSeconds": self.node_cache_ttl_seconds,
            "lastFetchAt": self.last_fetch_at.isoformat() if self.last_fetch_at else None,
            "lastErrorCode": self.last_error_code,
            "lastErrorKey": self.last_error_key,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }
