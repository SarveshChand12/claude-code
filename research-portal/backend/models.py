import enum
from datetime import datetime, date

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Date,
    DateTime,
    Boolean,
    ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from database import Base


class UserRole(str, enum.Enum):
    student = "student"
    supervisor = "supervisor"


class Program(str, enum.Enum):
    PhD = "PhD"
    Masters = "Masters"


class Mode(str, enum.Enum):
    full_time = "full_time"
    part_time = "part_time"


class ProfileStatus(str, enum.Enum):
    active = "active"
    submitted = "submitted"
    completed = "completed"
    suspended = "suspended"


class MilestoneType(str, enum.Enum):
    proposal = "proposal"
    confirmation = "confirmation"
    progress_review = "progress_review"
    final_submission = "final_submission"


class MilestoneStatus(str, enum.Enum):
    pending = "pending"
    in_progress = "in_progress"
    submitted = "submitted"
    approved = "approved"
    overdue = "overdue"


class MeetingStatus(str, enum.Enum):
    upcoming = "upcoming"
    completed = "completed"
    cancelled = "cancelled"


class NoteCategory(str, enum.Enum):
    progress = "progress"
    concern = "concern"
    commendation = "commendation"
    general = "general"


class NoteVisibility(str, enum.Enum):
    supervisor_only = "supervisor_only"
    shared = "shared"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(SAEnum(UserRole), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    student_profile = relationship(
        "StudentProfile",
        back_populates="user",
        foreign_keys="StudentProfile.user_id",
        uselist=False,
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    supervisor_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    program = Column(SAEnum(Program), nullable=False)
    mode = Column(SAEnum(Mode), nullable=False)
    start_date = Column(Date, nullable=False)
    expected_end_date = Column(Date, nullable=False)
    meeting_frequency_weeks = Column(Integer, default=2, nullable=False)
    status = Column(SAEnum(ProfileStatus), default=ProfileStatus.active, nullable=False)

    # Moodle integration hooks (see backend/services/moodle.py). Populated once
    # sync_student() is wired up to a real Moodle instance; nullable until then.
    moodle_user_id = Column(String, nullable=True)
    moodle_course_id = Column(String, nullable=True)

    user = relationship("User", back_populates="student_profile", foreign_keys=[user_id])
    supervisor = relationship("User", foreign_keys=[supervisor_id])

    milestones = relationship(
        "Milestone", back_populates="student_profile", cascade="all, delete-orphan",
        order_by="Milestone.order_index",
    )
    meetings = relationship(
        "Meeting", back_populates="student_profile", cascade="all, delete-orphan",
        order_by="Meeting.scheduled_date",
    )
    notes = relationship(
        "PerformanceNote", back_populates="student_profile", cascade="all, delete-orphan",
        order_by="PerformanceNote.created_at.desc()",
    )


class Milestone(Base):
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, index=True)
    student_profile_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)

    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    milestone_type = Column(SAEnum(MilestoneType), nullable=False)
    due_date = Column(Date, nullable=False)
    completed_date = Column(Date, nullable=True)
    order_index = Column(Integer, nullable=False)
    status = Column(SAEnum(MilestoneStatus), default=MilestoneStatus.pending, nullable=False)
    # Self-reported by part-time students when marking a milestone submitted,
    # ahead of its due_date. Informational only -- doesn't change the schedule.
    submitted_early = Column(Boolean, default=False, nullable=False)

    student_profile = relationship("StudentProfile", back_populates="milestones")
    submissions = relationship(
        "MilestoneSubmission", back_populates="milestone", cascade="all, delete-orphan",
        order_by="MilestoneSubmission.version",
    )


class MilestoneSubmission(Base):
    __tablename__ = "milestone_submissions"

    id = Column(Integer, primary_key=True, index=True)
    milestone_id = Column(Integer, ForeignKey("milestones.id"), nullable=False)
    submitted_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String, nullable=True)

    submitted_at = Column(DateTime, default=datetime.utcnow)
    version = Column(Integer, nullable=False)
    notes = Column(Text, nullable=True)

    milestone = relationship("Milestone", back_populates="submissions")
    submitter = relationship("User")


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True)
    student_profile_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)

    scheduled_date = Column(Date, nullable=False)
    meeting_number = Column(Integer, nullable=False)
    status = Column(SAEnum(MeetingStatus), default=MeetingStatus.upcoming, nullable=False)

    student_notes = Column(Text, nullable=True)
    supervisor_notes = Column(Text, nullable=True)
    action_items = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    student_profile = relationship("StudentProfile", back_populates="meetings")


class PerformanceNote(Base):
    __tablename__ = "performance_notes"

    id = Column(Integer, primary_key=True, index=True)
    student_profile_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)
    written_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    category = Column(SAEnum(NoteCategory), default=NoteCategory.general, nullable=False)
    content = Column(Text, nullable=False)
    visibility = Column(SAEnum(NoteVisibility), default=NoteVisibility.supervisor_only, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    student_profile = relationship("StudentProfile", back_populates="notes")
    author = relationship("User")


class Notification(Base):
    """Stub table for future email reminders (see services/email.py + tasks.py)."""

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)

    user = relationship("User")
