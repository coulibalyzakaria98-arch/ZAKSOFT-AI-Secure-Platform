from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.website import Website
from app.models.schedule import ScanSchedule
from app.schemas.schedule import ScheduleUpdateRequest, WebsiteScheduleOut
from app.services import scheduler as scheduler_service
from app.services.team import get_accessible_owner_ids

router = APIRouter(prefix="/websites", tags=["Websites"])

VALID_FREQUENCIES = {"none", "weekly", "monthly"}


def _to_out(website: Website, sched: ScanSchedule | None) -> WebsiteScheduleOut:
    return WebsiteScheduleOut(
        website_id=website.id,
        url=website.url,
        name=website.name,
        frequency=sched.frequency if sched else "none",
        day_of_week=sched.day_of_week if sched else None,
        day_of_month=sched.day_of_month if sched else None,
        alert_threshold=sched.alert_threshold if sched else 50,
        alert_email=sched.alert_email if sched else None,
        last_run_at=sched.last_run_at if sched else None,
    )


@router.get("", response_model=list[WebsiteScheduleOut])
def list_websites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Websites owned by the current user or any team owner they're a viewer under, each with its schedule."""
    owner_ids = get_accessible_owner_ids(db, current_user.id)
    websites = db.query(Website).filter(Website.user_id.in_(owner_ids)).order_by(Website.created_at.desc()).all()
    schedules_by_website = {
        s.website_id: s
        for s in db.query(ScanSchedule).filter(
            ScanSchedule.website_id.in_([w.id for w in websites])
        ).all()
    } if websites else {}

    return [_to_out(w, schedules_by_website.get(w.id)) for w in websites]


@router.put("/{website_id}/schedule", response_model=WebsiteScheduleOut)
def update_schedule(
    website_id: str,
    req: ScheduleUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    website = db.query(Website).filter(Website.id == website_id, Website.user_id == current_user.id).first()
    if not website:
        raise HTTPException(status_code=404, detail="Site introuvable")

    if req.frequency not in VALID_FREQUENCIES:
        raise HTTPException(status_code=400, detail=f"Fréquence invalide. Choisir parmi : {', '.join(sorted(VALID_FREQUENCIES))}")
    if req.frequency == "weekly" and req.day_of_week is not None and not (0 <= req.day_of_week <= 6):
        raise HTTPException(status_code=400, detail="day_of_week doit être entre 0 (lundi) et 6 (dimanche)")
    if req.frequency == "monthly" and req.day_of_month is not None and not (1 <= req.day_of_month <= 28):
        raise HTTPException(status_code=400, detail="day_of_month doit être entre 1 et 28")
    if not (0 <= req.alert_threshold <= 100):
        raise HTTPException(status_code=400, detail="alert_threshold doit être entre 0 et 100")

    sched = db.query(ScanSchedule).filter(ScanSchedule.website_id == website_id).first()
    if not sched:
        sched = ScanSchedule(website_id=website_id)
        db.add(sched)

    sched.frequency = req.frequency
    sched.day_of_week = req.day_of_week
    sched.day_of_month = req.day_of_month
    sched.alert_threshold = req.alert_threshold
    sched.alert_email = req.alert_email
    db.commit()
    db.refresh(sched)

    scheduler_service.upsert_job(website_id, website.url, req.frequency, req.day_of_week, req.day_of_month)

    return _to_out(website, sched)
