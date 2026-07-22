from tests.conftest import invite_student


def test_invite_creates_full_profile_immediately(client, supervisor_headers):
    resp = client.post(
        "/api/students/invite",
        json={
            "full_name": "Vika Rasu",
            "program": "Masters",
            "mode": "part_time",
            "start_date": "2026-01-15",
            "meeting_frequency_weeks": 3,
        },
        headers=supervisor_headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"].startswith("student")
    assert body["temporary_password"]

    listing = client.get("/api/students/", headers=supervisor_headers).json()
    student = next(s for s in listing if s["full_name"] == "Vika Rasu")
    assert student["program"] == "Masters"
    assert student["mode"] == "part_time"
    assert student["completion_pct"] == 0.0
    assert student["last_meeting_date"] is None


def test_invited_student_can_log_in_and_see_own_profile(client, supervisor_headers):
    invite = invite_student(client, supervisor_headers, full_name="Log In Test")
    login = client.post(
        "/api/auth/login", json={"email": invite["email"], "password": invite["temporary_password"]}
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    own = client.get("/api/students/", headers=headers).json()
    assert len(own) == 1
    assert own[0]["full_name"] == "Log In Test"


def test_student_cannot_see_another_students_profile(client, supervisor_headers, student_headers):
    headers_a, _ = student_headers
    invite_b = invite_student(client, supervisor_headers, full_name="Student B")
    login_b = client.post(
        "/api/auth/login", json={"email": invite_b["email"], "password": invite_b["temporary_password"]}
    )
    token_b = login_b.json()["access_token"]

    # student A's own profile id
    profile_a_id = client.get("/api/students/", headers=headers_a).json()[0]["id"]

    resp = client.get(f"/api/students/{profile_a_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.status_code == 403


def test_student_cannot_invite_students(client, student_headers):
    headers, _ = student_headers
    resp = client.post(
        "/api/students/invite",
        json={
            "full_name": "Nope",
            "program": "PhD",
            "mode": "full_time",
            "start_date": "2026-01-01",
            "meeting_frequency_weeks": 2,
        },
        headers=headers,
    )
    assert resp.status_code == 403


def test_supervisor_only_sees_their_own_students(client, supervisor_headers, db_session):
    from auth import hash_password
    from models import User, UserRole

    other_supervisor = User(
        email="other-sup@uni.ac.fj",
        full_name="Other Supervisor",
        hashed_password=hash_password("pw"),
        role=UserRole.supervisor,
    )
    db_session.add(other_supervisor)
    db_session.commit()
    other_login = client.post("/api/auth/login", json={"email": other_supervisor.email, "password": "pw"})
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}

    invite_student(client, supervisor_headers, full_name="Belongs To First Supervisor")
    invite_student(client, other_headers, full_name="Belongs To Second Supervisor")

    first_list = [s["full_name"] for s in client.get("/api/students/", headers=supervisor_headers).json()]
    second_list = [s["full_name"] for s in client.get("/api/students/", headers=other_headers).json()]

    assert "Belongs To First Supervisor" in first_list
    assert "Belongs To Second Supervisor" not in first_list
    assert "Belongs To Second Supervisor" in second_list
    assert "Belongs To First Supervisor" not in second_list
