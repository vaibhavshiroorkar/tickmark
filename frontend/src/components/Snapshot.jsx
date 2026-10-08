import { useEffect, useState } from "react";
import { getMetrics, metricsCsvUrl } from "../api.js";
import Figures from "./Figures.jsx";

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

  return (
    <section className="snapshot" aria-label="Company snapshot">
      <div className="snapshot-head">
        <h3>Company snapshot</h3>
        {state.status === "done" ? (
          <span className="snapshot-actions">
            <a href={metricsCsvUrl(docId)}>Download CSV</a>
            <button className="linkish" onClick={() => load(true)}>Extract again</button>
          </span>
        ) : (
          <button className="build" onClick={() => load()} disabled={state.status === "loading"}>
            {state.status === "loading" ? "Extracting metrics..." : "Build snapshot"}
          </button>
        )}
      </div>

      {state.status === "error" && <p className="answer error" role="alert">{state.error}</p>}

      {state.status === "done" && (
        <table>
          <thead>
            <tr><th>Metric</th><th>Value</th><th>Source</th></tr>
          </thead>
          <tbody>
            {state.rows.map((m) => (
              <tr key={m.name}>
                <th scope="row">
                  {m.name}
                  {m.label_in_report && m.label_in_report !== m.name && (
                    <span className="label-in-report">as "{m.label_in_report}"</span>
                  )}
                </th>
                {m.value ? (
                  <>
                    <td>
                      <span className="num"><Figures text={m.value} /></span>{" "}
                      <span className="unit">{m.unit}</span>
                      <span className="period">{m.period}{m.basis ? `, ${m.basis}` : ""}</span>
                    </td>
                    <td>
                      {m.page && (
                        <button
                          className={m.verified ? "cite" : "cite unchecked"}
                          onClick={() => onOpenPage(m.page)}
                          aria-label={`PDF page ${m.page}: value ${m.verified ? "found" : "not found"} on this page`}
                          title={m.verified ? "Value is printed on this page" : "Value was not found on this page"}
                        >
                          p. {m.page}{m.verified ? "" : " not found"}
                        </button>
                      )}
                    </td>
                  </>
                ) : (
                  <td colSpan={2} className="missing">{m.note || "Not found in this report."}</td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
