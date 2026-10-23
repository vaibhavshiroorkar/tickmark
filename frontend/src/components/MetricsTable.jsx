// The snapshot table, shared by a report's live snapshot and the example on
// the home screen.

// The most common value of a field, used to state the period, basis and unit
// once in the caption instead of on every row (as Screener does).
function mostCommon(values) {
  const counts = new Map();
  for (const v of values.filter(Boolean)) counts.set(v, (counts.get(v) ?? 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1])[0]?.[0] ?? "";
}

// "Consolidated, fiscal 2025. Figures in ₹ crore unless stated."
export function describeRows(rows) {
  const found = rows.filter((m) => m.value);
  const unit = mostCommon(found.map((m) => m.unit));
  const context = [mostCommon(found.map((m) => m.basis)), mostCommon(found.map((m) => m.period))]
    .filter(Boolean)
    .join(", ");
  const head = context.charAt(0).toUpperCase() + context.slice(1);
  const caption = [head, unit && `Figures in ${unit} unless stated.`].filter(Boolean).join(". ");
  return { unit, caption };
}

function Check() {
  return (
    <svg className="check" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
      <path d="M2 6.5 4.8 9 10 3" fill="none" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

// Without onOpenPage (the example, before its report is loaded) the source
// shows as plain text: there is no PDF to open.
function SourceLink({ m, onOpenPage }) {
  if (!m.page) return null;
  const mark = m.value && (m.verified ? <Check /> : <span className="flag">not found</span>);
  if (!onOpenPage) {
    return <span className="page-link static">p.{m.page}{mark}</span>;
  }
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
      {mark}
    </button>
  );
}

export default function MetricsTable({ rows, unit, onOpenPage }) {
  return (
    <table className="metrics">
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
  );
}
