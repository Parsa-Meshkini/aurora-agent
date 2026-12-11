// Same-origin in production; Vite proxies /api in development.
const API_BASE = import.meta.env.VITE_API_BASE || "";

export class AskError extends Error {
  constructor(kind, message) {
    super(message);
    this.kind = kind; // "rate_limited" | "unavailable" | "network" | "invalid"
  }
}

export async function ask(message, history) {
  let res;
  try {
    res = await fetch(`${API_BASE}/api/ask/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history }),
    });
  } catch {
    throw new AskError("network", "Can't reach Aurora. Check your connection and try again.");
  }

  const data = await res.json().catch(() => ({}));
  if (res.ok) return data.reply;

  if (res.status === 429) {
    const wait = Number(res.headers.get("Retry-After"));
    const when =
      wait > 0 && wait < 120 ? `in ${Math.ceil(wait)} seconds` : wait >= 120 ? "later" : "in a minute";
    throw new AskError("rate_limited", `You're sending messages quickly. Try again ${when}.`);
  }
  if (res.status === 400) {
    throw new AskError("invalid", "That message couldn't be sent. Try shortening it.");
  }
  throw new AskError("unavailable", data.detail || "Aurora is having trouble right now. Try again.");
}
