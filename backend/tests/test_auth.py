def test_register_and_login(client):
    resp = client.post("/api/auth/register", json={
        "email": "test@example.com", "password": "sup3rsecret", "full_name": "Test User",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == "test@example.com"

    resp2 = client.post("/api/auth/login", json={
        "email": "test@example.com", "password": "sup3rsecret",
    })
    assert resp2.status_code == 200
    assert "access_token" in resp2.json()


def test_login_wrong_password(client):
    client.post("/api/auth/register", json={
        "email": "test2@example.com", "password": "correct-pass", "full_name": "",
    })
    resp = client.post("/api/auth/login", json={
        "email": "test2@example.com", "password": "wrong-pass",
    })
    assert resp.status_code == 401


def test_register_duplicate_email_rejected(client):
    payload = {"email": "dup@example.com", "password": "pass1234", "full_name": ""}
    client.post("/api/auth/register", json=payload)
    resp = client.post("/api/auth/register", json=payload)
    assert resp.status_code == 400


def test_register_short_password_rejected(client):
    resp = client.post("/api/auth/register", json={
        "email": "short@example.com", "password": "abc", "full_name": "",
    })
    assert resp.status_code == 422


def test_me_requires_auth(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code in (401, 403)


def test_me_with_valid_token(client):
    register = client.post("/api/auth/register", json={
        "email": "authed@example.com", "password": "pass1234", "full_name": "Authed",
    })
    token = register.json()["access_token"]

    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "authed@example.com"


def test_register_rate_limit_returns_429_after_quota(client):
    for i in range(5):
        resp = client.post("/api/auth/register", json={
            "email": f"user{i}@example.com", "password": "pass1234", "full_name": "",
        })
        assert resp.status_code == 201

    resp = client.post("/api/auth/register", json={
        "email": "user-over-quota@example.com", "password": "pass1234", "full_name": "",
    })
    assert resp.status_code == 429
