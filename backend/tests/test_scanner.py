def test_scan_private_ip_blocked(client):
    resp = client.post("/api/scan", json={"url": "http://127.0.0.1"})
    assert resp.status_code == 400
    assert "non autorisée" in resp.json()["detail"]


def test_scan_localhost_blocked(client):
    resp = client.post("/api/scan", json={"url": "http://localhost"})
    assert resp.status_code == 400


def test_scan_status_unknown_job_404(client):
    resp = client.get("/api/scan/status/does-not-exist")
    assert resp.status_code == 404


def test_scan_public_url_completes(client):
    # TestClient runs BackgroundTasks synchronously before the response
    # returns, so the job is already finished once this call comes back.
    start = client.post("/api/scan", json={"url": "https://example.com"})
    assert start.status_code == 202
    job_id = start.json()["job_id"]
    assert start.json()["status"] == "pending"

    status = client.get(f"/api/scan/status/{job_id}")
    assert status.status_code == 200
    body = status.json()
    assert body["status"] == "done"
    assert body["result"]["reachable"] is True
    assert "score" in body["result"]


def test_scan_rate_limit_returns_429_after_quota(client):
    for _ in range(5):
        resp = client.post("/api/scan", json={"url": "http://127.0.0.1"})
        assert resp.status_code == 400  # SSRF-blocked, but still counts against the quota

    resp = client.post("/api/scan", json={"url": "http://127.0.0.1"})
    assert resp.status_code == 429


def test_chat_requires_nonempty_message(client):
    resp = client.post("/api/chat", json={"message": "   "})
    assert resp.status_code == 400
