"""Scheduled background checks.

Wired but inert: the scheduler runs and the queries execute, but the actual
email dispatch is commented out until services/email.py is configured with
real SMTP credentials. Import and call start_scheduler() from main.py's
startup event to activate.
"""

from datetime import date, timedelta

from apscheduler.schedulers.background import BackgroundScheduler

from database import SessionLocal
from models import Milestone, MilestoneStatus, Meeting, MeetingStatus

# from services.email import send_email

scheduler = BackgroundScheduler()


def check_overdue_milestones():
    db = SessionLocal()
    try:
        today = date.today()
        overdue = (
            db.query(Milestone)
            .filter(
                Milestone.due_date < today,
                Milestone.status.in_([MilestoneStatus.pending, MilestoneStatus.in_progress]),
            )
            .all()
        )
        for milestone in overdue:
            milestone.status = MilestoneStatus.overdue
            # send_email(milestone.student_profile.user.email, "Milestone overdue", ...)
        db.commit()
    finally:
        db.close()


def check_upcoming_meetings():
    db = SessionLocal()
    try:
        target = date.today() + timedelta(hours=48 // 24)
        upcoming = (
            db.query(Meeting)
            .filter(Meeting.scheduled_date == target, Meeting.status == MeetingStatus.upcoming)
            .all()
        )
        for meeting in upcoming:
            pass
            # send_email(meeting.student_profile.user.email, "Upcoming meeting reminder", ...)
    finally:
        db.close()


def start_scheduler():
    scheduler.add_job(check_overdue_milestones, "cron", hour=1, minute=0, id="overdue_milestones")
    scheduler.add_job(check_upcoming_meetings, "cron", hour=1, minute=15, id="upcoming_meetings")
    scheduler.start()
