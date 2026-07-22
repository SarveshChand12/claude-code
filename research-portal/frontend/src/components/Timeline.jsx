import { Link } from "react-router-dom";
import ProgressBadge from "./ProgressBadge.jsx";
import { daysUntil, formatDate } from "../utils/dates.js";

const TYPE_ICON = {
  proposal: "📝",
  confirmation: "✅",
  progress_review: "📊",
  final_submission: "🎓",
};

// Meetings more than ~12 months from today (past or future) collapse to a
// plain dot instead of a full row -- otherwise a multi-year program's full
// meeting schedule buries the milestones in a wall of near-identical rows.
const NEAR_WINDOW_DAYS = 365;

function isComplete(event) {
  return event.type === "milestone" ? event.data.status === "approved" : event.data.status === "completed";
}

function isNearMeeting(meeting) {
  return Math.abs(daysUntil(meeting.scheduled_date)) <= NEAR_WINDOW_DAYS;
}

function buildEvents(milestones, meetings) {
  const events = [
    ...milestones.map((m) => ({ type: "milestone", date: m.due_date, data: m })),
    ...meetings.map((m) => ({ type: "meeting", date: m.scheduled_date, data: m })),
  ];
  // Milestones win ties on the same date so a due-on-meeting-day milestone still reads first.
  events.sort((a, b) => a.date.localeCompare(b.date) || (a.type === "milestone" ? -1 : 1));
  return events;
}

export default function Timeline({ milestones, meetings, profileId, onSelectMilestone, selectedId }) {
  const events = buildEvents(milestones, meetings);

  return (
    <div className="timeline">
      {events.map((event, index) => {
        const isLast = index === events.length - 1;
        const filled = !isLast && isComplete(event);

        if (event.type === "milestone") {
          const milestone = event.data;
          return (
            <div className="timeline-node-wrap" key={`milestone-${milestone.id}`}>
              <button
                type="button"
                className={`timeline-node status-${milestone.status} ${
                  selectedId === milestone.id ? "timeline-node-selected" : ""
                }`}
                onClick={() => onSelectMilestone(milestone)}
              >
                <span className="timeline-node-icon">{TYPE_ICON[milestone.milestone_type] || "•"}</span>
              </button>

              <div className="timeline-node-details">
                <p className="timeline-node-title">{milestone.title}</p>
                <p className="text-muted timeline-node-date">Due {formatDate(milestone.due_date)}</p>
                <div className="timeline-node-badges">
                  <ProgressBadge status={milestone.status} />
                  {milestone.submitted_early && <span className="badge badge-early">Early</span>}
                </div>
              </div>

              {!isLast && (
                <div className="timeline-connector">
                  <div className="timeline-connector-fill" style={{ height: filled ? "100%" : "0%" }} />
                </div>
              )}
            </div>
          );
        }

        const meeting = event.data;
        const near = isNearMeeting(meeting);
        const meetingTitle = `Meeting #${meeting.meeting_number} — ${formatDate(meeting.scheduled_date)}`;

        return (
          <div
            className={`timeline-node-wrap timeline-node-wrap-meeting ${near ? "" : "timeline-node-wrap-meeting-far"}`}
            key={`meeting-${meeting.id}`}
          >
            <Link
              to={`/students/${profileId}/meetings`}
              className={`timeline-meeting-dot status-${meeting.status} ${near ? "" : "timeline-meeting-dot-far"}`}
              title={meetingTitle}
              aria-label={meetingTitle}
            />

            {near && (
              <Link to={`/students/${profileId}/meetings`} className="timeline-meeting-details">
                <span className="timeline-meeting-label">Meeting #{meeting.meeting_number}</span>
                <span className="text-muted">{formatDate(meeting.scheduled_date)}</span>
                <ProgressBadge status={meeting.status} />
              </Link>
            )}

            {!isLast && (
              <div className={`timeline-connector timeline-connector-compact ${near ? "" : "timeline-connector-far"}`}>
                <div className="timeline-connector-fill" style={{ height: filled ? "100%" : "0%" }} />
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
