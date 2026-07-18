import { useEffect, useRef, useState } from "react";

const AUTOSAVE_DELAY_MS = 1200;

export default function NoteEditor({ label, value, onSave, readOnly = false, lastEdited, placeholder }) {
  const [text, setText] = useState(value || "");
  const [status, setStatus] = useState("idle"); // idle | saving | saved
  const timerRef = useRef(null);

  useEffect(() => {
    setText(value || "");
  }, [value]);

  function handleChange(e) {
    const next = e.target.value;
    setText(next);
    setStatus("idle");

    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(async () => {
      setStatus("saving");
      try {
        await onSave(next);
        setStatus("saved");
      } catch {
        setStatus("idle");
      }
    }, AUTOSAVE_DELAY_MS);
  }

  useEffect(() => () => timerRef.current && clearTimeout(timerRef.current), []);

  return (
    <div className="note-editor">
      <div className="note-editor-header">
        <span className="note-editor-label">{label}</span>
        <span className="note-editor-status">
          {status === "saving" && "Saving…"}
          {status === "saved" && "Saved"}
          {status === "idle" && lastEdited && `Last edited ${lastEdited}`}
        </span>
      </div>
      <textarea
        value={text}
        onChange={handleChange}
        readOnly={readOnly}
        placeholder={placeholder}
        rows={5}
      />
      <div className="note-editor-footer">
        <span className="text-muted">{text.length} characters</span>
      </div>
    </div>
  );
}
