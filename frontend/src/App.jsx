import { useEffect, useRef, useState } from "react";
import AuroraMark from "./components/AuroraMark";
import AuroraSky from "./components/AuroraSky";
import Composer from "./components/Composer";
import EmptyState from "./components/EmptyState";
import { AssistantMessage, ErrorNotice, TypingIndicator, UserMessage } from "./components/Message";
import { ask } from "./lib/api";

let nextId = 0;
const makeId = () => ++nextId;

export default function App() {
  const [messages, setMessages] = useState([]); // { id, role: "user" | "assistant", content }
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null); // { message, retryText }
  const composerRef = useRef(null);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy, error]);

  async function send(text, priorMessages = messages) {
    setError(null);
    setBusy(true);
    const history = priorMessages.map(({ role, content }) => ({ role, content }));
    setMessages([...priorMessages, { id: makeId(), role: "user", content: text }]);

    try {
      const reply = await ask(text, history);
      setMessages((prev) => [...prev, { id: makeId(), role: "assistant", content: reply }]);
    } catch (err) {
      setError({ message: err.message, retryText: text, priorMessages });
    } finally {
      setBusy(false);
      composerRef.current?.focus();
    }
  }

  function submitDraft(text) {
    setDraft("");
    send(text);
  }

  function retry() {
    // Drop the failed user turn, then resend it.
    send(error.retryText, error.priorMessages);
  }

  function newChat() {
    setMessages([]);
    setError(null);
    setDraft("");
    composerRef.current?.focus();
  }

  const isEmpty = messages.length === 0 && !error;

  return (
    <div className="relative flex h-full flex-col">
      <AuroraSky />

      <header className="relative z-10 border-b border-line/60 bg-ink/70 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-3xl items-center gap-3 px-4">
          <AuroraMark className="h-6 w-6" />
          <div className="flex min-w-0 flex-1 items-baseline gap-2">
            <h1 className="font-display text-lg font-semibold tracking-tight">Aurora</h1>
            <span className="hidden truncate text-sm text-muted sm:inline">by Parsa Meshkini</span>
          </div>
          {!isEmpty && (
            <button
              type="button"
              onClick={newChat}
              className="rounded-lg px-3 py-1.5 text-sm text-muted transition hover:bg-surface hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
            >
              New chat
            </button>
          )}
          <a
            href="https://www.parsameshkini.com"
            className="rounded-lg border border-line px-3 py-1.5 text-sm text-fg/90 transition hover:border-aurora/40 hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
          >
            Portfolio
          </a>
        </div>
      </header>

      <main className="relative z-10 flex-1 overflow-y-auto">
        <div className="mx-auto flex min-h-full max-w-3xl flex-col px-4">
          {isEmpty ? (
            <EmptyState onPick={(text) => send(text)} />
          ) : (
            <div className="flex flex-col gap-6 py-8" aria-live="polite" aria-busy={busy}>
              {messages.map((m) =>
                m.role === "user" ? (
                  <UserMessage key={m.id} content={m.content} />
                ) : (
                  <AssistantMessage key={m.id} content={m.content} />
                )
              )}
              {busy && <TypingIndicator />}
              {error && <ErrorNotice message={error.message} onRetry={busy ? null : retry} />}
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </main>

      <footer className="relative z-10 bg-gradient-to-t from-ink via-ink to-ink/0 pb-[max(env(safe-area-inset-bottom),12px)] pt-2">
        <div className="mx-auto max-w-3xl px-4">
          <Composer ref={composerRef} value={draft} onChange={setDraft} onSubmit={submitDraft} busy={busy} />
          <p className="mt-2 text-center text-xs text-muted">
            Aurora can make mistakes. Powered by Google Gemini.
          </p>
        </div>
      </footer>
    </div>
  );
}
