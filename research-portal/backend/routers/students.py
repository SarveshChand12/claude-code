from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import get_current_user, hash_password, require_supervisor
from database import get_db
from models import (
    MeetingStatus,
    MilestoneStatus,
    Program,
    StudentProfile,
    User,
    UserRole,
)
from routers.common import get_profile_or_404, refresh_overdue_milestones
from schemas import (
    MeetingOut,
    MilestoneOut,
    PendingStudentOut,
    StudentInviteCreate,
    StudentInviteOut,
    StudentProfileCreate,
    StudentProfileOut,
    StudentProfileUpdate,
    StudentSetupCreate,
    StudentSummaryOut,
)
from services.planning import expected_end_date, generate_meetings, generate_milestones

router = APIRouter(prefix="/api/students", tags=["students"])

DEFAULT_STUDENT_PASSWORD = "password123"


def _next_milestone(profile: StudentProfile):
    for m in sorted(profile.milestones, key=lambda x: x.order_index):
        if m.status != MilestoneStatus.approved:
            return m
    return None


def _next_meeting(profile: StudentProfile):
    today = date.today()
    upcoming = [m for m in profile.meetings if m.status == MeetingStatus.upcoming]
    future = sorted([m for m in upcoming if m.scheduled_date >= today], key=lambda x: x.scheduled_date)
    if future:
        return future[0]
    past_upcoming = sorted(upcoming, key=lambda x: x.scheduled_date)
    return past_upcoming[0] if past_upcoming else None


def _has_overdue(profile: StudentProfile) -> bool:
    today = date.today()
    if any(m.status == MilestoneStatus.overdue for m in profile.milestones):
        return True
    if any(m.status == MeetingStatus.upcoming and m.scheduled_date < today for m in profile.meetings):
        return True
    return False


def to_summary(profile: StudentProfile) -> StudentSummaryOut:
    total = len(profile.milestones)
    approved = len([m for m in profile.milestones if m.status == MilestoneStatus.approved])
    pct = round((approved / total) * 100, 1) if total else 0.0

    nm = _next_milestone(profile)
    nmeet = _next_meeting(profile)

    return StudentSummaryOut(
        id=profile.id,
        user_id=profile.user_id,
        full_name=profile.user.full_name,
        email=profile.user.email,
        program=profile.program,
        mode=profile.mode,
        start_date=profile.start_date,
        expected_end_date=profile.expected_end_date,
        status=profile.status,
        completion_pct=pct,
        next_milestone=MilestoneOut.model_validate(nm) if nm else None,
        next_meeting=MeetingOut.model_validate(nmeet) if nmeet else None,
        has_overdue=_has_overdue(profile),
    )


def to_full(profile: StudentProfile) -> StudentProfileOut:
    return StudentProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        supervisor_id=profile.supervisor_id,
        full_name=profile.user.full_name,
        email=profile.user.email,
        program=profile.program,
        mode=profile.mode,
        start_date=profile.start_date,
        expected_end_date=profile.expected_end_date,
        meeting_frequency_weeks=profile.meeting_frequency_weeks,
        status=profile.status,
        milestones=[MilestoneOut.model_validate(m) for m in sorted(profile.milestones, key=lambda x: x.order_index)],
        meetings=[MeetingOut.model_validate(m) for m in sorted(profile.meetings, key=lambda x: x.scheduled_date)],
    )


def _build_profile_with_timeline(db: Session, user_id: int, supervisor_id: int, payload) -> StudentProfile:
    profile = StudentProfile(
        user_id=user_id,
        supervisor_id=supervisor_id,
        program=payload.program,
        mode=payload.mode,
        start_date=payload.start_date,
        expected_end_date=expected_end_date(payload.start_date, payload.program, payload.mode),
        meeting_frequency_weeks=payload.meeting_frequency_weeks,
    )
    db.add(profile)
    db.flush()

    for milestone in generate_milestones(profile):
        db.add(milestone)
    for meeting in generate_meetings(profile):
        db.add(meeting)

    return profile


def _next_student_email(db: Session) -> str:
    n = db.query(User).filter(User.role == UserRole.student).count() + 1
    while True:
        email = f"student{n}@uni.ac.fj"
        if not db.query(User).filter(User.email == email).first():
            return email
        n += 1


