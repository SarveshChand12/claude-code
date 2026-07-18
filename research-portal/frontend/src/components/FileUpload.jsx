import { useRef, useState } from "react";

export default function FileUpload({ onUpload, uploading }) {
  const inputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);
  const [notes, setNotes] = useState("");

  function handleFiles(files) {
    if (!files || !files.length) return;
    onUpload(files[0], notes);
    setNotes("");
  }

  return (
    <div className="file-upload">
      <div
        className={`file-drop-zone ${dragOver ? "file-drop-zone-active" : ""}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
      >
        <input
          ref={inputRef}
          type="file"
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />
        <p>{uploading ? "Uploading…" : "Drag & drop a file here, or click to browse"}</p>
      </div>
      <label className="field">
        <span>Submission notes (optional)</span>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Anything the supervisor should know about this version…"
          rows={2}
        />
      </label>
    </div>
  );
}
