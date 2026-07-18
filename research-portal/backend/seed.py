"""Populate the database with a demo supervisor + two demo students.

Run after `alembic upgrade head`:

    python seed.py

Creates:
  - supervisor@uni.ac.fj / password123        (supervisor)
  - student1@uni.ac.fj   / password123        (PhD, full-time)
  - student2@uni.ac.fj   / password123        (Masters, part-time)

Each student gets an auto-generated milestone timeline, a year of
meetings, and the first 3 meetings pre-filled with sample notes so the
timeline and meeting log have something to show immediately.
"""

from datetime import date, timedelta

from auth import hash_password
from database import SessionLocal
from models import (
    Meeting,
    MeetingStatus,
    Milestone,
    MilestoneStatus,
    Mode,
    PerformanceNote,
    NoteCategory,
    NoteVisibility,
    Program,
    StudentProfile,
    User,
    UserRole,
)
from services.planning import expected_end_date, generate_meetings, generate_milestones

SAMPLE_MEETING_NOTES = [
    {
        "student_notes": "Discussed initial reading list and narrowed down the research question. Feeling good about the direction.",
        "supervisor_notes": "Good first meeting. Student has a clear sense of the gap in the literature. Suggested two additional papers.",
        "action_items": "- Read suggested papers\n- Draft one-page problem statement\n- Set up reference manager",
    },
    {
        "student_notes": "Finished the problem statement draft. Still working through methodology options.",
        "supervisor_notes": "Problem statement is solid. Pushed back on scope — needs to be narrower for the timeline available.",
        "action_items": "- Narrow scope to a single case study\n- Outline methodology chapter\n- Share draft before next meeting",
    },
    {
        "student_notes": "Methodology outline shared in advance. Ready to start proposal writing.",
        "supervisor_notes": "Methodology is appropriate. Green light to begin full proposal draft.",
        "action_items": "- Begin proposal draft\n- Book ethics review slot\n- Confirm supervisory panel availability",
    },
]


def seed():
    db = SessionLocal()
    try:
        supervisor = db.query(User).filter(User.email == "supervisor@uni.ac.fj").first()
        if not supervisor:
            supervisor = User(
                email="supervisor@uni.ac.fj",
                full_name="Dr. Litia Waqa",
                hashed_password=hash_password("password123"),
                role=UserRole.supervisor,
            )
            db.add(supervisor)
            db.flush()
            print(f"Created supervisor: {supervisor.email}")
        else:
            print(f"Supervisor already exists: {supervisor.email}")

        students_to_create = [
            {
                "email": "student1@uni.ac.fj",
                "full_name": "Anish Prasad",
                "program": Program.PhD,
                "mode": Mode.full_time,
                # start_date is picked so exactly 3 meetings fall before
                # today (3 * frequency) and the 4th is still upcoming.
                "weeks_ago": 7,
                "meeting_frequency_weeks": 2,
            },
            {
                "email": "student2@uni.ac.fj",
                "full_name": "Losana Tuilagi",
                "program": Program.Masters,
                "mode": Mode.part_time,
                "weeks_ago": 10,
                "meeting_frequency_weeks": 3,
            },
        ]

        for spec in students_to_create:
            existing_user = db.query(User).filter(User.email == spec["email"]).first()
            if existing_user:
                print(f"Student already exists: {spec['email']}")
                continue

            student_user = User(
                email=spec["email"],
                full_name=spec["full_name"],
                hashed_password=hash_password("password123"),
                role=UserRole.student,
            )
            db.add(student_user)
            db.flush()

            start_date = date.today() - timedelta(weeks=spec["weeks_ago"])

            profile = StudentProfile(
                user_id=student_user.id,
                supervisor_id=supervisor.id,
                program=spec["program"],
                mode=spec["mode"],
                start_date=start_date,
                expected_end_date=expected_end_date(start_date, spec["program"], spec["mode"]),
                meeting_frequency_weeks=spec["meeting_frequency_weeks"],
            )
            db.add(profile)
            db.flush()

            milestones = generate_milestones(profile)
            for m in milestones:
                db.add(m)
            db.flush()

            # Mark the first milestone (Research Proposal) as approved to show
            # some completed progress in the demo, backdated shortly after start.
            first_milestone = sorted(milestones, key=lambda m: m.order_index)[0]
            first_milestone.status = MilestoneStatus.approved
            first_milestone.completed_date = start_date + timedelta(weeks=3)

            meetings = generate_meetings(profile)
            for meeting in meetings:
                db.add(meeting)
            db.flush()

            past_meetings = sorted(meetings, key=lambda m: m.scheduled_date)[:3]
            for meeting, sample in zip(past_meetings, SAMPLE_MEETING_NOTES):
                meeting.status = MeetingStatus.completed
                meeting.student_notes = sample["student_notes"]
                meeting.supervisor_notes = sample["supervisor_notes"]
                meeting.action_items = sample["action_items"]

            db.add(
                PerformanceNote(
                    student_profile_id=profile.id,
                    written_by=supervisor.id,
                    category=NoteCategory.progress,
                    content=f"{spec['full_name']} is off to a strong start — engaged in meetings and responsive to feedback.",
                    visibility=NoteVisibility.shared,
                )
            )
            db.add(
                PerformanceNote(
                    student_profile_id=profile.id,
                    written_by=supervisor.id,
                    category=NoteCategory.general,
                    content="Internal reminder: check in on ethics approval status before the confirmation milestone.",
                    visibility=NoteVisibility.supervisor_only,
                )
            )

            db.commit()
            print(f"Created student: {spec['email']} ({spec['program'].value}, {spec['mode'].value})")

        print("\nSeed complete. Demo logins (password: password123):")
        print("  supervisor@uni.ac.fj")
        print("  student1@uni.ac.fj")
        print("  student2@uni.ac.fj")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
