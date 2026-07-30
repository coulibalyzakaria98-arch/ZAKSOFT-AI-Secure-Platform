def _register_and_token(client, email):
    resp = client.post("/api/auth/register", json={
        "email": email, "password": "pass1234", "full_name": "",
    })
    return resp.json()["access_token"]


def test_list_quizzes(client):
    resp = client.get("/api/training/quizzes")
    assert resp.status_code == 200
    quizzes = resp.json()
    assert len(quizzes) >= 3
    assert all("question_count" in q for q in quizzes)


def test_get_quiz_detail(client):
    resp = client.get("/api/training/quizzes/phishing")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == "phishing"
    assert len(body["questions"]) >= 1
    assert "correct" in body["questions"][0]


def test_get_unknown_quiz_404(client):
    resp = client.get("/api/training/quizzes/does-not-exist")
    assert resp.status_code == 404


def test_submit_quiz_requires_auth(client):
    resp = client.post("/api/training/quizzes/phishing/submit", json={"score": 1, "total": 3})
    assert resp.status_code in (401, 403)


def test_submit_quiz_and_stats_update(client):
    token = _register_and_token(client, "quizzer@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    submit = client.post(
        "/api/training/quizzes/phishing/submit",
        json={"score": 2, "total": 3},
        headers=headers,
    )
    assert submit.status_code == 200

    stats = client.get("/api/training/stats", headers=headers)
    assert stats.status_code == 200
    body = stats.json()
    assert body["quizzes_completed"] == 1
    assert body["average_score_percent"] > 0
    assert len(body["recent_results"]) == 1


def test_phishing_simulation_correct_answer(client):
    token = _register_and_token(client, "phisher@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    sim = client.get("/api/training/phishing-simulations/invoice-urgent")
    assert sim.status_code == 200
    is_phishing = sim.json()["is_phishing"]

    submit = client.post(
        "/api/training/phishing-simulations/invoice-urgent/submit",
        json={"answer": is_phishing},
        headers=headers,
    )
    assert submit.status_code == 200
    assert submit.json()["correct"] is True
    assert len(submit.json()["red_flags"]) > 0


def test_phishing_simulation_wrong_answer(client):
    token = _register_and_token(client, "phisher2@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    sim = client.get("/api/training/phishing-simulations/invoice-urgent")
    is_phishing = sim.json()["is_phishing"]

    submit = client.post(
        "/api/training/phishing-simulations/invoice-urgent/submit",
        json={"answer": not is_phishing},
        headers=headers,
    )
    assert submit.status_code == 200
    assert submit.json()["correct"] is False
