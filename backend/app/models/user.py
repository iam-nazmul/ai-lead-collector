from __future__ import annotations
from datetime import datetime, time
from typing import Optional
from pydantic import BaseModel, UUID4


class UserProfile(BaseModel):
    id: UUID4
    email: str
    timezone: str = "UTC"
    digest_time: str = "07:00"
    digest_enabled: bool = True
    created_at: Optional[datetime] = None


class UserPreferences(BaseModel):
    preferred_stack: list[str] = []
    preferred_types: list[str] = ["contract", "project"]
    min_budget: Optional[int] = None
    max_budget: Optional[int] = None
    remote_only: bool = True


class UserPreferencesUpdate(BaseModel):
    preferred_stack: Optional[list[str]] = None
    preferred_types: Optional[list[str]] = None
    min_budget: Optional[int] = None
    max_budget: Optional[int] = None
    remote_only: Optional[bool] = None
    timezone: Optional[str] = None
    digest_time: Optional[str] = None
    digest_enabled: Optional[bool] = None
