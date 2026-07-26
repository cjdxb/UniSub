"""Conversion model."""
import secrets
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer, ForeignKey
from sqlalchemy.orm import relationship

from app.extensions import Base
from app.services.output_formats import DEFAULT_OUTPUT_FORMAT


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Conversion(Base):
    __tablename__ = "conversions"

    id = Column(
        String(32), primary_key=True, default=lambda: "conv_" + secrets.token_urlsafe(16)
    )
    user_id = Column(String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(128), nullable=False)
    rule_id = Column(String(32), ForeignKey("subscription_rules.id"), nullable=True)
    auto_rename_nodes = Column(Boolean, nullable=False, default=False)
    output_format = Column(
        String(32), nullable=False, default=DEFAULT_OUTPUT_FORMAT,
        server_default=DEFAULT_OUTPUT_FORMAT,
    )

    token_hash = Column(String(64), unique=True, nullable=False)
    token_plain = Column(String(255), nullable=False)
    token_display = Column(String(64), nullable=False)
    token_expires_at = Column(DateTime, nullable=True)
    token_rotated_at = Column(DateTime, nullable=True)

    node_count = Column(Integer, nullable=True)
    last_yaml = Column(Text, nullable=True)
    last_definition_hash = Column(String(64), nullable=True)
    last_node_names = Column(Text, nullable=True)   # JSON

    last_success_at = Column(DateTime, nullable=True)
    last_refresh_at = Column(DateTime, nullable=True)
    last_error_code = Column(String(64), nullable=True)
    last_error_key = Column(String(128), nullable=True)
    last_error_params = Column(Text, nullable=True)   # JSON
    last_error_message = Column(Text, nullable=True)

    status = Column(String(20), nullable=False, default="active")  # active/deleted/disabled

    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    # Relationships
    user = relationship("User", back_populates="conversions")
    rule = relationship("SubscriptionRule")
    conversion_sources = relationship(
        "ConversionSource", back_populates="conversion",
        cascade="all, delete-orphan",
        order_by="ConversionSource.sort_order"
    )
    logs = relationship(
        "ConversionLog", back_populates="conversion", cascade="all, delete-orphan"
    )

    def to_dict(self, include_yaml=False):
        data = {
            "id": self.id,
            "userId": self.user_id,
            "name": self.name,
            "ruleId": self.rule_id,
            "autoRenameNodes": self.auto_rename_nodes,
            "outputFormat": self.output_format or DEFAULT_OUTPUT_FORMAT,
            "tokenDisplay": self.token_display,
            "tokenExpiresAt": self.token_expires_at.isoformat() if self.token_expires_at else None,
            "tokenRotatedAt": self.token_rotated_at.isoformat() if self.token_rotated_at else None,
            "nodeCount": self.node_count,
            "lastSuccessAt": self.last_success_at.isoformat() if self.last_success_at else None,
            "lastRefreshAt": self.last_refresh_at.isoformat() if self.last_refresh_at else None,
            "lastErrorCode": self.last_error_code,
            "lastErrorKey": self.last_error_key,
            "status": self.status,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
            "sourceIds": [cs.source_subscription_id for cs in self.conversion_sources],
        }
        if include_yaml:
            data["lastYaml"] = self.last_yaml
        return data
