// Thin client for the FastAPI backend. Every function throws an Error whose
// message is safe to show to the user.

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the Tickmark server. Is the backend running on port 8000?");
  }
  if (res.ok) return res.json();

  let detail = `Request failed (${res.status}).`;
  try {
    const body = await res.json();
    // FastAPI sends a string for HTTPException and a list for validation errors.
    if (typeof body.detail === "string") detail = body.detail;
    else if (Array.isArray(body.detail)) detail = body.detail.map((d) => d.msg).join("; ");
  } catch {
    // Body was not JSON; keep the status-based message.
  }
  throw new Error(detail);
}

export const getHealth = () => request("/api/health");

export const listDocuments = () => request("/api/documents");

export function uploadDocument(file) {
  const form = new FormData();
  form.append("file", file);
  return request("/api/documents", { method: "POST", body: form });
}

export const askQuestion = (docId, question) =>
  request(`/api/documents/${docId}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

export const getMetrics = (docId, refresh = false) =>
  request(`/api/documents/${docId}/metrics${refresh ? "?refresh=true" : ""}`);

export const metricsCsvUrl = (docId) => `/api/documents/${docId}/metrics.csv`;

// #page=N opens that page in the PDF viewers built into Chrome, Edge and
// Firefox. view=FitH asks for fit-to-width; some viewers ignore it (the
// Claude app's browser pane did), so the passages panel shows the text too.
// navpanes=0 hides the thumbnail sidebar, which otherwise fills the narrow
// source pane.
export const pdfUrl = (docId, page) =>
  `/api/documents/${docId}/pdf#page=${page}&view=FitH&navpanes=0`;
