"""Moodle integration stub.

When a real Moodle instance is available, sync_student() should call the
Moodle REST API (webservice/rest/server.php) using a MOODLE_BASE_URL and
MOODLE_TOKEN env var, e.g.:

    requests.get(f"{MOODLE_BASE_URL}/webservice/rest/server.php", params={
        "wstoken": MOODLE_TOKEN,
        "wsfunction": "core_user_get_users",
        "moodlewsrestformat": "json",
        "criteria[0][key]": "email",
        "criteria[0][value]": student_email,
    })

StudentProfile.moodle_user_id / moodle_course_id (models.py) are the fields
that would be populated from the response.
"""


def sync_student(student_id: int) -> dict:
    """Placeholder for pulling/pushing a student's Moodle user + course IDs."""
    print(f"[moodle stub] sync_student({student_id}) called — not yet implemented")
    return {"synced": False, "reason": "Moodle integration not configured"}
