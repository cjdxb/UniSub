"""ConversionSource model (join table between Conversion and SourceSubscription)."""
import secrets
from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.extensions import Base


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ConversionSource(Base):
    __tablename__ = "conversion_sources"

    id = Column(
        String(32), primary_key=True, default=lambda: "csrc_" + secrets.token_urlsafe(16)
    )
    conversion_id = Column(
        String(32), ForeignKey("conversions.id", ondelete="CASCADE"), nullable=False
    )
    source_subscription_id = Column(
        String(32), ForeignKey("source_subscriptions.id", ondelete="CASCADE"), nullable=False
    )
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    # Relationships
    conversion = relationship("Conversion", back_populates="conversion_sources")
    source_subscription = relationship(
        "SourceSubscription", back_populates="conversion_sources"
    )
