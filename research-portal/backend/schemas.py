from datetime import date, datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, ConfigDict

from models import (
    UserRole,
    Program,
    Mode,
    ProfileStatus,
    MilestoneType,
    MilestoneStatus,
    MeetingStatus,
    NoteCategory,
    NoteVisibility,
)


# ---------- Auth ----------

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    role: UserRole


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: UserRole
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    user: UserOut


class DemoUserOut(BaseModel):
    email: str
    full_name: str
    role: UserRole
    blurb: str


# ---------- Student Profile ----------

class StudentProfileCreate(BaseModel):
    user_id: Optional[int] = None
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    program: Program
    mode: Mode
    start_date: date
    meeting_frequency_weeks: int = 2


class StudentProfileUpdate(BaseModel):
    mode: Optional[Mode] = None
    meeting_frequency_weeks: Optional[int] = None
    status: Optional[ProfileStatus] = None


class StudentInviteCreate(BaseModel):
    full_name: str


class StudentInviteOut(BaseModel):
    id: int
    email: str
    full_name: str
    temporary_password: str


class PendingStudentOut(BaseModel):
    id: int
    email: str
    full_name: str


class StudentSetupCreate(BaseModel):
    program: Program
    mode: Mode
    start_date: date
    meeting_frequency_weeks: int = 2


class MilestoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_profile_id: int
    title: str
    description: Optional[str]
    milestone_type: MilestoneType
    due_date: date
    completed_date: Optional[date]
    order_index: int
    status: MilestoneStatus
    submitted_early: bool


class MeetingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_profile_id: int
    scheduled_date: date
    meeting_number: int
    status: MeetingStatus
    student_notes: Optional[str]
    supervisor_notes: Optional[str]
    action_items: Optional[str]
    created_at: datetime
    updated_at: datetime


class StudentSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    full_name: str
    email: str
    program: Program
    mode: Mode
    start_date: date
    expected_end_date: date
    status: ProfileStatus
    completion_pct: float
    next_milestone: Optional[MilestoneOut] = None
    next_meeting: Optional[MeetingOut] = None
    has_overdue: bool


class StudentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    supervisor_id: int
    full_name: str
    email: str
    program: Program
    mode: Mode
    start_date: date
    expected_end_date: date
    meeting_frequency_weeks: int
    status: ProfileStatus
    milestones: List[MilestoneOut] = []
    meetings: List[MeetingOut] = []


# ---------- Milestones ----------

class MilestoneUpdate(BaseModel):
    status: Optional[MilestoneStatus] = None
    completed_date: Optional[date] = None
    description: Optional[str] = None
    submitted_early: Optional[bool] = None


class MilestoneSubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    milestone_id: int
    submitted_by: int
    original_filename: str
    file_size: int
    mime_type: Optional[str]
    submitted_at: datetime
    version: int
    notes: Optional[str]


# ---------- Meetings ----------

class MeetingCreate(BaseModel):
    scheduled_date: date


class MeetingUpdate(BaseModel):
    student_notes: Optional[str] = None
    supervisor_notes: Optional[str] = None
    action_items: Optional[str] = None
    status: Optional[MeetingStatus] = None
    scheduled_date: Optional[date] = None


# ---------- Performance Notes ----------

class PerformanceNoteCreate(BaseModel):
    category: NoteCategory = NoteCategory.general
    content: str
    visibility: NoteVisibility = NoteVisibility.supervisor_only


class PerformanceNoteUpdate(BaseModel):
    category: Optional[NoteCategory] = None
    content: Optional[str] = None
    visibility: Optional[NoteVisibility] = None


class PerformanceNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_profile_id: int
    written_by: int
    author_name: str
    category: NoteCategory
    content: str
    visibility: NoteVisibility
    created_at: datetime
