import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/axios.js";
import Header from "../components/Header.jsx";
import ProgressBadge from "../components/ProgressBadge.jsx";
import { formatDate } from "../utils/dates.js";

const today = new Date().toISOString().slice(0, 10);

const EMPTY_INVITE = {
  full_name: "",
  program: "PhD",
  mode: "full_time",
  start_date: today,
  meeting_frequency_weeks: 2,
};

function lastMeetingDate(meetings) {
  const completed = meetings.filter((m) => m.status === "completed");
  if (!completed.length) return null;
  return completed.reduce((latest, m) => (m.scheduled_date > latest ? m.scheduled_date : latest), completed[0].scheduled_date);
}

export default function SupervisorDashboard() {
  const [students, setStudents] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showInvite, setShowInvite] = useState(false);
  const [invite, setInvite] = useState(EMPTY_INVITE);
  const [inviting, setInviting] = useState(false);
  const [inviteResult, setInviteResult] = useState(null);
  const [inviteError, setInviteError] = useState(null);

  const load = useCallback(async () => {
    const { data: list } = await api.get("/students/");
    const withLastMeeting = await Promise.all(
      list.map(async (s) => {
        const { data: full } = await api.get(`/students/${s.id}`);
        return { ...s, lastMeeting: lastMeetingDate(full.meetings) };
      }),
    );
    setStudents(withLastMeeting);
    setLoading(false);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function handleInvite(e) {
    e.preventDefault();
    if (!invite.full_name.trim()) return;
    setInviting(true);
    setInviteError(null);
    try {
      const { data } = await api.post("/students/invite", {
        ...invite,
        full_name: invite.full_name.trim(),
        meeting_frequency_weeks: Number(invite.meeting_frequency_weeks),
      });
      setInviteResult(data);
      setInvite(EMPTY_INVITE);
      setShowInvite(false);
      await load();
    } catch (err) {
      setInviteError(err.response?.data?.detail || "Couldn't add that student. Please try again.");
    } finally {
      setInviting(false);
    }
  }

  if (loading) return <div className="page-loading">Loading…</div>;

  return (
    <div className="page">
      <Header crumb="My Students" />
      <main className="page-content">
        <div className="page-heading">
          <div>
            <h1>My Students</h1>
            <p className="text-muted">{students.length} student{students.length === 1 ? "" : "s"} under supervision</p>
          </div>
          <button type="button" className="btn btn-primary" onClick={() => setShowInvite((v) => !v)}>
            + Add Student
          </button>
        </div>

        {showInvite && (
          <form className="invite-form" onSubmit={handleInvite}>
            <label className="field">
              <span>Student's full name</span>
              <input
                type="text"
                value={invite.full_name}
                onChange={(e) => setInvite((v) => ({ ...v, full_name: e.target.value }))}
                placeholder="e.g. Mereseini Naidu"
                required
                autoFocus
              />
            </label>

            <div className="invite-form-row">
              <label className="field">
                <span>Program</span>
                <select value={invite.program} onChange={(e) => setInvite((v) => ({ ...v, program: e.target.value }))}>
                  <option value="PhD">PhD</option>
                  <option value="Masters">Masters</option>
                </select>
              </label>

              <label className="field">
                <span>Mode</span>
                <select value={invite.mode} onChange={(e) => setInvite((v) => ({ ...v, mode: e.target.value }))}>
                  <option value="full_time">Full-time</option>
                  <option value="part_time">Part-time</option>
                </select>
              </label>
            </div>

            <div className="invite-form-row">
              <label className="field">
                <span>Start date</span>
                <input
                  type="date"
                  value={invite.start_date}
                  onChange={(e) => setInvite((v) => ({ ...v, start_date: e.target.value }))}
                  required
                />
              </label>

              <label className="field">
                <span>Meeting frequency (weeks)</span>
                <input
                  type="number"
                  min="1"
                  max="12"
                  value={invite.meeting_frequency_weeks}
                  onChange={(e) => setInvite((v) => ({ ...v, meeting_frequency_weeks: e.target.value }))}
                  required
                />
              </label>
            </div>

            <p className="text-muted">We'll create their login with a default password for you to share.</p>
            {inviteError && <div className="auth-error">{inviteError}</div>}
            <div className="invite-form-actions">
              <button type="submit" className="btn btn-primary" disabled={inviting}>
                {inviting ? "Adding…" : "Add Student"}
              </button>
              <button type="button" className="btn btn-ghost" onClick={() => setShowInvite(false)}>
                Cancel
              </button>
            </div>
          </form>
        )}

        {inviteResult && (
          <div className="invite-result">
            <p>
              <strong>{inviteResult.full_name}</strong> was added. Share these login details with them:
            </p>
            <div className="invite-result-creds">
              <span>
                Email: <code>{inviteResult.email}</code>
              </span>
              <span>
                Password: <code>{inviteResult.temporary_password}</code>
              </span>
            </div>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setInviteResult(null)}>
              Dismiss
            </button>
          </div>
        )}

        <div className="student-card-grid">
          {students.map((student) => (
            <Link to={`/students/${student.id}`} key={student.id} className="student-card">
              {student.has_overdue && <span className="alert-badge">⚠ Overdue</span>}
              <h3>{student.full_name}</h3>
              <p className="text-muted">
                {student.program} · {student.mode === "full_time" ? "Full-time" : "Part-time"}
              </p>

              <div className="student-card-progress">
                <div className="progress-bar">
                  <div className="progress-bar-fill" style={{ width: `${student.completion_pct}%` }} />
                </div>
                <span>{student.completion_pct}%</span>
              </div>

              <dl className="student-card-meta">
                <div>
                  <dt>Next milestone</dt>
                  <dd>
                    {student.next_milestone
                      ? `${student.next_milestone.title} — ${formatDate(student.next_milestone.due_date)}`
                      : "None"}
                  </dd>
                </div>
                <div>
                  <dt>Last meeting</dt>
                  <dd>{student.lastMeeting ? formatDate(student.lastMeeting) : "None yet"}</dd>
                </div>
              </dl>

              <ProgressBadge status={student.status} />
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
