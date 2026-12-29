"""Configuration endpoints (EP-19, EP-20).

EP-19: GET /api/v1/config — Fetch current system configuration (CFG-01 through CFG-12)
EP-20: PATCH /api/v1/config — Update system configuration settings

Configuration from F-14. Changes to CFG-01–04 trigger immediate signal recalculation.
"""

import re
import uuid
from datetime import datetime, timezone
from typing import Literal, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from app.config import settings

router = APIRouter()

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def get_current_user_id() -> uuid.UUID:
    return uuid.UUID("00000000-0000-0000-0000-000000000001")


class ConfigUpdate(BaseModel):
    work_hours_start: Optional[str] = None
    work_hours_end: Optional[str] = None
    after_hours_threshold_mins: Optional[int] = Field(default=None, ge=0, le=1440)
    work_days: Optional[list[Literal["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]]] = None
    demo_mode_enabled: Optional[bool] = None
    demo_actor_name: Optional[str] = Field(default=None, max_length=100)
    timezone: Optional[str] = Field(default=None, max_length=64)
    data_retention_days: Optional[int] = Field(default=None, ge=1, le=3650)
    score_refresh_interval_mins: Optional[int] = Field(default=None, ge=1, le=1440)
    focus_block_duration_mins: Optional[int] = Field(default=None, ge=5, le=720)
    back_to_back_gap_threshold_mins: Optional[int] = Field(default=None, ge=0, le=480)
    weekend_alert_enabled: Optional[bool] = None

    @field_validator("work_hours_start", "work_hours_end")
    @classmethod
    def validate_time(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not TIME_PATTERN.match(value):
            raise ValueError("Time must use 24-hour HH:MM format")
        return value

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise ValueError("Unknown timezone")
        return value


@router.get("")
async def get_config(user_id: uuid.UUID = Depends(get_current_user_id)):
    """EP-19: Fetch current system configuration."""
    return {
        "config": {
            "work_hours_start": settings.work_hours_start,
            "work_hours_end": settings.work_hours_end,
            "after_hours_threshold_mins": settings.after_hours_threshold_mins,
            "work_days": settings.work_days,
            "demo_mode_enabled": settings.demo_mode_enabled,
            "demo_actor_name": settings.demo_actor_name,
            "timezone": settings.timezone,
            "data_retention_days": settings.data_retention_days,
            "score_refresh_interval_mins": settings.score_refresh_interval_mins,
            "focus_block_duration_mins": settings.focus_block_duration_mins,
            "back_to_back_gap_threshold_mins": settings.back_to_back_gap_threshold_mins,
            "weekend_alert_enabled": settings.weekend_alert_enabled,
        }
    }


@router.patch("")
async def update_config(
    body: ConfigUpdate,
    user_id: uuid.UUID = Depends(get_current_user_id),
):
    """EP-20: Update system configuration settings."""
    updated_fields = {}

    for field_name in ConfigUpdate.model_fields:
        value = getattr(body, field_name)
        if value is not None:
            setattr(settings, field_name, value)
            updated_fields[field_name] = value

    return {
        "config": updated_fields,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
