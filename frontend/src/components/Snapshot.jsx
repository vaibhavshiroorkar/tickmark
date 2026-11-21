import { useEffect, useState } from "react";
import { getMetrics, metricsCsvUrl } from "../api.js";
import MetricsTable, { describeRows } from "./MetricsTable.jsx";

// Five headline metrics for the report. Each value links to its page and
// says whether code found it printed there.
export default function Snapshot({ docId, canRefresh, onOpenPage }) {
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
  const { unit, caption } = describeRows(rows);

  return (
    <section className="snapshot" aria-labelledby="snapshot-title">
      <header className="snapshot-head">
        <div>
          <h3 id="snapshot-title">Snapshot</h3>
          {state.status === "done" && (
            <p className="caption">{caption}</p>
          )}
        </div>
        {state.status === "done" && (
          <span className="snapshot-actions">
            <a href={metricsCsvUrl(docId)}>Download CSV</a>
            {canRefresh && (
              <button className="text-button" onClick={() => load(true)}>Extract again</button>
            )}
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

      {state.status === "done" && <MetricsTable rows={rows} unit={unit} onOpenPage={onOpenPage} />}
    </section>
  );
}
