from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import get_current_user, require_supervisor
from database import get_db
from models import PerformanceNote, User, UserRole, NoteVisibility
from routers.common import get_profile_or_404
from schemas import PerformanceNoteCreate, PerformanceNoteOut, PerformanceNoteUpdate

router = APIRouter(tags=["notes"])


def _to_out(note: PerformanceNote) -> PerformanceNoteOut:
    return PerformanceNoteOut(
        id=note.id,
        student_profile_id=note.student_profile_id,
        written_by=note.written_by,
        author_name=note.author.full_name,
        category=note.category,
        content=note.content,
        visibility=note.visibility,
        created_at=note.created_at,
    )


@router.get("/api/students/{profile_id}/notes/", response_model=list[PerformanceNoteOut])
def list_notes(profile_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_profile_or_404(profile_id, db, current_user)
    notes = sorted(profile.notes, key=lambda n: n.created_at, reverse=True)

    if current_user.role == UserRole.student:
        notes = [n for n in notes if n.visibility == NoteVisibility.shared]

    return [_to_out(n) for n in notes]


@router.post("/api/students/{profile_id}/notes/", response_model=PerformanceNoteOut, status_code=status.HTTP_201_CREATED)
def create_note(
    profile_id: int,
    payload: PerformanceNoteCreate,
    current_user: User = Depends(require_supervisor),
    db: Session = Depends(get_db),
):
    profile = get_profile_or_404(profile_id, db, current_user)

    note = PerformanceNote(
        student_profile_id=profile.id,
        written_by=current_user.id,
        category=payload.category,
        content=payload.content,
        visibility=payload.visibility,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return _to_out(note)


def _get_note_or_404(note_id: int, db: Session, current_user: User) -> PerformanceNote:
    note = db.query(PerformanceNote).filter(PerformanceNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    if note.written_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the author can modify this note")
    return note


@router.patch("/api/notes/{note_id}", response_model=PerformanceNoteOut)
def update_note(note_id: int, payload: PerformanceNoteUpdate, current_user: User = Depends(require_supervisor), db: Session = Depends(get_db)):
    note = _get_note_or_404(note_id, db, current_user)

    if payload.category is not None:
        note.category = payload.category
    if payload.content is not None:
        note.content = payload.content
    if payload.visibility is not None:
        note.visibility = payload.visibility

    db.commit()
    db.refresh(note)
    return _to_out(note)


@router.delete("/api/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, current_user: User = Depends(require_supervisor), db: Session = Depends(get_db)):
    note = _get_note_or_404(note_id, db, current_user)
    db.delete(note)
    db.commit()
    return None
