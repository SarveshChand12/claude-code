import ProgressBadge from "./ProgressBadge.jsx";
import { daysUntil, daysUntilLabel, formatDate, urgencyClass } from "../utils/dates.js";

export default function MilestoneCard({ milestone, title = "Next Milestone" }) {
  if (!milestone) {
    return (
      <div className="stat-card">
        <h3>{title}</h3>
        <p className="text-muted">No upcoming milestones — all done.</p>
      </div>
    );
  }

  const days = daysUntil(milestone.due_date);

  return (
    <div className="stat-card">
      <h3>{title}</h3>
      <p className="stat-card-title">{milestone.title}</p>
      <p className="text-muted">Due {formatDate(milestone.due_date)}</p>
      <div className="stat-card-footer">
        <span className={`urgency-pill ${urgencyClass(days)}`}>{daysUntilLabel(days)}</span>
        <ProgressBadge status={milestone.status} />
      </div>
    </div>
  );
}
