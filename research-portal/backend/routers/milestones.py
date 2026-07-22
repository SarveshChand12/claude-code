import os
import shutil
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import Milestone, MilestoneSubmission, MilestoneStatus, Mode, User, UserRole
from routers.common import get_profile_or_404, refresh_overdue_milestones
from schemas import MilestoneOut, MilestoneSubmissionOut, MilestoneUpdate

router = APIRouter(tags=["milestones"])

UPLOAD_DIR = os.getenv("UPLOAD_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads"))


def _get_milestone_or_404(milestone_id: int, db: Session, current_user: User) -> Milestone:
    milestone = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not milestone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    get_profile_or_404(milestone.student_profile_id, db, current_user)
    return milestone


@router.get("/api/students/{profile_id}/milestones/", response_model=list[MilestoneOut])
def list_milestones(profile_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_profile_or_404(profile_id, db, current_user)
    refresh_overdue_milestones(profile, db)
    return [MilestoneOut.model_validate(m) for m in sorted(profile.milestones, key=lambda x: x.order_index)]


@router.get("/api/milestones/{milestone_id}", response_model=MilestoneOut)
def get_milestone(milestone_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_milestone_or_404(milestone_id, db, current_user)


@router.patch("/api/milestones/{milestone_id}", response_model=MilestoneOut)
def update_milestone(
    milestone_id: int,
    payload: MilestoneUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    milestone = _get_milestone_or_404(milestone_id, db, current_user)

    if payload.status is not None:
        milestone.status = payload.status
        if payload.status == MilestoneStatus.approved and not milestone.completed_date:
            milestone.completed_date = date.today()
    if payload.completed_date is not None:
        milestone.completed_date = payload.completed_date
    if payload.description is not None:
        milestone.description = payload.description
    if payload.submitted_early is not None:
        if milestone.student_profile.mode != Mode.part_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Early-submission flag only applies to part-time students",
            )
        milestone.submitted_early = payload.submitted_early

    db.commit()
    db.refresh(milestone)
    return milestone


@router.post("/api/milestones/{milestone_id}/submissions", response_model=MilestoneSubmissionOut, status_code=status.HTTP_201_CREATED)
async def upload_submission(
    milestone_id: int,
    file: UploadFile = File(...),
    notes: str = Form(""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    milestone = _get_milestone_or_404(milestone_id, db, current_user)

    milestone_dir = os.path.join(UPLOAD_DIR, str(milestone.student_profile_id), str(milestone.id))
    os.makedirs(milestone_dir, exist_ok=True)

    existing_count = db.query(MilestoneSubmission).filter(MilestoneSubmission.milestone_id == milestone.id).count()
    version = existing_count + 1

    ext = os.path.splitext(file.filename or "")[1]
    stored_filename = f"v{version}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(milestone_dir, stored_filename)

    with open(dest_path, "wb") as out_file:
        shutil.copyfileobj(file.file, out_file)

    file_size = os.path.getsize(dest_path)

    submission = MilestoneSubmission(
        milestone_id=milestone.id,
        submitted_by=current_user.id,
        filename=stored_filename,
        original_filename=file.filename or stored_filename,
        file_path=dest_path,
        file_size=file_size,
        mime_type=file.content_type,
        version=version,
        notes=notes,
    )
    db.add(submission)

    if milestone.status in (MilestoneStatus.pending, MilestoneStatus.in_progress, MilestoneStatus.overdue):
        milestone.status = MilestoneStatus.submitted

    db.commit()
    db.refresh(submission)
    return submission


@router.get("/api/milestones/{milestone_id}/submissions", response_model=list[MilestoneSubmissionOut])
def list_submissions(milestone_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    milestone = _get_milestone_or_404(milestone_id, db, current_user)
    return sorted(milestone.submissions, key=lambda s: s.version)


@router.get("/api/submissions/{submission_id}/download")
def download_submission(submission_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    submission = db.query(MilestoneSubmission).filter(MilestoneSubmission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    milestone = submission.milestone
    get_profile_or_404(milestone.student_profile_id, db, current_user)

    if not os.path.exists(submission.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File missing on disk")

    return FileResponse(
        submission.file_path,
        filename=submission.original_filename,
        media_type=submission.mime_type or "application/octet-stream",
    )
