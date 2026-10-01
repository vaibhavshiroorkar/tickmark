// Marks money amounts, decimals and percentages in an answer, the way an
// analyst highlights figures on a printed report. Years like 2025 are left
// alone: they have no grouping comma, decimal point or percent sign.
const FIGURE =
  /(?:₹\s?)?\(?-?\d{1,3}(?:,\d{2,3})+(?:\.\d+)?\)?(?:\s?(?:crore|lakh|million|billion))?%?|(?:₹\s?)?\d+\.\d+%?|\d+(?:\.\d+)?%/g;

export default function Figures({ text }) {
  const parts = [];
  let last = 0;
  for (const m of text.matchAll(FIGURE)) {
    if (m.index > last) parts.push(text.slice(last, m.index));
    parts.push(<mark key={m.index} className="figure">{m[0]}</mark>);
    last = m.index + m[0].length;
  }
  parts.push(text.slice(last));
  return <>{parts}</>;
}
