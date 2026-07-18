from datetime import date

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import StudentProfile, User, UserRole


def get_profile_or_404(profile_id: int, db: Session, current_user: User) -> StudentProfile:
    profile = db.query(StudentProfile).filter(StudentProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found")

    if current_user.role == UserRole.student and profile.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your profile")
    if current_user.role == UserRole.supervisor and profile.supervisor_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not one of your students")

    return profile


def refresh_overdue_milestones(profile: StudentProfile, db: Session) -> None:
    today = date.today()
    changed = False
    for m in profile.milestones:
        if m.due_date < today and m.status in ("pending", "in_progress"):
            m.status = "overdue"
            changed = True
    if changed:
        db.commit()
