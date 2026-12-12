import { useEffect, useRef, useState } from "react";
import AuroraMark from "./components/AuroraMark";
import AuroraSky from "./components/AuroraSky";
import Composer from "./components/Composer";
import EmptyState from "./components/EmptyState";
import { AssistantMessage, ErrorNotice, TypingIndicator, UserMessage } from "./components/Message";
import { ShareButton, SharedBanner, SharedFooter } from "./components/Share";
import { askStream, getShare } from "./lib/api";
import { speak, stopSpeaking } from "./lib/speech";

let nextId = 0;
const makeId = () => ++nextId;

// Matches the API's per-turn limit; a pasted job description can be longer.
const MAX_HISTORY_TURN_CHARS = 4000;

// Running inside the embed widget's iframe on another site (/embed.js).
const EMBEDDED = new URLSearchParams(window.location.search).has("embed") && window.parent !== window;

const SHARE_PATH = /^\/s\/([\w-]{6,16})\/?$/;

// A stored shared turn back into the question and reply messages.
function messagesFromShare(turns) {
  return turns.flatMap((t) => [
    { id: makeId(), role: "user", content: t.question, kind: t.kind },
    {
      id: makeId(),
      role: "assistant",
      content: t.reply,
      question: t.question,
      kind: t.kind,
      sources: t.sources,
      cards: t.cards,
      actions: t.actions,
      signature: t.share.signature,
      signed: t.share,
    },
  ]);
}

export default function App() {
  const [messages, setMessages] = useState([]); // { id, role: "user" | "assistant", content }
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null); // { message, retryText, priorMessages, mode }
  const [mode, setMode] = useState("chat"); // "chat" | "job_match"
  // Viewing /s/<id>: { status: "loading" | "ready" | "missing", ... }
  const [shared, setShared] = useState(() =>
    SHARE_PATH.test(window.location.pathname) ? { status: "loading" } : null
  );
  const composerRef = useRef(null);
  const abortRef = useRef(null);
  const scrollRef = useRef(null);

  useEffect(() => {
    // Scroll only the conversation pane. scrollIntoView would also scroll the
    // host page when Aurora runs inside the embed widget.
    const pane = scrollRef.current;
    if (pane && (messages.length || busy || error)) {
      pane.scrollTo({ top: pane.scrollHeight, behavior: "smooth" });
    }
  }, [messages, busy, error]);

  useEffect(() => {
    if (!EMBEDDED) return undefined;
    // Let Escape close the widget even though focus is inside this iframe.
    const onKey = (e) => {
      if (e.key === "Escape") window.parent.postMessage({ type: "aurora:close" }, "*");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    const id = window.location.pathname.match(SHARE_PATH)?.[1];
    if (!id) return;
    getShare(id)
      .then((chat) => {
        if (!chat) return setShared({ status: "missing" });
        setMessages(messagesFromShare(chat.turns));
        setShared({ status: "ready", createdAt: chat.created_at });
        document.title = `${chat.title} · Aurora`;
      })
      .catch(() => setShared({ status: "missing" }));
  }, []);

  function leaveShared() {
    setShared(null);
    window.history.replaceState(null, "", "/");
    document.title = "Aurora — Parsa Meshkini's AI assistant";
  }

  async function send(text, priorMessages = messages, sendMode = "chat", { aloud = false } = {}) {
    setError(null);
    setBusy(true);
    stopSpeaking();
    const history = priorMessages.map(({ role, content }) => ({
      role,
      content: content.slice(0, MAX_HISTORY_TURN_CHARS),
    }));
    const replyId = makeId();
    const kind = sendMode === "job_match" ? "job" : "text";
    setMessages([...priorMessages, { id: makeId(), role: "user", content: text, kind }]);

    const controller = new AbortController();
    abortRef.current = controller;
    let received = "";
    let sources = [];
    let started = false;
    const updateReply = (update) =>
      setMessages((prev) => prev.map((m) => (m.id === replyId ? { ...m, ...update(m) } : m)));
    // The reply appears with whatever arrives first: text, cards or a button.
    const ensureReply = () => {
      if (started) return;
      started = true;
      setMessages((prev) => [
        ...prev,
        {
          id: replyId,
          role: "assistant",
          content: "",
          question: text,
          kind,
          sources,
          cards: [],
          actions: [],
          streaming: true,
        },
      ]);
    };

    try {
      const done = await askStream(text, history, {
        mode: sendMode,
        signal: controller.signal,
        onSources: (list) => {
          sources = list;
        },
        onDelta: (chunk) => {
          ensureReply();
          received += chunk;
          updateReply(() => ({ content: received }));
        },
        onCards: (cards) => {
          ensureReply();
          updateReply((m) => ({ cards: [...m.cards, ...cards] }));
        },
        onAction: (action) => {
          ensureReply();
          updateReply((m) => ({ actions: [...m.actions, action] }));
        },
      });
      // The signature lets this exchange be shared later.
      updateReply(() => ({ streaming: false, signature: done.signature }));
      // A question asked by voice gets its answer read back.
      if (aloud && received) speak(replyId, received);
    } catch (err) {
      if (err.name === "AbortError") {
        // Keep whatever arrived before Stop was pressed.
        updateReply(() => ({ streaming: false }));
      } else {
        setMessages((prev) => prev.filter((m) => m.id !== replyId));
        setError({ message: err.message, retryText: text, priorMessages, mode: sendMode });
      }
    } finally {
      abortRef.current = null;
      setBusy(false);
      composerRef.current?.focus();
    }
  }

  function stop() {
    abortRef.current?.abort();
  }

  function submitDraft(text, { voice = false } = {}) {
    setDraft("");
    // A job match is a one-off; follow-up questions go back to normal chat.
    setMode("chat");
    send(text, messages, mode, { aloud: voice });
  }

  function retry() {
    // Drop the failed user turn, then resend it.
    send(error.retryText, error.priorMessages, error.mode);
  }

  function startJobMatch() {
    setMode("job_match");
    setDraft("");
    composerRef.current?.focus();
  }

  function newChat() {
    if (shared) leaveShared();
    stop();
    stopSpeaking();
    setMode("chat");
    setMessages([]);
    setError(null);
    setDraft("");
    composerRef.current?.focus();
  }

  const isEmpty = messages.length === 0 && !error && !shared;
  const streaming = messages.some((m) => m.streaming);
  const activity = !busy ? "idle" : streaming ? "speaking" : "thinking";

  return (
    <div className="relative flex h-full flex-col">
      <AuroraSky activity={activity} />

      <header className="relative z-10 border-b border-line/60 bg-ink/70 backdrop-blur">
        {/* In the widget, leave room for its close button in the top-right corner. */}
        <div className={`mx-auto flex h-14 max-w-3xl items-center gap-3 px-4 ${EMBEDDED ? "pr-14" : ""}`}>
          <AuroraMark className="h-6 w-6" />
          <div className="flex min-w-0 flex-1 items-baseline gap-2">
            <h1 className="font-display text-lg font-semibold tracking-tight">Aurora</h1>
            <span className="hidden truncate text-sm text-muted sm:inline">by Parsa Meshkini</span>
          </div>
          {!shared && !busy && <ShareButton messages={messages} />}
          {!isEmpty && (
            <button
              type="button"
              onClick={newChat}
              className="rounded-lg px-3 py-1.5 text-sm text-muted transition hover:bg-surface hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
            >
              New chat
            </button>
          )}
          {EMBEDDED ? (
            <a
              href="/"
              target="_blank"
              rel="noopener"
              className="rounded-lg px-2 py-1.5 text-sm text-muted transition hover:bg-surface hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
            >
              Open full ↗
            </a>
          ) : (
            <a
              href="https://www.parsameshkini.com"
              className="rounded-lg border border-line px-3 py-1.5 text-sm text-fg/90 transition hover:border-aurora/40 hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
            >
              Portfolio
            </a>
          )}
        </div>
      </header>

      <main ref={scrollRef} className="relative z-10 flex-1 overflow-y-auto">
        <div className="mx-auto flex min-h-full max-w-3xl flex-col px-4">
          {isEmpty ? (
            <EmptyState onPick={(text) => send(text)} onJobMatch={startJobMatch} />
          ) : (
            <>
              {shared && <SharedBanner shared={shared} />}
              <div className="flex flex-col gap-6 py-8" aria-live="polite" aria-busy={busy}>
                {messages.map((m) =>
                  m.role === "user" ? (
                    <UserMessage key={m.id} content={m.content} kind={m.kind} />
                  ) : (
                    <AssistantMessage
                      key={m.id}
                      id={m.id}
                      content={m.content}
                      sources={m.sources}
                      cards={m.cards}
                      actions={m.actions}
                      streaming={m.streaming}
                    />
                  )
                )}
                {busy && !streaming && <TypingIndicator />}
                {error && <ErrorNotice message={error.message} onRetry={busy ? null : retry} />}
              </div>
            </>
          )}
        </div>
      </main>

      <footer className="relative z-10 bg-gradient-to-t from-ink via-ink to-ink/0 pb-[max(env(safe-area-inset-bottom),12px)] pt-2">
        <div className="mx-auto max-w-3xl px-4">
          {shared ? (
            <SharedFooter
              canContinue={shared.status === "ready"}
              onContinue={leaveShared}
              onNewChat={newChat}
            />
          ) : (
            <Composer
              ref={composerRef}
              value={draft}
              onChange={setDraft}
              onSubmit={submitDraft}
              onStop={stop}
              busy={busy}
              mode={mode}
              onModeChange={setMode}
            />
          )}
          <p className="mt-2 text-center text-xs text-muted">
            Aurora can make mistakes. Powered by Google Gemini. Questions are logged
            anonymously to improve answers.
          </p>
        </div>
      </footer>
    </div>
  );
}