@router.get("/", response_model=list[StudentSummaryOut])
def list_students(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == UserRole.supervisor:
        profiles = db.query(StudentProfile).filter(StudentProfile.supervisor_id == current_user.id).all()
    else:
        profiles = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).all()

    for p in profiles:
        refresh_overdue_milestones(p, db)
    return [to_summary(p) for p in profiles]


@router.post("/", response_model=StudentProfileOut, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentProfileCreate,
    current_user: User = Depends(require_supervisor),
    db: Session = Depends(get_db),
):
    if payload.user_id:
        student_user = db.query(User).filter(User.id == payload.user_id, User.role == UserRole.student).first()
        if not student_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student user not found")
    else:
        if not (payload.email and payload.full_name and payload.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="email, full_name and password are required to create a new student login",
            )
        if db.query(User).filter(User.email == payload.email).first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
        student_user = User(
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
            role=UserRole.student,
        )
        db.add(student_user)
        db.flush()

    if db.query(StudentProfile).filter(StudentProfile.user_id == student_user.id).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This student already has a profile")

    profile = _build_profile_with_timeline(db, student_user.id, current_user.id, payload)
    db.commit()
    db.refresh(profile)
    return to_full(profile)


@router.post("/invite", response_model=StudentInviteOut, status_code=status.HTTP_201_CREATED)
def invite_student(
    payload: StudentInviteCreate,
    current_user: User = Depends(require_supervisor),
    db: Session = Depends(get_db),
):
    """Create a bare student login (name only). The student picks their own
    program/mode/start date the first time they log in -- see /me/setup."""
    email = _next_student_email(db)
    student_user = User(
        email=email,
        full_name=payload.full_name,
        hashed_password=hash_password(DEFAULT_STUDENT_PASSWORD),
        role=UserRole.student,
    )
    db.add(student_user)
    db.commit()
    db.refresh(student_user)
    return StudentInviteOut(
        id=student_user.id,
        email=student_user.email,
        full_name=student_user.full_name,
        temporary_password=DEFAULT_STUDENT_PASSWORD,
    )


@router.get("/pending", response_model=list[PendingStudentOut])
def list_pending_students(current_user: User = Depends(require_supervisor), db: Session = Depends(get_db)):
    """Student logins that exist but haven't completed their profile setup yet."""
    profiled_user_ids = {row[0] for row in db.query(StudentProfile.user_id).all()}
    students = db.query(User).filter(User.role == UserRole.student).all()
    return [
        PendingStudentOut(id=u.id, email=u.email, full_name=u.full_name)
        for u in students
        if u.id not in profiled_user_ids
    ]


@router.post("/me/setup", response_model=StudentProfileOut, status_code=status.HTTP_201_CREATED)
def setup_my_profile(
    payload: StudentSetupCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Self-service profile creation for a student on their first login."""
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only students can set up a student profile")

    if db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your profile is already set up")

    supervisor = db.query(User).filter(User.role == UserRole.supervisor).order_by(User.id).first()
    if not supervisor:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No supervisor account exists yet")

    profile = _build_profile_with_timeline(db, current_user.id, supervisor.id, payload)
    db.commit()
    db.refresh(profile)
    return to_full(profile)


@router.get("/{profile_id}", response_model=StudentProfileOut)
def get_student(profile_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_profile_or_404(profile_id, db, current_user)
    refresh_overdue_milestones(profile, db)
    return to_full(profile)


@router.patch("/{profile_id}", response_model=StudentProfileOut)
def update_student(
    profile_id: int,
    payload: StudentProfileUpdate,
    current_user: User = Depends(require_supervisor),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(profile_id, db, current_user)

    if payload.mode is not None:
        profile.mode = payload.mode
        profile.expected_end_date = expected_end_date(profile.start_date, profile.program, profile.mode)
    if payload.meeting_frequency_weeks is not None:
        profile.meeting_frequency_weeks = payload.meeting_frequency_weeks
    if payload.status is not None:
        profile.status = payload.status

    db.commit()
    db.refresh(profile)
    return to_full(profile)
