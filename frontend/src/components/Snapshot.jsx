import { useEffect, useState } from "react";
import { getMetrics, metricsCsvUrl } from "../api.js";

// The most common value of a field, used to state the period, basis and unit
// once in the caption instead of on every row (as Screener does).
function mostCommon(values) {
  const counts = new Map();
  for (const v of values.filter(Boolean)) counts.set(v, (counts.get(v) ?? 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1])[0]?.[0] ?? "";
}

function Check() {
  return (
    <svg className="check" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
      <path d="M2 6.5 4.8 9 10 3" fill="none" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

function SourceLink({ m, onOpenPage }) {
  if (!m.page) return null;
  return (
    <button
      className="page-link"
      onClick={() => onOpenPage(m.page)}
      aria-label={m.value
        ? `Open PDF page ${m.page}. Value ${m.verified ? "found" : "not found"} on that page.`
        : `Open PDF page ${m.page}`}
      title={m.value ? (m.verified ? "Value is printed on this page" : "Value was not found on this page") : undefined}
    >
      p.{m.page}
      {/* No value means nothing to check: the page is where the note came from. */}
      {m.value && (m.verified ? <Check /> : <span className="flag">not found</span>)}
    </button>
  );
}

// Five headline metrics for the report. Each value links to its page and
// says whether code found it printed there.
export default function Snapshot({ docId, onOpenPage }) {
  const [state, setState] = useState({ status: "idle" });

  useEffect(() => setState({ status: "idle" }), [docId]);

  async function load(refresh = false) {
    setState({ status: "loading" });
    try {
      setState({ status: "done", rows: await getMetrics(docId, refresh) });
    } catch (e) {
      setState({ status: "error", error: e.message });
    }
  }

  const rows = state.rows ?? [];
  const found = rows.filter((m) => m.value);
  const unit = mostCommon(found.map((m) => m.unit));
  const context = [mostCommon(found.map((m) => m.basis)), mostCommon(found.map((m) => m.period))]
    .filter(Boolean)
    .join(", ");
  const caption = context.charAt(0).toUpperCase() + context.slice(1);

  return (
    <section className="snapshot" aria-labelledby="snapshot-title">
      <header className="snapshot-head">
        <div>
          <h3 id="snapshot-title">Snapshot</h3>
          {state.status === "done" && (
            <p className="caption">
              {caption}{caption && unit ? ". " : ""}{unit && `Figures in ${unit} unless stated.`}
            </p>
          )}
        </div>
        {state.status === "done" && (
          <span className="snapshot-actions">
            <a href={metricsCsvUrl(docId)}>Download CSV</a>
            <button className="text-button" onClick={() => load(true)}>Extract again</button>
          </span>
        )}
      </header>

      {(state.status === "idle" || state.status === "loading") && (
        <div className="snapshot-empty">
          <p>
            Revenue, operating profit, net profit, EPS and borrowings, each checked against the
            page it comes from.
          </p>
          <button className="primary" onClick={() => load()} disabled={state.status === "loading"}>
            {state.status === "loading" ? "Reading the statements..." : "Build snapshot"}
          </button>
        </div>
      )}

      {state.status === "error" && (
        <div className="snapshot-empty">
          <p className="error" role="alert">{state.error}</p>
          <button className="primary" onClick={() => load()}>Try again</button>
        </div>
      )}

      {state.status === "done" && (
        <table>
          <thead>
            <tr>
              <th scope="col">Metric</th>
              <th scope="col" className="num">Value</th>
              <th scope="col" className="src">Source</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((m) => (
              <tr key={m.name}>
                <th scope="row">
                  {m.name}
                  {m.value && m.unit && m.unit !== unit && <span className="row-unit"> ({m.unit})</span>}
                  {m.label_in_report && m.label_in_report !== m.name && (
                    <span className="sub">Reported as "{m.label_in_report}"</span>
                  )}
                  {!m.value && m.note && <span className="sub">{m.note}</span>}
                </th>
                <td className="num">{m.value || <span className="none">Not reported</span>}</td>
                <td className="src"><SourceLink m={m} onOpenPage={onOpenPage} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
