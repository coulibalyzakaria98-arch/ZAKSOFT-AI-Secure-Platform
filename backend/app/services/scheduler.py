"""Scheduled re-scanning of saved websites.

Uses AsyncIOScheduler (not BackgroundScheduler) because it integrates
with FastAPI's own running event loop, so job functions can be genuinely
async and reuse run_full_scan() directly instead of duplicating scan
logic in a sync wrapper.

Jobs live in memory only — they don't survive a process restart or
redeploy. rehydrate_jobs() is called on FastAPI startup to re-register
every active schedule from the database, which is what makes restarts
safe: without it, a scheduled scan would silently stop firing forever
after the first deploy.
"""
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.database.connection import SessionLocal
from app.services.scanner import run_full_scan
from app.services.ai_report import generate_security_report
from app.services.email import send_alert_email

scheduler = AsyncIOScheduler()


def ensure_started() -> None:
    """(Re)bind and start the scheduler against the currently running event loop.

    AsyncIOScheduler binds to whichever loop is running at start() time. In
    production this runs once against uvicorn's single long-lived loop. In
    tests, each TestClient spins up its own loop — a scheduler still marked
    "running" from a previous one holds a stale, closed loop, and even
    shutdown() on it fails because that also touches the dead loop. So a
    still-running scheduler is replaced outright rather than shut down.
    """
    global scheduler
    if scheduler.running:
        scheduler = AsyncIOScheduler()
    scheduler.start()


def _job_id(website_id: str) -> str:
    return f"scan_schedule_{website_id}"


def remove_job(website_id: str) -> None:
    job_id = _job_id(website_id)
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)


def upsert_job(website_id: str, url: str, frequency: str, day_of_week: int | None, day_of_month: int | None) -> None:
    if frequency == "none":
        remove_job(website_id)
        return

    if frequency == "weekly":
        trigger = CronTrigger(day_of_week=day_of_week if day_of_week is not None else 0, hour=8, minute=0)
    elif frequency == "monthly":
        trigger = CronTrigger(day=day_of_month if day_of_month is not None else 1, hour=8, minute=0)
    else:
        raise ValueError(f"Fréquence inconnue : {frequency}")

    scheduler.add_job(
        _run_scheduled_scan,
        trigger=trigger,
        id=_job_id(website_id),
        args=[website_id, url],
        replace_existing=True,
    )


async def _run_scheduled_scan(website_id: str, url: str) -> None:
    from app.models.scan import Scan, Report
    from app.models.schedule import ScanSchedule

    db = SessionLocal()
    try:
        scan_data, ssl_data = await run_full_scan(url)
        ai_report = generate_security_report(scan_data, ssl_data)

        scan = Scan(
            website_id=website_id,
            score=scan_data["score"],
            ssl_valid=ssl_data.get("valid", False),
            ssl_expiry_days=ssl_data.get("expiry_days", 0),
            ssl_protocol=ssl_data.get("protocol", ""),
            headers=scan_data["headers"],
            tech_stack=scan_data["tech_stack"],
            vulnerabilities=scan_data["vulnerabilities"],
            status="completed",
        )
        db.add(scan)
        db.flush()
        db.add(Report(
            scan_id=scan.id,
            ai_summary=ai_report.get("summary", ""),
            ai_dangers=ai_report.get("dangers", ""),
            ai_action_plan=ai_report.get("action_plan", ""),
        ))

        sched = db.query(ScanSchedule).filter(ScanSchedule.website_id == website_id).first()
        if sched:
            sched.last_run_at = datetime.now(timezone.utc)
            if sched.alert_email and scan.score < sched.alert_threshold:
                send_alert_email(sched.alert_email, url, scan.score, sched.alert_threshold, scan_data["vulnerabilities"])

        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def rehydrate_jobs() -> None:
    """Re-register every active schedule on process startup."""
    from app.models.schedule import ScanSchedule
    from app.models.website import Website

    db = SessionLocal()
    try:
        schedules = db.query(ScanSchedule).filter(ScanSchedule.frequency != "none").all()
        for sched in schedules:
            website = db.query(Website).filter(Website.id == sched.website_id).first()
            if website:
                upsert_job(sched.website_id, website.url, sched.frequency, sched.day_of_week, sched.day_of_month)
    finally:
        db.close()
