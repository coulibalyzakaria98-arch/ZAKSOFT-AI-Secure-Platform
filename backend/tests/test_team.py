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


def test_create_invite_returns_link(client):
    token = _register_and_token(client, "owner1@example.com")
    resp = client.post(
        "/api/team/invites",
        json={"email": "viewer1@example.com"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == "viewer1@example.com"
    assert body["status"] == "pending"
    assert "/invite/" in body["invite_link"]


def test_preview_invite_unknown_token_404(client):
    resp = client.get("/api/team/invites/does-not-exist")
    assert resp.status_code == 404


def test_preview_invite_shows_owner_and_existing_account(client):
    owner_token = _register_and_token(client, "owner2@example.com")
    invite = client.post(
        "/api/team/invites",
        json={"email": "newperson@example.com"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    token = invite["invite_link"].rsplit("/", 1)[-1]

    resp = client.get(f"/api/team/invites/{token}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == "newperson@example.com"
    assert body["existing_account"] is False
    assert body["status"] == "pending"


def test_accept_invite_creates_new_account_and_membership(client):
    owner_token = _register_and_token(client, "owner3@example.com")
    _save_scan(client, owner_token)

    invite = client.post(
        "/api/team/invites",
        json={"email": "brandnew@example.com"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    token = invite["invite_link"].rsplit("/", 1)[-1]

    accept = client.post(
        f"/api/team/invites/{token}/accept",
        json={"full_name": "Brand New", "password": "pass1234"},
    )
    assert accept.status_code == 200
    body = accept.json()
    assert body["access_token"] is not None
    assert body["requires_login"] is False

    # The new viewer should now see the owner's scan
    viewer_scans = client.get("/api/scans", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert len(viewer_scans.json()) == 1

    members = client.get("/api/team/members", headers={"Authorization": f"Bearer {owner_token}"}).json()
    assert len(members) == 1
    assert members[0]["email"] == "brandnew@example.com"


def test_accept_invite_without_password_requires_one(client):
    owner_token = _register_and_token(client, "owner4@example.com")
    invite = client.post(
        "/api/team/invites",
        json={"email": "nopassword@example.com"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    token = invite["invite_link"].rsplit("/", 1)[-1]

    resp = client.post(f"/api/team/invites/{token}/accept", json={"full_name": "No Password"})
    assert resp.status_code == 400


def test_accept_invite_existing_account_links_without_password(client):
    owner_token = _register_and_token(client, "owner5@example.com")
    _register_and_token(client, "alreadyhasaccount@example.com")

    invite = client.post(
        "/api/team/invites",
        json={"email": "alreadyhasaccount@example.com"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    token = invite["invite_link"].rsplit("/", 1)[-1]

    resp = client.post(f"/api/team/invites/{token}/accept", json={})
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"] is None
    assert body["requires_login"] is True


def test_accept_invite_twice_fails(client):
    owner_token = _register_and_token(client, "owner6@example.com")
    invite = client.post(
        "/api/team/invites",
        json={"email": "onceonly@example.com"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    token = invite["invite_link"].rsplit("/", 1)[-1]

    client.post(f"/api/team/invites/{token}/accept", json={"full_name": "", "password": "pass1234"})
    resp = client.post(f"/api/team/invites/{token}/accept", json={"full_name": "", "password": "pass1234"})
    assert resp.status_code == 400


def test_stranger_cannot_see_owners_scans(client):
    owner_token = _register_and_token(client, "owner7@example.com")
    _save_scan(client, owner_token)

    stranger_token = _register_and_token(client, "stranger7@example.com")
    resp = client.get("/api/scans", headers={"Authorization": f"Bearer {stranger_token}"})
    assert resp.status_code == 200
    assert resp.json() == []


def test_remove_member(client):
    owner_token = _register_and_token(client, "owner8@example.com")
    invite = client.post(
        "/api/team/invites",
        json={"email": "toremove@example.com"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    token = invite["invite_link"].rsplit("/", 1)[-1]
    client.post(f"/api/team/invites/{token}/accept", json={"full_name": "", "password": "pass1234"})

    members = client.get("/api/team/members", headers={"Authorization": f"Bearer {owner_token}"}).json()
    assert len(members) == 1

    resp = client.delete(
        f"/api/team/members/{members[0]['membership_id']}",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert resp.status_code == 200

    members_after = client.get("/api/team/members", headers={"Authorization": f"Bearer {owner_token}"}).json()
    assert members_after == []
