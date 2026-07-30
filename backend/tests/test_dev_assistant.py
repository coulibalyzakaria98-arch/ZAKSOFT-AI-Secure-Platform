def test_analyze_python_detects_eval_and_sql_injection(client):
    code = (
        "api_key = \"sk_live_abcdefgh12345678\"\n"
        "def run(user_id, user_input):\n"
        "    cursor.execute(f\"SELECT * FROM users WHERE id = {user_id}\")\n"
        "    eval(user_input)\n"
    )
    resp = client.post("/api/dev/analyze", json={"code": code, "language": "python"})
    assert resp.status_code == 200
    body = resp.json()
    titles = {f["title"] for f in body["findings"]}
    assert "Utilisation de eval()" in titles
    assert "Requête SQL construite par f-string" in titles
    assert "Secret potentiellement codé en dur" in titles
    assert body["score"] < 100
    assert "ai_review" in body


def test_analyze_javascript_detects_eval_and_innerhtml(client):
    code = "eval(userInput);\ndiv.innerHTML = userContent;\n"
    resp = client.post("/api/dev/analyze", json={"code": code, "language": "javascript"})
    assert resp.status_code == 200
    titles = {f["title"] for f in resp.json()["findings"]}
    assert "Utilisation de eval()" in titles
    assert "Affectation à innerHTML" in titles


def test_analyze_php_detects_get_usage(client):
    code = "$id = $_GET['id'];\n"
    resp = client.post("/api/dev/analyze", json={"code": code, "language": "php"})
    assert resp.status_code == 200
    titles = {f["title"] for f in resp.json()["findings"]}
    assert "Entrée utilisateur ($_GET/$_POST) utilisée" in titles


def test_analyze_clean_code_no_findings(client):
    resp = client.post("/api/dev/analyze", json={"code": "print('hello world')\n", "language": "python"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["findings"] == []
    assert body["score"] == 100


def test_analyze_empty_code_rejected(client):
    resp = client.post("/api/dev/analyze", json={"code": "   ", "language": "python"})
    assert resp.status_code == 400


def test_analyze_unsupported_language_rejected(client):
    resp = client.post("/api/dev/analyze", json={"code": "x = 1", "language": "cobol"})
    assert resp.status_code == 400


def test_analyze_too_long_code_rejected(client):
    resp = client.post("/api/dev/analyze", json={"code": "a" * 20_001, "language": "python"})
    assert resp.status_code == 400


def test_analyze_rate_limit_returns_429_after_quota(client):
    for _ in range(10):
        resp = client.post("/api/dev/analyze", json={"code": "print(1)", "language": "python"})
        assert resp.status_code == 200

    resp = client.post("/api/dev/analyze", json={"code": "print(1)", "language": "python"})
    assert resp.status_code == 429
