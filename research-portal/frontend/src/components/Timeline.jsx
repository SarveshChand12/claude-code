import ProgressBadge from "./ProgressBadge.jsx";
import { formatDate } from "../utils/dates.js";

const TYPE_ICON = {
  proposal: "📝",
  confirmation: "✅",
  progress_review: "📊",
  final_submission: "🎓",
};

function segmentFillPercent(prevStatus) {
  return prevStatus === "approved" ? 100 : 0;
}

export default function Timeline({ milestones, onSelect, selectedId }) {
  const sorted = [...milestones].sort((a, b) => a.order_index - b.order_index);

  return (
    <div className="timeline">
      {sorted.map((milestone, index) => (
        <div className="timeline-node-wrap" key={milestone.id}>
          <button
            type="button"
            className={`timeline-node status-${milestone.status} ${
              selectedId === milestone.id ? "timeline-node-selected" : ""
            }`}
            onClick={() => onSelect(milestone)}
          >
            <span className="timeline-node-icon">{TYPE_ICON[milestone.milestone_type] || "•"}</span>
          </button>

          <div className="timeline-node-details">
            <p className="timeline-node-title">{milestone.title}</p>
            <p className="text-muted timeline-node-date">Due {formatDate(milestone.due_date)}</p>
            <ProgressBadge status={milestone.status} />
          </div>

          {index < sorted.length - 1 && (
            <div className="timeline-connector">
              <div
                className="timeline-connector-fill"
                style={{ width: `${segmentFillPercent(milestone.status)}%` }}
              />
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
