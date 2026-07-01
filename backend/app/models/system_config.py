"""SystemConfig model — key/value store for system-wide settings."""
import json
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, DateTime, TypeDecorator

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
        try:
            return json.loads(value)
        except Exception:
            return value


class SystemConfig(Base):
    __tablename__ = "system_configs"

    key = Column(String(128), primary_key=True)
    value = Column(JsonText, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    def to_dict(self):
        return {"key": self.key, "value": self.value}
