// Marks the figures in an answer that the number check could not find on any
// cited page. Every other figure stays plain: a mark only means something if
// most numbers do not carry one.
const FIGURE =
  /(?:₹\s?)?\(?-?\d{1,3}(?:,\d{2,3})+(?:\.\d+)?\)?(?:\s?(?:crore|lakh|million|billion))?%?|(?:₹\s?)?\d+\.\d+%?|\d+(?:\.\d+)?%/g;

// "1,62,990 crore" and "162,990" both reduce to "162990".
const digits = (s) => s.replace(/[^\d.]/g, "").replace(/\.0+$/, "");

export default function Figures({ text, unverified = [] }) {
  if (!unverified.length) return text;
  const flagged = new Set(unverified.map(digits));
  const parts = [];
  let last = 0;
  for (const m of text.matchAll(FIGURE)) {
    if (!flagged.has(digits(m[0]))) continue;
    if (m.index > last) parts.push(text.slice(last, m.index));
    parts.push(
      <mark key={m.index} className="unverified" title="Not printed on the cited pages">
        {m[0]}
      </mark>,
    );
    last = m.index + m[0].length;
  }
  parts.push(text.slice(last));
  return <>{parts}</>;
}
