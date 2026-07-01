"""UserSettings model."""
import json
import secrets
from datetime import datetime, timezone

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text, TypeDecorator
from sqlalchemy.orm import relationship

from app.extensions import Base


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class JsonText(TypeDecorator):
    """Stores a Python object as JSON text (SQLite-compatible)."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return json.dumps(value, ensure_ascii=False)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return json.loads(value)


class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(
        String(32), primary_key=True, default=lambda: "uset_" + secrets.token_urlsafe(16)
    )
    user_id = Column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    locale = Column(String(20), nullable=True)
    default_rule_id = Column(String(32), ForeignKey("subscription_rules.id"), nullable=True)
    default_auto_rename_nodes = Column(Boolean, nullable=False, default=False)

    filter_keywords = Column(JsonText, nullable=True)   # list[str]
    keep_keywords = Column(JsonText, nullable=True)      # list[str]
    rename_rules = Column(JsonText, nullable=True)       # list[{type, pattern, replacement}]
    remove_emoji = Column(Boolean, nullable=False, default=True)
    remove_multiplier = Column(Boolean, nullable=False, default=True)
    remove_info_nodes = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    # Relationships
    user = relationship("User", back_populates="settings")

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.user_id,
            "locale": self.locale,
            "defaultRuleId": self.default_rule_id,
            "defaultAutoRenameNodes": self.default_auto_rename_nodes,
            "filterKeywords": self.filter_keywords or [],
            "keepKeywords": self.keep_keywords or [],
            "renameRules": self.rename_rules or [],
            "removeEmoji": self.remove_emoji,
            "removeMultiplier": self.remove_multiplier,
            "removeInfoNodes": self.remove_info_nodes,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }
