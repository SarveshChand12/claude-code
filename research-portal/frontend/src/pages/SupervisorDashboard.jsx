import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/axios.js";
import Header from "../components/Header.jsx";
import ProgressBadge from "../components/ProgressBadge.jsx";
import { formatDate } from "../utils/dates.js";

function lastMeetingDate(meetings) {
  const completed = meetings.filter((m) => m.status === "completed");
  if (!completed.length) return null;
  return completed.reduce((latest, m) => (m.scheduled_date > latest ? m.scheduled_date : latest), completed[0].scheduled_date);
}

export default function SupervisorDashboard() {
  const [students, setStudents] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const { data: list } = await api.get("/students/");
      const withLastMeeting = await Promise.all(
        list.map(async (s) => {
          const { data: full } = await api.get(`/students/${s.id}`);
          return { ...s, lastMeeting: lastMeetingDate(full.meetings) };
        }),
      );
      setStudents(withLastMeeting);
      setLoading(false);
    }
    load();
  }, []);

  if (loading) return <div className="page-loading">Loading…</div>;

  return (
    <div className="page">
      <Header crumb="My Students" />
      <main className="page-content">
        <div className="page-heading">
          <h1>My Students</h1>
          <p className="text-muted">{students.length} student{students.length === 1 ? "" : "s"} under supervision</p>
        </div>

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
