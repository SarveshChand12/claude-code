import { useEffect, useState } from "react";
import api from "../api/axios.js";
import FileUpload from "../components/FileUpload.jsx";
import ProgressBadge from "../components/ProgressBadge.jsx";
import { formatDate } from "../utils/dates.js";

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function MilestoneDetail({ milestone, role, mode, onClose, onChanged }) {
  const [submissions, setSubmissions] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [loadingSubs, setLoadingSubs] = useState(true);
  const [earlySubmission, setEarlySubmission] = useState(milestone.submitted_early);

  useEffect(() => {
    let cancelled = false;
    setLoadingSubs(true);
    api.get(`/milestones/${milestone.id}/submissions`).then(({ data }) => {
      if (!cancelled) {
        setSubmissions(data);
        setLoadingSubs(false);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [milestone.id]);

  async function handleUpload(file, notes) {
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("notes", notes || "");
      const { data } = await api.post(`/milestones/${milestone.id}/submissions`, form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setSubmissions((prev) => [...prev, data]);
      onChanged();
    } finally {
      setUploading(false);
    }
  }

  async function updateStatus(status, extra = {}) {
    await api.patch(`/milestones/${milestone.id}`, { status, ...extra });
    onChanged();
  }

  async function download(submission) {
    const response = await api.get(`/submissions/${submission.id}/download`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement("a");
    link.href = url;
    link.download = submission.original_filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  }

  const canSubmit = role === "student" && milestone.status !== "approved";
  const canApprove = role === "supervisor" && milestone.status === "submitted";

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <div className="drawer" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h2>{milestone.title}</h2>
            <div className="drawer-header-badges">
              <ProgressBadge status={milestone.status} />
              {milestone.submitted_early && <span className="badge badge-early">Early</span>}
            </div>
          </div>
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            ✕
          </button>
        </div>

        <p className="text-muted">{milestone.description}</p>
        <p>
          <strong>Due:</strong> {formatDate(milestone.due_date)}
          {milestone.completed_date && (
            <>
              {" "}
              · <strong>Completed:</strong> {formatDate(milestone.completed_date)}
            </>
          )}
        </p>

        <div className="drawer-actions-group">
          {canSubmit && mode === "part_time" && (
            <label className="checkbox-field">
              <input
                type="checkbox"
                checked={earlySubmission}
                onChange={(e) => setEarlySubmission(e.target.checked)}
              />
              I'm submitting this ahead of my scheduled deadline
            </label>
          )}
          <div className="drawer-actions">
            {canSubmit && (
              <button
                className="btn btn-secondary"
                onClick={() => updateStatus("submitted", { submitted_early: earlySubmission })}
              >
                Mark as Submitted
              </button>
            )}
            {canApprove && (
              <button className="btn btn-primary" onClick={() => updateStatus("approved")}>
                Mark as Approved
              </button>
            )}
          </div>
        </div>

        <section>
          <h3>Submissions</h3>
          {loadingSubs && <p className="text-muted">Loading…</p>}
          {!loadingSubs && submissions.length === 0 && <p className="text-muted">No files submitted yet.</p>}
          <ul className="submission-list">
            {submissions
              .slice()
              .sort((a, b) => b.version - a.version)
              .map((s) => (
                <li key={s.id} className="submission-item">
                  <div>
                    <p className="submission-name">
                      v{s.version} — {s.original_filename}
                    </p>
                    <p className="text-muted">
                      {formatBytes(s.file_size)} · {formatDate(s.submitted_at?.slice(0, 10))}
                    </p>
                    {s.notes && <p className="submission-notes">{s.notes}</p>}
                  </div>
                  <button className="btn btn-secondary btn-sm" onClick={() => download(s)}>
                    Download
                  </button>
                </li>
              ))}
          </ul>
        </section>

        {role === "student" && (
          <section>
            <h3>Upload a new version</h3>
            <FileUpload onUpload={handleUpload} uploading={uploading} />
          </section>
        )}
      </div>
    </div>
  );
}
