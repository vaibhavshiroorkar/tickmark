import { EXAMPLE } from "../example.js";
import MetricsTable, { describeRows } from "./MetricsTable.jsx";
import { usePdfPicker } from "./PdfPicker.jsx";

// The opening screen. It shows a real result instead of describing one: the
// snapshot Tickmark made of the Infosys report.
export default function Home({ docs, onUpload, uploading, onOpenReport }) {
  const [picker, openPicker] = usePdfPicker(onUpload);
  const { unit, caption } = describeRows(EXAMPLE.rows);
  const example = docs.find((d) => d.filename === EXAMPLE.filename);

  return (
    <main className="home">
      <div className="home-inner">
        <h2 className="home-title">
          The key figures from an annual report, each linked to the page that prints it.
        </h2>
        <p className="home-lede">
          {onUpload ? "Upload a company's annual report as a PDF. " : ""}
          Tickmark pulls out revenue, profit, EPS and borrowings, checks every value against its
          page, and answers your questions with page references.
        </p>
        {!onUpload && (
          <p className="home-note">
            This public demo has the Infosys 2024-25 report loaded and uploads turned off. To try
            your own reports, run Tickmark on your machine from the{" "}
            <a href="https://github.com/vaibhavshiroorkar/Tickmark">GitHub repo</a>.
          </p>
        )}

        <div className="home-actions">
          {onUpload && (
            <>
              {picker}
              <button className="primary" onClick={openPicker} disabled={Boolean(uploading)}>
                {uploading ? `Reading ${uploading}...` : "Upload a PDF"}
              </button>
            </>
          )}
          {example && (
            <button
              className={onUpload ? "text-button" : "primary"}
              onClick={() => onOpenReport(example.doc_id)}
            >
              Open the Infosys report
            </button>
          )}
        </div>

        <section className="home-example" aria-labelledby="example-title">
          <h3 id="example-title">Example: {EXAMPLE.title}</h3>
          <p className="caption">{caption}</p>
          <MetricsTable
            rows={EXAMPLE.rows}
            unit={unit}
            onOpenPage={example ? (page) => onOpenReport(example.doc_id, page) : null}
          />
          <p className="home-note">
            A tick means code found the value printed on that page; the model's word is not
            enough. When a report does not state a figure, Tickmark says so instead of estimating
            one: Infosys counts only lease liabilities as debt.
          </p>
        </section>

        <p className="home-note">
          Works on PDFs with a text layer. Scanned reports are not supported yet.
        </p>
      </div>
    </main>
  );
}
