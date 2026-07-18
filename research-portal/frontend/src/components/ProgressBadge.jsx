const STATUS_LABELS = {
  pending: "Pending",
  in_progress: "In Progress",
  submitted: "Submitted",
  approved: "Approved",
  overdue: "Overdue",
  upcoming: "Upcoming",
  completed: "Completed",
  cancelled: "Cancelled",
  active: "Active",
  suspended: "Suspended",
};

export default function ProgressBadge({ status }) {
  const label = STATUS_LABELS[status] || status;
  return <span className={`badge badge-${status}`}>{label}</span>;
}

export function ProgressRing({ percent, size = 96, label }) {
  const clamped = Math.max(0, Math.min(100, percent));
  return (
    <div
      className="progress-ring"
      style={{
        width: size,
        height: size,
        background: `conic-gradient(var(--color-accent) ${clamped * 3.6}deg, var(--color-ring-track) 0deg)`,
      }}
    >
      <div className="progress-ring-inner">
        <span className="progress-ring-value">{clamped}%</span>
        {label && <span className="progress-ring-label">{label}</span>}
      </div>
    </div>
  );
}
