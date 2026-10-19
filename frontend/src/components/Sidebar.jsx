import { useEffect, useRef, useState } from "react";
import { reportName } from "../format.js";

function useElapsedSeconds(running) {
  const [secs, setSecs] = useState(0);
  useEffect(() => {
    if (!running) return undefined;
    setSecs(0);
    const t = setInterval(() => setSecs((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [running]);
  return secs;
}

export default function Sidebar({ docs, activeId, onSelect, onUpload, uploading }) {
  const input = useRef(null);
  const secs = useElapsedSeconds(Boolean(uploading));

  return (
    <aside className="sidebar">
      <h1 className="brand">FinDoc</h1>

      <input
        ref={input}
        type="file"
        accept="application/pdf,.pdf"
        hidden
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = ""; // lets the same file be chosen again after an error
          if (file) onUpload(file);
        }}
      />
      <h2 className="side-heading">Reports</h2>
      {docs.length === 0 ? (
        <p className="meta">No reports yet.</p>
      ) : (
        <ul className="doc-list">
          {docs.map((d) => (
            <li key={d.doc_id}>
              <button
                className={d.doc_id === activeId ? "doc active" : "doc"}
                aria-current={d.doc_id === activeId}
                onClick={() => onSelect(d.doc_id)}
              >
                <span className="doc-name">{reportName(d.filename)}</span>
                <span className="meta">{d.pages} pages</span>
              </button>
            </li>
          ))}
        </ul>
      )}

      <button className="upload" onClick={() => input.current.click()} disabled={Boolean(uploading)}>
        Upload PDF
      </button>

      {uploading && (
        <div className="upload-status" role="status">
          <strong>Reading {uploading}</strong>
          <span>
            {secs}s. A full annual report takes about a minute: every page is
            extracted, split and indexed.
          </span>
        </div>
      )}
    </aside>
  );
}
