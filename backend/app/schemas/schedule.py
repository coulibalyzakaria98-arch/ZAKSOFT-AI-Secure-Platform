from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ScheduleUpdateRequest(BaseModel):
    frequency: str  # none | weekly | monthly
    day_of_week: Optional[int] = None  # 0=Monday .. 6=Sunday, for weekly
    day_of_month: Optional[int] = None  # 1-28, for monthly
    alert_threshold: int = 50
    alert_email: Optional[str] = None


class WebsiteScheduleOut(BaseModel):
    website_id: str
    url: str
    name: str
    frequency: str
    day_of_week: Optional[int] = None
    day_of_month: Optional[int] = None
    alert_threshold: int = 50
    alert_email: Optional[str] = None
    last_run_at: Optional[datetime] = None
