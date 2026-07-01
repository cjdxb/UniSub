"""SubscriptionRule model."""
import secrets
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.extensions import Base


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class SubscriptionRule(Base):
    __tablename__ = "subscription_rules"

    id = Column(String(32), primary_key=True, default=lambda: "rule_" + secrets.token_urlsafe(16))
    user_id = Column(String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(128), nullable=False)
    content = Column(Text, nullable=False)   # YAML rule content
    is_default = Column(Boolean, nullable=False, default=False)
    is_system = Column(Boolean, nullable=False, default=False)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    # Relationships
    user = relationship("User", back_populates="subscription_rules", foreign_keys=[user_id])

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.user_id,
            "name": self.name,
            "content": self.content,
            "isDefault": self.is_default,
            "isSystem": self.is_system,
            "enabled": self.enabled,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }
