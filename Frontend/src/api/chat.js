import { API_BASE, ApiError, authHeaders, readError } from "./http.js";

/**
 * POST /api/chat and read the Server-Sent Events stream.
 * Calls onToken(text) for each piece, then onDone({sources, ai}).
 */
export async function streamChat(body, { onToken, onDone, onError, signal }) {
  let response;
  try {
    response = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json", Accept: "text/event-stream" }),
      body: JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Can't reach the SchemeSetu server. Check that the backend is running, then try again.", 0);
  }
  if (!response.ok) throw await readError(response);

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  const handle = (raw) => {
    const data = raw
      .split("\n")
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trimStart())
      .join("\n");
    if (!data) return;
    const event = JSON.parse(data);
    if (event.type === "token") onToken?.(event.content);
    else if (event.type === "done") onDone?.(event);
    else if (event.type === "error") onError?.(event.message);
  };

  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let boundary;
    while ((boundary = buffer.indexOf("\n\n")) !== -1) {
      handle(buffer.slice(0, boundary));
      buffer = buffer.slice(boundary + 2);
    }
  }
  if (buffer.trim()) handle(buffer);
}
