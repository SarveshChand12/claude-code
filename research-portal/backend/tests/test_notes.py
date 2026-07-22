from tests.conftest import invite_student


def _login(client, invite):
    resp = client.post(
        "/api/auth/login", json={"email": invite["email"], "password": invite["temporary_password"]}
    )
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_shared_note_visible_to_student_supervisor_only_note_is_not(client, supervisor_headers):
    invite = invite_student(client, supervisor_headers, full_name="Note Case")
    student_headers = _login(client, invite)
    profile_id = client.get("/api/students/", headers=student_headers).json()[0]["id"]

    client.post(
        f"/api/students/{profile_id}/notes/",
        json={"category": "commendation", "content": "Great progress", "visibility": "shared"},
        headers=supervisor_headers,
    )
    client.post(
        f"/api/students/{profile_id}/notes/",
        json={"category": "concern", "content": "Internal only", "visibility": "supervisor_only"},
        headers=supervisor_headers,
    )

    supervisor_view = client.get(f"/api/students/{profile_id}/notes/", headers=supervisor_headers).json()
    assert len(supervisor_view) == 2

    student_view = client.get(f"/api/students/{profile_id}/notes/", headers=student_headers).json()
    assert len(student_view) == 1
    assert student_view[0]["content"] == "Great progress"


def test_student_cannot_write_notes(client, supervisor_headers):
    invite = invite_student(client, supervisor_headers, full_name="No Write Case")
    student_headers = _login(client, invite)
    profile_id = client.get("/api/students/", headers=student_headers).json()[0]["id"]

    resp = client.post(
        f"/api/students/{profile_id}/notes/",
        json={"category": "general", "content": "nope", "visibility": "shared"},
        headers=student_headers,
    )
    assert resp.status_code == 403
