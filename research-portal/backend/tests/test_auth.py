def test_login_success(client, supervisor):
    resp = client.post("/api/auth/login", json={"email": supervisor.email, "password": "supervisorpw"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "supervisor"
    assert data["user"]["email"] == supervisor.email
    assert data["access_token"]


def test_login_wrong_password(client, supervisor):
    resp = client.post("/api/auth/login", json={"email": supervisor.email, "password": "wrong"})
    assert resp.status_code == 401


def test_login_unknown_email(client):
    resp = client.post("/api/auth/login", json={"email": "nobody@uni.ac.fj", "password": "whatever"})
    assert resp.status_code == 401


def test_me_requires_a_token(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_me_returns_current_user(client, supervisor_headers):
    resp = client.get("/api/auth/me", headers=supervisor_headers)
    assert resp.status_code == 200
    assert resp.json()["role"] == "supervisor"


def test_demo_users_is_public_and_lists_everyone(client, student_headers, supervisor):
    # no auth header at all
    resp = client.get("/api/auth/demo-users")
    assert resp.status_code == 200
    emails = [u["email"] for u in resp.json()]
    assert supervisor.email in emails
    _, invite = student_headers
    assert invite["email"] in emails
