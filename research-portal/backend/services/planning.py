"""Milestone + meeting auto-generation.

Called once when a StudentProfile is created (start_date + program + mode
are all known at that point). Keeping this logic isolated makes it easy to
re-run or extend (e.g. regenerating milestones if a student switches mode).
"""

from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

from models import Milestone, MilestoneType, Meeting, MeetingStatus, Program, Mode

# (months_from_start, title, milestone_type) per program/mode combination.
MILESTONE_TEMPLATES = {
    (Program.PhD, Mode.full_time): [
        (3, "Research Proposal", MilestoneType.proposal),
        (12, "Confirmation of Candidature", MilestoneType.confirmation),
        (24, "Mid-Candidature Review", MilestoneType.progress_review),
        (36, "Final Thesis Submission", MilestoneType.final_submission),
    ],
    (Program.PhD, Mode.part_time): [
        (6, "Research Proposal", MilestoneType.proposal),
        (18, "Confirmation of Candidature", MilestoneType.confirmation),
        (36, "Mid-Candidature Review", MilestoneType.progress_review),
        (60, "Final Thesis Submission", MilestoneType.final_submission),
    ],
    (Program.Masters, Mode.full_time): [
        (2, "Research Proposal", MilestoneType.proposal),
        (6, "Literature Review Submission", MilestoneType.confirmation),
        (14, "Draft Thesis", MilestoneType.progress_review),
        (18, "Final Thesis Submission", MilestoneType.final_submission),
    ],
    (Program.Masters, Mode.part_time): [
        (3, "Research Proposal", MilestoneType.proposal),
        (10, "Literature Review Submission", MilestoneType.confirmation),
        (22, "Draft Thesis", MilestoneType.progress_review),
        (30, "Final Thesis Submission", MilestoneType.final_submission),
    ],
}

MILESTONE_DESCRIPTIONS = {
    MilestoneType.proposal: "Submit a formal research proposal outlining the project's aims, scope, and methodology for supervisory approval.",
    MilestoneType.confirmation: "Present progress to date and confirm the research direction before proceeding to full candidature.",
    MilestoneType.progress_review: "Mid-point review of research progress, findings so far, and remaining work plan.",
    MilestoneType.final_submission: "Submit the completed thesis for examination.",
}


def expected_end_date(start_date: date, program: Program, mode: Mode) -> date:
    template = MILESTONE_TEMPLATES[(program, mode)]
    max_months = template[-1][0]
    return start_date + relativedelta(months=max_months)


def generate_milestones(profile) -> list[Milestone]:
    template = MILESTONE_TEMPLATES[(profile.program, profile.mode)]
    milestones = []
    for index, (months, title, mtype) in enumerate(template):
        milestones.append(
            Milestone(
                student_profile_id=profile.id,
                title=title,
                description=MILESTONE_DESCRIPTIONS[mtype],
                milestone_type=mtype,
                due_date=profile.start_date + relativedelta(months=months),
                order_index=index,
                status="pending",
            )
        )
    return milestones


def generate_meetings(profile) -> list[Meeting]:
    """Create upcoming Meeting records every `meeting_frequency_weeks`,
    covering the student's entire program (start_date through
    expected_end_date). Frontend collapses meetings more than ~12 months
    from today into compact dots so this doesn't overwhelm the timeline."""
    meetings = []
    horizon = profile.expected_end_date
    current = profile.start_date + timedelta(weeks=profile.meeting_frequency_weeks)
    number = 1
    while current <= horizon:
        meetings.append(
            Meeting(
                student_profile_id=profile.id,
                scheduled_date=current,
                meeting_number=number,
                status=MeetingStatus.upcoming,
            )
        )
        current += timedelta(weeks=profile.meeting_frequency_weeks)
        number += 1
    return meetings
