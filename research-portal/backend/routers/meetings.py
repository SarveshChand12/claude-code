from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import Meeting, User
from routers.common import get_profile_or_404
from schemas import MeetingCreate, MeetingOut, MeetingUpdate

router = APIRouter(tags=["meetings"])


def _get_meeting_or_404(meeting_id: int, db: Session, current_user: User) -> Meeting:
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    get_profile_or_404(meeting.student_profile_id, db, current_user)
    return meeting


@router.get("/api/students/{profile_id}/meetings/", response_model=list[MeetingOut])
def list_meetings(profile_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_profile_or_404(profile_id, db, current_user)
    return sorted(profile.meetings, key=lambda m: m.scheduled_date)


@router.post("/api/students/{profile_id}/meetings/", response_model=MeetingOut, status_code=status.HTTP_201_CREATED)
def create_meeting(profile_id: int, payload: MeetingCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_profile_or_404(profile_id, db, current_user)
    next_number = (max([m.meeting_number for m in profile.meetings], default=0)) + 1

    meeting = Meeting(
        student_profile_id=profile.id,
        scheduled_date=payload.scheduled_date,
        meeting_number=next_number,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting


@router.get("/api/meetings/{meeting_id}", response_model=MeetingOut)
def get_meeting(meeting_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_meeting_or_404(meeting_id, db, current_user)


@router.patch("/api/meetings/{meeting_id}", response_model=MeetingOut)
def update_meeting(meeting_id: int, payload: MeetingUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meeting = _get_meeting_or_404(meeting_id, db, current_user)

    if payload.student_notes is not None:
        meeting.student_notes = payload.student_notes
    if payload.supervisor_notes is not None:
        meeting.supervisor_notes = payload.supervisor_notes
    if payload.action_items is not None:
        meeting.action_items = payload.action_items
    if payload.status is not None:
        meeting.status = payload.status
    if payload.scheduled_date is not None:
        meeting.scheduled_date = payload.scheduled_date

    db.commit()
    db.refresh(meeting)
    return meeting
