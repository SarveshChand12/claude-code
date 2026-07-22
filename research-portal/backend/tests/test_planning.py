"""Pure unit tests for services/planning.py -- no DB, no HTTP client. These
are the tests most worth having: get the date math wrong here and every
student's timeline is wrong."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from models import Mode, Program
from services.planning import expected_end_date, generate_meetings, generate_milestones


def fake_profile(start_date, program, mode, meeting_frequency_weeks=2, profile_id=1):
    return SimpleNamespace(
        id=profile_id,
        start_date=start_date,
        program=program,
        mode=mode,
        meeting_frequency_weeks=meeting_frequency_weeks,
        expected_end_date=expected_end_date(start_date, program, mode),
    )


@pytest.mark.parametrize(
    "program,mode,expected_months",
    [
        (Program.PhD, Mode.full_time, 36),
        (Program.PhD, Mode.part_time, 60),
        (Program.Masters, Mode.full_time, 18),
        (Program.Masters, Mode.part_time, 30),
    ],
)
def test_expected_end_date(program, mode, expected_months):
    from dateutil.relativedelta import relativedelta

    start = date(2026, 1, 1)
    end = expected_end_date(start, program, mode)
    assert end == start + relativedelta(months=expected_months)


def test_generate_milestones_phd_full_time_due_dates():
    start = date(2026, 1, 1)
    profile = fake_profile(start, Program.PhD, Mode.full_time)
    milestones = generate_milestones(profile)

    assert [m.due_date for m in milestones] == [
        date(2026, 4, 1),
        date(2027, 1, 1),
        date(2028, 1, 1),
        date(2029, 1, 1),
    ]
    assert [m.order_index for m in milestones] == [0, 1, 2, 3]
    assert milestones[-1].due_date == profile.expected_end_date
    assert all(m.status == "pending" for m in milestones)
    assert all(m.student_profile_id == profile.id for m in milestones)


@pytest.mark.parametrize("program,mode", [
    (Program.PhD, Mode.full_time),
    (Program.PhD, Mode.part_time),
    (Program.Masters, Mode.full_time),
    (Program.Masters, Mode.part_time),
])
def test_generate_milestones_always_four_in_order(program, mode):
    profile = fake_profile(date(2026, 1, 1), program, mode)
    milestones = generate_milestones(profile)
    assert len(milestones) == 4
    due_dates = [m.due_date for m in milestones]
    assert due_dates == sorted(due_dates)


def test_generate_meetings_spacing_and_horizon():
    start = date(2026, 1, 1)
    profile = fake_profile(start, Program.Masters, Mode.full_time, meeting_frequency_weeks=2)
    meetings = generate_meetings(profile)

    assert meetings[0].scheduled_date == start + timedelta(weeks=2)
    for earlier, later in zip(meetings, meetings[1:]):
        assert later.scheduled_date - earlier.scheduled_date == timedelta(weeks=2)
    assert meetings[-1].scheduled_date <= profile.expected_end_date
    assert (meetings[-1].scheduled_date + timedelta(weeks=2)) > profile.expected_end_date
    assert [m.meeting_number for m in meetings] == list(range(1, len(meetings) + 1))
    assert all(m.status == "upcoming" for m in meetings)


def test_generate_meetings_covers_full_multi_year_program():
    """Regression test: meetings used to stop 12 months after start_date
    regardless of program length. They should now run the full length."""
    start = date(2026, 1, 1)
    profile = fake_profile(start, Program.PhD, Mode.part_time, meeting_frequency_weeks=2)
    meetings = generate_meetings(profile)

    # 5-year part-time PhD, biweekly: roughly 60 months * ~2.17 meetings/month
    assert len(meetings) > 52  # more than a single year's worth
    assert meetings[-1].scheduled_date.year >= start.year + 4


def test_generate_meetings_respects_custom_frequency():
    start = date(2026, 1, 1)
    profile = fake_profile(start, Program.Masters, Mode.part_time, meeting_frequency_weeks=4)
    meetings = generate_meetings(profile)
    assert meetings[0].scheduled_date == start + timedelta(weeks=4)
    assert meetings[1].scheduled_date == start + timedelta(weeks=8)
