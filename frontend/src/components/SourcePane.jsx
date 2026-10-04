import { pdfUrl } from "../api.js";

// Shows a PDF page next to the answer or metric that cites it, plus the
// exact passages the model was given from that page, when there are any.
export default function SourcePane({ docId, page, passages = [] }) {
  if (!docId || !page) {
    return (
      <section className="source empty" aria-label="Source">
        <p>Click a page number under an answer, or in the snapshot, to open that page here.</p>
      </section>
    );
  }

  return (
    <section className="source" aria-label={`Source, PDF page ${page}`}>
      <header className="source-head">
        <h2>PDF page {page}</h2>
        <a href={pdfUrl(docId, page)} target="_blank" rel="noreferrer">Open in new tab</a>
      </header>
      {/* key forces a reload: browsers ignore a change to only the #page part */}
      <iframe key={`${docId}-${page}`} src={pdfUrl(docId, page)} title={`PDF page ${page}`} />
      {passages.length > 0 && (
        <details className="passages" open>
          <summary>Passages from this page the answer used ({passages.length})</summary>
          {passages.map((text, i) => <pre key={i}>{text}</pre>)}
        </details>
      )}
    </section>
  );
}
