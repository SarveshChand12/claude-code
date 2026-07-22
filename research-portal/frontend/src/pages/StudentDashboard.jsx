import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/axios.js";
import Header from "../components/Header.jsx";
import MilestoneCard from "../components/MilestoneCard.jsx";
import { ProgressRing } from "../components/ProgressBadge.jsx";
import { daysUntil, daysUntilLabel, formatDate } from "../utils/dates.js";

export default function StudentDashboard() {
  const [summary, setSummary] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data: list } = await api.get("/students/");
      const mine = list[0];
      setSummary(mine || null);
      if (mine) {
        const { data: full } = await api.get(`/students/${mine.id}`);
        setProfile(full);
      }
    } catch (err) {
      setError("Could not load your profile.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <div className="page-loading">Loading…</div>;
  if (error) return <div className="page-loading">{error}</div>;
  if (!summary) return <div className="page-loading">No profile found yet — ask your supervisor to set one up.</div>;

  const completedMilestones = profile.milestones.filter((m) => m.status === "approved").length;
  const totalMilestones = profile.milestones.length;
  const heldMeetings = profile.meetings.filter((m) => m.status === "completed").length;
  const totalMeetings = profile.meetings.length;

  return (
    <div className="page">
      <Header crumb="Dashboard" />
      <main className="page-content">
        <section className="welcome-banner">
          <div>
            <h1>Welcome back, {summary.full_name.split(" ")[0]}</h1>
            <p className="text-muted">
              {summary.program} · {summary.mode === "full_time" ? "Full-time" : "Part-time"} · Started{" "}
              {formatDate(summary.start_date)}
            </p>
          </div>
          <Link to={`/students/${summary.id}`} className="btn btn-primary">
            View my timeline
          </Link>
        </section>

        <section className="dashboard-grid">
          <div className="stat-card stat-card-ring">
            <ProgressRing percent={summary.completion_pct} label="Overall progress" />
          </div>

          <MilestoneCard milestone={summary.next_milestone} title="Next Milestone" />

          <div className="stat-card">
            <h3>Next Meeting</h3>
            {summary.next_meeting ? (
              <>
                <p className="stat-card-title">Meeting #{summary.next_meeting.meeting_number}</p>
                <p className="text-muted">{formatDate(summary.next_meeting.scheduled_date)}</p>
                <div className="stat-card-footer">
                  <span className="urgency-pill">
                    {daysUntilLabel(daysUntil(summary.next_meeting.scheduled_date))}
                  </span>
                  <Link to={`/students/${summary.id}/meetings`} className="btn btn-secondary btn-sm">
                    View notes
                  </Link>
                </div>
              </>
            ) : (
              <p className="text-muted">No meetings scheduled.</p>
            )}
          </div>
        </section>

        <section className="quick-stats">
          <div className="quick-stat">
            <span className="quick-stat-value">
              {completedMilestones}/{totalMilestones}
            </span>
            <span className="text-muted">Milestones completed</span>
          </div>
          <div className="quick-stat">
            <span className="quick-stat-value">
              {heldMeetings}/{totalMeetings}
            </span>
            <span className="text-muted">Meetings held</span>
          </div>
        </section>
      </main>
    </div>
  );
}
