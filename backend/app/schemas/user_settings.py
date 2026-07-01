"""User settings request schema."""
from typing import Optional, List, Any
from pydantic import BaseModel


class UpdateUserSettingsSchema(BaseModel):
    locale: Optional[str] = None
    defaultRuleId: Optional[str] = None
    defaultAutoRenameNodes: Optional[bool] = None
    filterKeywords: Optional[List[str]] = None
    keepKeywords: Optional[List[str]] = None
    renameRules: Optional[List[Any]] = None
    removeEmoji: Optional[bool] = None
    removeMultiplier: Optional[bool] = None
    removeInfoNodes: Optional[bool] = None
