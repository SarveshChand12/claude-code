import { useState } from "react";
import ProgressBadge from "./ProgressBadge.jsx";
import NoteEditor from "./NoteEditor.jsx";
import { daysUntil, daysUntilLabel, formatDate } from "../utils/dates.js";

export default function MeetingCard({ meeting, role, onUpdate }) {
  const [expanded, setExpanded] = useState(false);
  const isUpcoming = meeting.status === "upcoming";
  const days = daysUntil(meeting.scheduled_date);

  async function saveField(field, value) {
    await onUpdate(meeting.id, { [field]: value });
  }

  return (
    <div className="meeting-card">
      <button type="button" className="meeting-card-header" onClick={() => setExpanded((v) => !v)}>
        <div>
          <p className="meeting-card-title">Meeting #{meeting.meeting_number}</p>
          <p className="text-muted">{formatDate(meeting.scheduled_date)}</p>
        </div>
        <div className="meeting-card-header-right">
          {isUpcoming && <span className="urgency-pill">{daysUntilLabel(days)}</span>}
          <ProgressBadge status={meeting.status} />
          <span className="chevron">{expanded ? "▲" : "▼"}</span>
        </div>
      </button>

      {expanded && (
        <div className="meeting-card-body">
          <NoteEditor
            label="Student notes"
            value={meeting.student_notes}
            readOnly={role !== "student"}
            onSave={(val) => saveField("student_notes", val)}
            placeholder="What did the student bring to this meeting?"
            lastEdited={meeting.student_notes ? formatDate(meeting.updated_at?.slice(0, 10)) : null}
          />
          <NoteEditor
            label="Supervisor notes"
            value={meeting.supervisor_notes}
            readOnly={role !== "supervisor"}
            onSave={(val) => saveField("supervisor_notes", val)}
            placeholder="Supervisor observations and feedback…"
            lastEdited={meeting.supervisor_notes ? formatDate(meeting.updated_at?.slice(0, 10)) : null}
          />
          <label className="field">
            <span>Action items</span>
            <textarea
              defaultValue={meeting.action_items || ""}
              rows={3}
              onBlur={(e) => saveField("action_items", e.target.value)}
              placeholder="- Follow-up task 1&#10;- Follow-up task 2"
            />
          </label>

          {isUpcoming && role === "supervisor" && (
            <div className="meeting-card-actions">
              <button className="btn btn-secondary" onClick={() => onUpdate(meeting.id, { status: "completed" })}>
                Mark completed
              </button>
              <button className="btn btn-ghost" onClick={() => onUpdate(meeting.id, { status: "cancelled" })}>
                Cancel meeting
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
