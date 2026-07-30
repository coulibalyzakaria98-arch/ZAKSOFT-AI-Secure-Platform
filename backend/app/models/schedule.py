import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from app.database.connection import Base


class ScanSchedule(Base):
    """
    Deliberately its own table rather than new columns on Website —
    there's no migration tooling here, and Base.metadata.create_all()
    only creates missing tables, it never alters an existing one (the
    production `websites` table already exists on Render's Postgres).
    """
    __tablename__ = "scan_schedules"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    website_id = Column(String, ForeignKey("websites.id"), unique=True, nullable=False)
    frequency = Column(String, default="none")  # none | weekly | monthly
    day_of_week = Column(Integer, nullable=True)  # 0=Monday .. 6=Sunday (weekly)
    day_of_month = Column(Integer, nullable=True)  # 1-28 (monthly)
    alert_threshold = Column(Integer, default=50)
    alert_email = Column(String, nullable=True)
    last_run_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
