import { useState } from "react";
import { shareChat } from "../lib/api";

const MAX_SHARED_TURNS = 20;

// Finished, signed replies paired with the question that produced them.
export function shareableTurns(messages) {
  return messages
    .filter((m) => m.role === "assistant" && m.signature && !m.streaming)
    .slice(-MAX_SHARED_TURNS)
    .map((m) => ({
      question: m.question,
      kind: m.kind,
      reply: m.content,
      sources: m.sources,
      // A reply loaded from a share link carries the exact ids it was signed with.
      cards: m.signed?.cards ?? m.cards.map((c) => c.id),
      actions: m.signed?.actions ?? m.actions.map((a) => a.kind),
      signature: m.signature,
    }));
}

export function ShareButton({ messages, compact = false }) {
  const [state, setState] = useState({ status: "idle" }); // idle | sharing | done | error
  const turns = shareableTurns(messages);
  if (!turns.length) return null;

  async function share() {
    setState({ status: "sharing" });
    try {
      const url = new URL((await shareChat(turns)).url, window.location.origin).href;
      let copied = false;
      try {
        // Clipboard can be blocked, or hang without focus (e.g. inside the embed
        // iframe); give it a second, then show the link either way.
        await Promise.race([
          navigator.clipboard.writeText(url),
          new Promise((_, reject) => setTimeout(reject, 1000)),
        ]);
        copied = true;
      } catch {
        // Not copied; the link is shown for manual copying.
      }
      setState({ status: "done", url, copied });
    } catch (err) {
      setState({ status: "error", message: err.message });
    }
  }

  return (
    // In the narrow widget the popup is anchored to the whole header (not this
    // button) so it spans the panel instead of hanging off its left edge.
    <div className={compact ? "" : "relative"}>
      <button
        type="button"
        onClick={share}
        disabled={state.status === "sharing"}
        className={`rounded-lg py-1.5 text-sm text-muted transition hover:bg-surface hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora disabled:opacity-60 ${compact ? "px-2" : "px-3"}`}
      >
        {state.status === "sharing" ? "Sharing…" : "Share"}
      </button>
      {(state.status === "done" || state.status === "error") && (
        <div
          role="status"
          className={`fade-in absolute z-20 rounded-xl border border-line bg-surface p-3 text-sm shadow-[0_8px_30px_rgb(0_0_0/0.45)] ${
            compact ? "inset-x-3 top-14" : "right-0 top-11 w-72"
          }`}
        >
          {state.status === "done" ? (
            <>
              <p className="font-medium text-fg">{state.copied ? "Link copied" : "Share link ready"}</p>
              <p className="mt-0.5 text-xs text-muted">Anyone with the link can read this chat.</p>
              <input
                readOnly
                value={state.url}
                onFocus={(e) => e.target.select()}
                aria-label="Share link"
                className="mt-2 w-full rounded-lg border border-line bg-raised px-2 py-1.5 text-xs text-fg"
              />
            </>
          ) : (
            <p className="text-danger">{state.message}</p>
          )}
          <button
            type="button"
            onClick={() => setState({ status: "idle" })}
            className="mt-2 text-xs text-muted hover:text-fg"
          >
            Close
          </button>
        </div>
      )}
    </div>
  );
}

export function SharedBanner({ shared }) {
  if (shared.status === "loading") {
    return <p className="pt-8 text-sm text-muted">Loading shared conversation…</p>;
  }
  if (shared.status === "missing") {
    return (
      <p className="pt-8 text-sm text-muted">
        This shared conversation doesn't exist or has been removed.
      </p>
    );
  }
  const date = new Date(shared.createdAt).toLocaleDateString(undefined, { dateStyle: "medium" });
  return (
    <div className="mt-8 rounded-xl border border-aurora/25 bg-aurora/[0.06] px-4 py-3 text-sm">
      <p className="font-medium text-fg">Shared conversation</p>
      <p className="mt-0.5 text-muted">
        Someone shared this chat with Aurora on {date}. Every reply is verified as Aurora's own.
      </p>
    </div>
  );
}

export function SharedFooter({ onContinue, onNewChat, canContinue }) {
  return (
    <div className="flex flex-wrap justify-center gap-2">
      {canContinue && (
        <button
          type="button"
          onClick={onContinue}
          className="rounded-xl bg-aurora px-4 py-2.5 text-sm font-medium text-ink transition hover:bg-aurora/90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora"
        >
          Continue this conversation
        </button>
      )}
      <button
        type="button"
        onClick={onNewChat}
        className="rounded-xl border border-line bg-surface px-4 py-2.5 text-sm text-fg transition hover:border-aurora/50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora"
      >
        Ask Aurora yourself
      </button>
    </div>
  );
}
