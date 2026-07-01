"""User model."""
import secrets
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import relationship

from app.extensions import Base


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(String(32), primary_key=True, default=lambda: "usr_" + secrets.token_urlsafe(16))
    username = Column(String(64), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")   # admin / user
    status = Column(String(20), nullable=False, default="active")  # active / disabled
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    # Relationships
    source_subscriptions = relationship(
        "SourceSubscription", back_populates="user", cascade="all, delete-orphan"
    )
    conversions = relationship(
        "Conversion", back_populates="user", cascade="all, delete-orphan"
    )
    subscription_rules = relationship(
        "SubscriptionRule", back_populates="user", cascade="all, delete-orphan",
        foreign_keys="SubscriptionRule.user_id"
    )
    settings = relationship(
        "UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "status": self.status,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }
