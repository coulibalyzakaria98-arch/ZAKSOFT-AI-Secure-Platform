def test_scan_private_ip_blocked(client):
    resp = client.post("/api/scan", json={"url": "http://127.0.0.1"})
    assert resp.status_code == 400
    assert "non autorisée" in resp.json()["detail"]


def test_scan_localhost_blocked(client):
    resp = client.post("/api/scan", json={"url": "http://localhost"})
    assert resp.status_code == 400


def test_list_scans_includes_vulnerability_summary(client):
    reg = client.post("/api/auth/register", json={
        "email": "history@example.com", "password": "pass1234", "full_name": "",
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    save = client.post(
        "/api/scan/save",
        json={"url": "https://example.com", "website_name": "Example"},
        headers=headers,
    )
    assert save.status_code == 200

    history = client.get("/api/scans", headers=headers)
    assert history.status_code == 200
    items = history.json()
    assert len(items) == 1
    item = items[0]
    assert "critical_count" in item
    assert "warning_count" in item
    assert "info_count" in item
    assert item["critical_count"] + item["warning_count"] + item["info_count"] > 0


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


def _register_and_token(client, email):
    resp = client.post("/api/auth/register", json={
        "email": email, "password": "pass1234", "full_name": "",
    })
    return resp.json()["access_token"]


def test_pdf_export_for_saved_scan(client):
    token = _register_and_token(client, "pdfuser@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    save = client.post(
        "/api/scan/save",
        json={"url": "https://example.com", "website_name": "Example"},
        headers=headers,
    )
    assert save.status_code == 200
    scan_id = save.json()["scan_id"]

    pdf = client.get(f"/api/scan/{scan_id}/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_pdf_export_unknown_scan_404(client):
    token = _register_and_token(client, "pdfuser2@example.com")
    resp = client.get("/api/scan/does-not-exist/pdf", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 404


def test_pdf_export_scoped_to_owner(client):
    token_a = _register_and_token(client, "owner-a@example.com")
    token_b = _register_and_token(client, "owner-b@example.com")

    save = client.post(
        "/api/scan/save",
        json={"url": "https://example.com", "website_name": "Example"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    scan_id = save.json()["scan_id"]

    resp = client.get(f"/api/scan/{scan_id}/pdf", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.status_code == 404


def test_bulk_pdf_export_requires_auth(client):
    resp = client.get("/api/scans/export/pdf")
    assert resp.status_code in (401, 403)


def test_bulk_pdf_export_empty_history(client):
    token = _register_and_token(client, "bulkempty@example.com")
    resp = client.get("/api/scans/export/pdf", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")


def _pdf_text(content: bytes) -> str:
    from io import BytesIO
    from pypdf import PdfReader
    reader = PdfReader(BytesIO(content))
    return "\n".join(page.extract_text() for page in reader.pages)


def test_bulk_pdf_export_lists_all_scans(client):
    token = _register_and_token(client, "bulkuser@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/api/scan/save", json={"url": "http://example.com", "website_name": "Example HTTP"}, headers=headers)
    client.post("/api/scan/save", json={"url": "https://example.com", "website_name": "Example HTTPS"}, headers=headers)

    resp = client.get("/api/scans/export/pdf", headers=headers)
    assert resp.status_code == 200
    assert resp.content.startswith(b"%PDF")

    text = _pdf_text(resp.content)
    assert text.count("example.com") == 2
    assert "Récapitulatif de 2 scan(s)" in text


def test_bulk_pdf_export_scoped_to_owner(client):
    token_a = _register_and_token(client, "bulk-owner-a@example.com")
    token_b = _register_and_token(client, "bulk-owner-b@example.com")

    client.post(
        "/api/scan/save",
        json={"url": "https://example.com", "website_name": "Example"},
        headers={"Authorization": f"Bearer {token_a}"},
    )

    resp = client.get("/api/scans/export/pdf", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.status_code == 200
    # owner B has no scans of their own — PDF should not mention owner A's URL
    text = _pdf_text(resp.content)
    assert "example.com" not in text
    assert "Récapitulatif de 0 scan(s)" in text
