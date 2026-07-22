from datetime import date

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import Milestone, MilestoneStatus, StudentProfile, User, UserRole
from schemas import MilestoneOut


def get_profile_or_404(profile_id: int, db: Session, current_user: User) -> StudentProfile:
    profile = db.query(StudentProfile).filter(StudentProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found")

    if current_user.role == UserRole.student and profile.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your profile")
    if current_user.role == UserRole.supervisor and profile.supervisor_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not one of your students")

    return profile


def milestone_effective_status(milestone: Milestone) -> MilestoneStatus:
    """"Overdue" is a display-time overlay, not a stored state -- a milestone
    is overdue whenever its due_date has passed and no one has acted on it
    yet, computed fresh on every read instead of written back to the row.
    The daily scheduler (tasks.py) can still persist it for anything that
    queries the DB directly, but the API is correct with or without that
    scheduler running."""
    if milestone.status in (MilestoneStatus.pending, MilestoneStatus.in_progress) and milestone.due_date < date.today():
        return MilestoneStatus.overdue
    return milestone.status


def milestone_to_out(milestone: Milestone) -> MilestoneOut:
    return MilestoneOut(
        id=milestone.id,
        student_profile_id=milestone.student_profile_id,
        title=milestone.title,
        description=milestone.description,
        milestone_type=milestone.milestone_type,
        due_date=milestone.due_date,
        completed_date=milestone.completed_date,
        order_index=milestone.order_index,
        status=milestone_effective_status(milestone),
        submitted_early=milestone.submitted_early,
    )
