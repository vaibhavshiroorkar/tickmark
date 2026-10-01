import { useEffect, useState } from "react";
import { askQuestion, listDocuments, uploadDocument } from "./api.js";
import Sidebar from "./components/Sidebar.jsx";
import SourcePane from "./components/SourcePane.jsx";
import Thread from "./components/Thread.jsx";

let nextId = 1;

export default function App() {
  const [docs, setDocs] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [threads, setThreads] = useState({}); // doc_id -> messages, kept per report
  const [active, setActive] = useState(null); // { messageId, page } shown in the source pane
  const [uploading, setUploading] = useState(null); // filename while an upload runs
  const [error, setError] = useState(null);

  useEffect(() => {
    listDocuments()
      .then((list) => {
        setDocs(list);
        if (list.length) setActiveId(list[0].doc_id);
      })
      .catch((e) => setError(e.message));
  }, []);

  const messages = threads[activeId] ?? [];
  const doc = docs.find((d) => d.doc_id === activeId);
  const activeMsg = messages.find((m) => m.id === active?.messageId);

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

  function selectDoc(docId) {
    setActiveId(docId);
    setActive(null);
  }

  async function handleAsk(question) {
    const docId = activeId;
    const id = nextId++;
    setThreads((t) => ({ ...t, [docId]: [...(t[docId] ?? []), { id, question, status: "pending" }] }));
    try {
      const res = await askQuestion(docId, question);
      updateMessage(docId, id, { status: "done", ...res });
      // Open the first cited page so the evidence is visible straight away.
      if (!res.insufficient && res.citations.length) setActive({ messageId: id, page: res.citations[0] });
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
        onUpload={handleUpload}
        uploading={uploading}
      />
      <div className="workspace">
        {error && (
          <div className="banner" role="alert">
            <span>{error}</span>
            <button onClick={() => setError(null)} aria-label="Dismiss">Dismiss</button>
          </div>
        )}
        <div className="panes">
          <Thread
            doc={doc}
            messages={messages}
            active={active}
            onAsk={handleAsk}
            onCite={(messageId, page) => setActive({ messageId, page })}
          />
          <SourcePane docId={activeId} message={activeMsg} page={active?.page} />
        </div>
      </div>
    </div>
  );
}
