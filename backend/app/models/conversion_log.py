"""ConversionLog model."""
import secrets
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer, ForeignKey
from sqlalchemy.orm import relationship

from app.extensions import Base


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ConversionLog(Base):
    __tablename__ = "conversion_logs"

    id = Column(
        String(32), primary_key=True, default=lambda: "clog_" + secrets.token_urlsafe(16)
    )
    conversion_id = Column(
        String(32), ForeignKey("conversions.id", ondelete="CASCADE"), nullable=False
    )
    user_id = Column(String(32), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(32), nullable=False)   # create/refresh/manual_refresh/token_pull
    success = Column(Boolean, nullable=False, default=True)
    error_code = Column(String(64), nullable=True)
    error_key = Column(String(128), nullable=True)
    error_params = Column(Text, nullable=True)    # JSON
    error_message = Column(Text, nullable=True)
    node_count = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    # Relationships
    conversion = relationship("Conversion", back_populates="logs")

    def to_dict(self):
        return {
            "id": self.id,
            "conversionId": self.conversion_id,
            "userId": self.user_id,
            "action": self.action,
            "success": self.success,
            "errorCode": self.error_code,
            "errorKey": self.error_key,
            "nodeCount": self.node_count,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }
