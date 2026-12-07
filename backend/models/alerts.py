"""Hearing reminder settings and job results."""

from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class AlertSettings(BaseModel):
    email_enabled: bool = False
    email: Optional[EmailStr] = None
    days_before: List[int] = Field(default_factory=lambda: [1, 3])

    @field_validator("days_before")
    @classmethod
    def valid_days(cls, v: List[int]) -> List[int]:
        days = sorted({d for d in v if 0 <= d <= 30})
        if not days:
            raise ValueError("Pick at least one reminder day between 0 and 30")
        return days


class ReminderRunResult(BaseModel):
    users_checked: int
    reminders_sent: int
    skipped_already_sent: int
    email_configured: bool
