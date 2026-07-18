import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../api/axios.js";
import Header from "../components/Header.jsx";
import MeetingCard from "../components/MeetingCard.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function MeetingLog() {
  const { id } = useParams();
  const { user } = useAuth();
  const [meetings, setMeetings] = useState(null);
  const [studentName, setStudentName] = useState("");
  const [newDate, setNewDate] = useState("");

  async function load() {
    const [{ data: meetingsData }, { data: profile }] = await Promise.all([
      api.get(`/students/${id}/meetings/`),
      api.get(`/students/${id}`),
    ]);
    setMeetings(meetingsData.slice().sort((a, b) => b.scheduled_date.localeCompare(a.scheduled_date)));
    setStudentName(profile.full_name);
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function updateMeeting(meetingId, payload) {
    await api.patch(`/meetings/${meetingId}`, payload);
    await load();
  }

  async function addMeeting(e) {
    e.preventDefault();
    if (!newDate) return;
    await api.post(`/students/${id}/meetings/`, { scheduled_date: newDate });
    setNewDate("");
    await load();
  }

  if (!meetings) return <div className="page-loading">Loading…</div>;

  return (
    <div className="page">
      <Header crumb={`${studentName} · Meeting Log`} />
      <main className="page-content">
        <div className="page-heading">
          <h1>Meeting Log</h1>
          <p className="text-muted">{studentName}</p>
        </div>

        {user.role === "supervisor" && (
          <form className="add-meeting-form" onSubmit={addMeeting}>
            <input type="date" value={newDate} onChange={(e) => setNewDate(e.target.value)} required />
            <button type="submit" className="btn btn-secondary btn-sm">
              Add meeting
            </button>
          </form>
        )}

        <div className="meeting-log-list">
          {meetings.map((meeting) => (
            <MeetingCard key={meeting.id} meeting={meeting} role={user.role} onUpdate={updateMeeting} />
          ))}
        </div>
      </main>
    </div>
  );
}
