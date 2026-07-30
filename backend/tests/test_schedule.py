import asyncio

from app.database.connection import SessionLocal
from app.models.scan import Scan
from app.services import scheduler as scheduler_service
from app.services.email import send_alert_email


def _register_and_token(client, email):
    resp = client.post("/api/auth/register", json={
        "email": email, "password": "pass1234", "full_name": "",
    })
    return resp.json()["access_token"]


def _save_scan(client, token, url="https://example.com"):
    resp = client.post(
        "/api/scan/save",
        json={"url": url, "website_name": "Example"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    websites = client.get("/api/websites", headers={"Authorization": f"Bearer {token}"}).json()
    return next(w for w in websites if w["url"] == url)["website_id"]


def test_list_websites_empty_for_new_user(client):
    token = _register_and_token(client, "nowebsites@example.com")
    resp = client.get("/api/websites", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_websites_shows_default_schedule(client):
    token = _register_and_token(client, "defaultsched@example.com")
    website_id = _save_scan(client, token)
    resp = client.get("/api/websites", headers={"Authorization": f"Bearer {token}"})
    body = resp.json()
    assert len(body) == 1
    assert body[0]["website_id"] == website_id
    assert body[0]["frequency"] == "none"
    assert body[0]["alert_threshold"] == 50


def test_update_schedule_weekly_registers_scheduler_job(client):
    token = _register_and_token(client, "weekly@example.com")
    website_id = _save_scan(client, token)

    resp = client.put(
        f"/api/websites/{website_id}/schedule",
        json={"frequency": "weekly", "day_of_week": 2, "alert_threshold": 60, "alert_email": "owner@example.com"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["frequency"] == "weekly"
    assert body["day_of_week"] == 2
    assert body["alert_threshold"] == 60

    job = scheduler_service.scheduler.get_job(f"scan_schedule_{website_id}")
    assert job is not None


def test_update_schedule_none_removes_scheduler_job(client):
    token = _register_and_token(client, "cancelsched@example.com")
    website_id = _save_scan(client, token)

    client.put(
        f"/api/websites/{website_id}/schedule",
        json={"frequency": "weekly"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert scheduler_service.scheduler.get_job(f"scan_schedule_{website_id}") is not None

    client.put(
        f"/api/websites/{website_id}/schedule",
        json={"frequency": "none"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert scheduler_service.scheduler.get_job(f"scan_schedule_{website_id}") is None


def test_update_schedule_unknown_website_404(client):
    token = _register_and_token(client, "unknownsite@example.com")
    resp = client.put(
        "/api/websites/does-not-exist/schedule",
        json={"frequency": "weekly"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404


def test_update_schedule_invalid_frequency_400(client):
    token = _register_and_token(client, "badfreq@example.com")
    website_id = _save_scan(client, token)
    resp = client.put(
        f"/api/websites/{website_id}/schedule",
        json={"frequency": "daily"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 400


def test_update_schedule_invalid_day_of_week_400(client):
    token = _register_and_token(client, "badday@example.com")
    website_id = _save_scan(client, token)
    resp = client.put(
        f"/api/websites/{website_id}/schedule",
        json={"frequency": "weekly", "day_of_week": 9},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 400


def test_update_schedule_scoped_to_owner(client):
    token_a = _register_and_token(client, "owner-sched-a@example.com")
    token_b = _register_and_token(client, "owner-sched-b@example.com")
    website_id = _save_scan(client, token_a)

    resp = client.put(
        f"/api/websites/{website_id}/schedule",
        json={"frequency": "weekly"},
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert resp.status_code == 404


def test_rehydrate_jobs_reregisters_after_restart_simulation(client):
    token = _register_and_token(client, "rehydrate@example.com")
    website_id = _save_scan(client, token)

    client.put(
        f"/api/websites/{website_id}/schedule",
        json={"frequency": "monthly", "day_of_month": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert scheduler_service.scheduler.get_job(f"scan_schedule_{website_id}") is not None

    # Simulate a process restart: the in-memory scheduler forgets everything.
    scheduler_service.scheduler.remove_all_jobs()
    assert scheduler_service.scheduler.get_job(f"scan_schedule_{website_id}") is None

    scheduler_service.rehydrate_jobs()
    job = scheduler_service.scheduler.get_job(f"scan_schedule_{website_id}")
    assert job is not None


def test_send_alert_email_noop_without_api_key():
    sent = send_alert_email("owner@example.com", "https://example.com", 30, 50, [])
    assert sent is False


def test_run_scheduled_scan_saves_scan_and_report(client):
    token = _register_and_token(client, "runscheduled@example.com")
    website_id = _save_scan(client, token)  # one Scan already exists from this

    asyncio.run(scheduler_service._run_scheduled_scan(website_id, "https://example.com"))

    db = SessionLocal()
    try:
        scans = db.query(Scan).filter(Scan.website_id == website_id).all()
        assert len(scans) == 2  # the manual save + the scheduled run
        assert all(s.report is not None for s in scans)
    finally:
        db.close()
