import { useEffect, useState } from "react";
import { askQuestion, getHealth, listDocuments, uploadDocument } from "./api.js";
import Home from "./components/Home.jsx";
import Sidebar from "./components/Sidebar.jsx";
import SourcePane from "./components/SourcePane.jsx";
import Thread from "./components/Thread.jsx";

let nextId = 1;

export default function App() {
  const [docs, setDocs] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [threads, setThreads] = useState({}); // doc_id -> messages, kept per report
  // What the source pane shows: { page, passages, messageId? }
  const [active, setActive] = useState(null);
  const [uploading, setUploading] = useState(null); // filename while an upload runs
  const [error, setError] = useState(null);
  // The public demo turns uploads and re-extraction off; the server says so.
  const [demo, setDemo] = useState(false);

  useEffect(() => {
    // No report is opened on load: the home screen comes first.
    listDocuments()
      .then(setDocs)
      .catch((e) => setError(e.message));
    getHealth()
      .then((h) => setDemo(h.demo))
      .catch((e) => setError(e.message));
  }, []);

  const messages = threads[activeId] ?? [];
  const doc = docs.find((d) => d.doc_id === activeId);

  // Opens a page cited by an answer, with the passages the model saw from it.
  function citeFromAnswer(msg, page) {
    const passages = msg.sources.filter((s) => s.page === page).map((s) => s.text);
    setActive({ messageId: msg.id, page, passages });
  }

  const updateMessage = (docId, id, patch) =>
    setThreads((t) => ({
      ...t,
      [docId]: t[docId].map((m) => (m.id === id ? { ...m, ...patch } : m)),
    }));

  async function handleUpload(file) {
    setError(null);
    setUploading(file.name);
    try {
      const rec = await uploadDocument(file);
      setDocs((d) => [rec, ...d.filter((x) => x.doc_id !== rec.doc_id)]);
      selectDoc(rec.doc_id);
    } catch (e) {
      setError(`${file.name}: ${e.message}`);
    } finally {
      setUploading(null);
    }
  }

  // page opens that PDF page beside the report, as the home example's links do.
  function selectDoc(docId, page = null) {
    setActiveId(docId);
    setActive(page ? { page, passages: [] } : null);
  }

  async function handleAsk(question) {
    const docId = activeId;
    const id = nextId++;
    setThreads((t) => ({ ...t, [docId]: [...(t[docId] ?? []), { id, question, status: "pending" }] }));
    try {
      const res = await askQuestion(docId, question);
      updateMessage(docId, id, { status: "done", ...res });
      // Open the first cited page so the evidence is visible straight away.
      if (!res.insufficient && res.citations.length) {
        citeFromAnswer({ id, ...res }, res.citations[0]);
      }
    } catch (e) {
      updateMessage(docId, id, { status: "error", error: e.message });
    }
  }

  return (
    <div className="app">
      <Sidebar
        docs={docs}
        activeId={activeId}
        onSelect={selectDoc}
        onHome={() => selectDoc(null)}
        onUpload={demo ? null : handleUpload}
        uploading={uploading}
      />
      <div className="workspace">
        {error && (
          <div className="banner" role="alert">
            <span>{error}</span>
            <button onClick={() => setError(null)} aria-label="Dismiss">Dismiss</button>
          </div>
        )}
        {doc ? (
          <div className="panes">
            <Thread
              doc={doc}
              demo={demo}
              messages={messages}
              active={active}
              onAsk={handleAsk}
              onCite={(messageId, page) => citeFromAnswer(messages.find((m) => m.id === messageId), page)}
              onOpenPage={(page) => setActive({ page, passages: [] })}
            />
            <SourcePane docId={activeId} page={active?.page} passages={active?.passages} />
          </div>
        ) : (
          <Home docs={docs} onUpload={demo ? null : handleUpload} uploading={uploading} onOpenReport={selectDoc} />
        )}
      </div>
    </div>
  );
}
