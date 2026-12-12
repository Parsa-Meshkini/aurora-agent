// Same-origin in production; Vite proxies /api in development.
const API_BASE = import.meta.env.VITE_API_BASE || "";

export class AskError extends Error {
  constructor(kind, message) {
    super(message);
    this.kind = kind; // "rate_limited" | "unavailable" | "network" | "invalid"
  }
}

function post(path, body, signal) {
  return fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
}

async function errorFor(res) {
  const data = await res.json().catch(() => ({}));
  if (res.status === 429) {
    const wait = Number(res.headers.get("Retry-After"));
    const when =
      wait > 0 && wait < 120 ? `in ${Math.ceil(wait)} seconds` : wait >= 120 ? "later" : "in a minute";
    return new AskError("rate_limited", `You're sending messages quickly. Try again ${when}.`);
  }
  if (res.status === 400) {
    return new AskError("invalid", "That message couldn't be sent. Try shortening it.");
  }
  return new AskError("unavailable", data.detail || "Aurora is having trouble right now. Try again.");
}

const networkError = () =>
  new AskError("network", "Can't reach Aurora. Check your connection and try again.");

export async function ask(message, history) {
  let res;
  try {
    res = await post("/api/ask/", { message, history });
  } catch {
    throw networkError();
  }
  if (!res.ok) throw await errorFor(res);
  const data = await res.json().catch(() => ({}));
  return data.reply;
}

export async function shareChat(turns) {
  let res;
  try {
    res = await post("/api/share/", { turns });
  } catch {
    throw networkError();
  }
  if (res.status === 429) throw new AskError("rate_limited", "Too many share links. Try again later.");
  if (!res.ok) throw new AskError("unavailable", "This chat couldn't be shared. Try again.");
  return res.json();
}

/** A shared conversation, or null if it doesn't exist. */
export async function getShare(id) {
  const res = await fetch(`${API_BASE}/api/share/${encodeURIComponent(id)}/`);
  if (res.status === 404) return null;
  if (!res.ok) throw new AskError("unavailable", "Couldn't load this shared chat.");
  return res.json();
}

// Parse a Server-Sent Events body into { event, data } objects.
async function* readEvents(body) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let split;
    while ((split = buffer.indexOf("\n\n")) !== -1) {
      const block = buffer.slice(0, split);
      buffer = buffer.slice(split + 2);
      let event = "message";
      let data = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event: ")) event = line.slice(7);
        else if (line.startsWith("data: ")) data += line.slice(6);
      }
      yield { event, data: data ? JSON.parse(data) : {} };
    }
  }
}

/**
 * Stream a reply. Calls onSources(list) once, then onDelta(text) for each
 * chunk of text, onCards(cards) and onAction(action) as tools put them on
 * screen. Resolves once the reply is complete. Abort with `signal`.
 */
export async function askStream(
  message,
  history,
  { mode = "chat", onSources, onDelta, onCards, onAction, signal } = {}
) {
  let res;
  try {
    res = await post("/api/ask/stream/", { message, history, mode }, signal);
  } catch (err) {
    if (err.name === "AbortError") throw err;
    throw networkError();
  }
  if (!res.ok) throw await errorFor(res);

  try {
    for await (const { event, data } of readEvents(res.body)) {
      if (event === "delta") onDelta?.(data.text);
      else if (event === "sources") onSources?.(data.sources ?? []);
      else if (event === "cards") onCards?.(data.cards ?? []);
      else if (event === "action") onAction?.(data);
      else if (event === "done") return data;
      else if (event === "error") {
        throw new AskError("unavailable", data.detail || "Aurora lost its train of thought. Try again.");
      }
    }
  } catch (err) {
    if (err instanceof AskError || err.name === "AbortError") throw err;
    throw networkError();
  }
  // The connection closed without a done event.
  throw networkError();
}
