import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api/axios.js";
import Header from "../components/Header.jsx";
import Timeline from "../components/Timeline.jsx";
import MeetingCard from "../components/MeetingCard.jsx";
import ProgressBadge from "../components/ProgressBadge.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import MilestoneDetail from "./MilestoneDetail.jsx";
import { formatDate } from "../utils/dates.js";

const NOTE_CATEGORIES = ["progress", "concern", "commendation", "general"];

export default function TimelinePage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [selectedMilestone, setSelectedMilestone] = useState(null);
  const [notes, setNotes] = useState([]);
  const [notesOpen, setNotesOpen] = useState(false);
  const [newNote, setNewNote] = useState({ category: "general", content: "", visibility: "supervisor_only" });

  async function loadProfile() {
    const { data } = await api.get(`/students/${id}`);
    setProfile(data);
    if (selectedMilestone) {
      const updated = data.milestones.find((m) => m.id === selectedMilestone.id);
      setSelectedMilestone(updated || null);
    }
  }

  async function loadNotes() {
    const { data } = await api.get(`/students/${id}/notes/`);
    setNotes(data);
  }

  useEffect(() => {
    loadProfile();
    loadNotes();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function updateMeeting(meetingId, payload) {
    await api.patch(`/meetings/${meetingId}`, payload);
    await loadProfile();
  }

  async function submitNote(e) {
    e.preventDefault();
    if (!newNote.content.trim()) return;
    await api.post(`/students/${id}/notes/`, newNote);
    setNewNote({ category: "general", content: "", visibility: "supervisor_only" });
    await loadNotes();
  }

  async function deleteNote(noteId) {
    await api.delete(`/notes/${noteId}`);
    await loadNotes();
  }

  if (!profile) return <div className="page-loading">Loading…</div>;

  const upcomingMeetings = profile.meetings
    .filter((m) => m.status === "upcoming")
    .sort((a, b) => a.scheduled_date.localeCompare(b.scheduled_date))
    .slice(0, 3);

  return (
    <div className="page">
      <Header crumb={profile.full_name} />
      <main className="page-content">
        <div className="page-heading">
          <div>
            <h1>{profile.full_name}</h1>
            <p className="text-muted">
              {profile.program} · {profile.mode === "full_time" ? "Full-time" : "Part-time"} · Started{" "}
              {formatDate(profile.start_date)} · Expected completion {formatDate(profile.expected_end_date)}
            </p>
          </div>
          <ProgressBadge status={profile.status} />
        </div>

        <section className="timeline-section">
          <h2>Research Journey</h2>
          <Timeline
            milestones={profile.milestones}
            meetings={profile.meetings}
            profileId={id}
            onSelectMilestone={setSelectedMilestone}
            selectedId={selectedMilestone?.id}
          />
        </section>

        <section className="meetings-preview">
          <div className="section-heading-row">
            <h2>Upcoming Meetings</h2>
            <Link to={`/students/${id}/meetings`} className="btn btn-secondary btn-sm">
              View full meeting log
            </Link>
          </div>
          {upcomingMeetings.length === 0 && <p className="text-muted">No upcoming meetings scheduled.</p>}
          {upcomingMeetings.map((meeting) => (
            <MeetingCard key={meeting.id} meeting={meeting} role={user.role} onUpdate={updateMeeting} />
          ))}
        </section>

        <section className="notes-panel">
          <button type="button" className="section-heading-row notes-toggle" onClick={() => setNotesOpen((v) => !v)}>
            <h2>Performance Notes</h2>
            <span className="chevron">{notesOpen ? "▲" : "▼"}</span>
          </button>

          {notesOpen && (
            <div>
              {user.role === "supervisor" && (
                <form className="note-form" onSubmit={submitNote}>
                  <div className="note-form-row">
                    <select
                      value={newNote.category}
                      onChange={(e) => setNewNote((n) => ({ ...n, category: e.target.value }))}
                    >
                      {NOTE_CATEGORIES.map((c) => (
                        <option key={c} value={c}>
                          {c[0].toUpperCase() + c.slice(1)}
                        </option>
                      ))}
                    </select>
                    <label className="visibility-toggle">
                      <input
                        type="checkbox"
                        checked={newNote.visibility === "shared"}
                        onChange={(e) =>
                          setNewNote((n) => ({ ...n, visibility: e.target.checked ? "shared" : "supervisor_only" }))
                        }
                      />
                      Share with student
                    </label>
                  </div>
                  <textarea
                    value={newNote.content}
                    onChange={(e) => setNewNote((n) => ({ ...n, content: e.target.value }))}
                    placeholder="Add a note about this student's progress…"
                    rows={3}
                    required
                  />
                  <button type="submit" className="btn btn-primary btn-sm">
                    Add Note
                  </button>
                </form>
              )}

              <ul className="note-list">
                {notes.map((note) => (
                  <li key={note.id} className="note-item">
                    <div className="note-item-header">
                      <span className={`badge badge-note-${note.category}`}>{note.category}</span>
                      <span className="text-muted">{formatDate(note.created_at?.slice(0, 10))}</span>
                      {note.visibility === "shared" && <span className="badge badge-shared">Shared</span>}
                      {user.role === "supervisor" && (
                        <button className="btn btn-ghost btn-sm" onClick={() => deleteNote(note.id)}>
                          Delete
                        </button>
                      )}
                    </div>
                    <p>{note.content}</p>
                  </li>
                ))}
                {notes.length === 0 && <p className="text-muted">No notes yet.</p>}
              </ul>
            </div>
          )}
        </section>
      </main>

      {selectedMilestone && (
        <MilestoneDetail
          milestone={selectedMilestone}
          role={user.role}
          mode={profile.mode}
          onClose={() => setSelectedMilestone(null)}
          onChanged={loadProfile}
        />
      )}
    </div>
  );
}
