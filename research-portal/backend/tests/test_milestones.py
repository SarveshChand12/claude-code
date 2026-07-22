from datetime import date, timedelta

from tests.conftest import invite_student


def _first_milestone_id(client, headers, profile_id):
    milestones = client.get(f"/api/students/{profile_id}/milestones/", headers=headers).json()
    return milestones[0]["id"]


def test_submitted_early_rejected_for_full_time_student(client, supervisor_headers):
    invite = invite_student(client, supervisor_headers, full_name="Full Timer", mode="full_time")
    login = client.post(
        "/api/auth/login", json={"email": invite["email"], "password": invite["temporary_password"]}
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    profile_id = client.get("/api/students/", headers=headers).json()[0]["id"]
    milestone_id = _first_milestone_id(client, headers, profile_id)

    resp = client.patch(
        f"/api/milestones/{milestone_id}", json={"submitted_early": True}, headers=headers
    )
    assert resp.status_code == 400


def test_submitted_early_accepted_for_part_time_student(client, supervisor_headers):
    invite = invite_student(client, supervisor_headers, full_name="Part Timer", mode="part_time")
    login = client.post(
        "/api/auth/login", json={"email": invite["email"], "password": invite["temporary_password"]}
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    profile_id = client.get("/api/students/", headers=headers).json()[0]["id"]
    milestone_id = _first_milestone_id(client, headers, profile_id)

    resp = client.patch(
        f"/api/milestones/{milestone_id}",
        json={"status": "submitted", "submitted_early": True},
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["submitted_early"] is True
    assert body["status"] == "submitted"


def test_overdue_status_is_computed_not_written_to_db(client, supervisor_headers, db_session):
    invite = invite_student(client, supervisor_headers, full_name="Overdue Case")
    profile_id = client.get("/api/students/", headers=supervisor_headers).json()[0]["id"]
    milestone_id = _first_milestone_id(client, supervisor_headers, profile_id)

    # Backdate the milestone's due_date directly, bypassing the API.
    from models import Milestone

    milestone = db_session.query(Milestone).filter(Milestone.id == milestone_id).first()
    milestone.due_date = date.today() - timedelta(days=5)
    db_session.commit()
    assert milestone.status == "pending"  # sanity check before the API call

    resp = client.get(f"/api/milestones/{milestone_id}", headers=supervisor_headers)
    assert resp.json()["status"] == "overdue"

    # Reading it should not have written "overdue" back to the row.
    db_session.expire_all()
    reloaded = db_session.query(Milestone).filter(Milestone.id == milestone_id).first()
    assert reloaded.status == "pending"

    # Hitting it again gives the same (recomputed) answer -- idempotent.
    resp2 = client.get(f"/api/milestones/{milestone_id}", headers=supervisor_headers)
    assert resp2.json()["status"] == "overdue"


def test_has_overdue_flag_reflects_computed_status(client, supervisor_headers, db_session):
    invite_student(client, supervisor_headers, full_name="Flag Case")
    profile_id = client.get("/api/students/", headers=supervisor_headers).json()[0]["id"]
    milestone_id = _first_milestone_id(client, supervisor_headers, profile_id)

    from models import Milestone

    milestone = db_session.query(Milestone).filter(Milestone.id == milestone_id).first()
    milestone.due_date = date.today() - timedelta(days=1)
    db_session.commit()

    listing = client.get("/api/students/", headers=supervisor_headers).json()
    student = next(s for s in listing if s["id"] == profile_id)
    assert student["has_overdue"] is True


def test_approving_a_milestone_sets_completed_date(client, supervisor_headers):
    invite_student(client, supervisor_headers, full_name="Approve Case")
    profile_id = client.get("/api/students/", headers=supervisor_headers).json()[0]["id"]
    milestone_id = _first_milestone_id(client, supervisor_headers, profile_id)

    resp = client.patch(
        f"/api/milestones/{milestone_id}", json={"status": "approved"}, headers=supervisor_headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "approved"
    assert body["completed_date"] == date.today().isoformat()
