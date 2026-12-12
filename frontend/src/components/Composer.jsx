import { forwardRef, useLayoutEffect, useRef, useImperativeHandle } from "react";
import { canListen, useDictation } from "../lib/speech";

const MODES = {
  chat: {
    maxChars: 2000,
    minChars: 1,
    maxHeight: 180,
    placeholder: "Ask about Parsa's work, skills or background…",
  },
  job_match: {
    maxChars: 12000,
    minChars: 80,
    maxHeight: 320,
    placeholder: "Paste a job description and Aurora will assess how Parsa fits it…",
  },
};

const Composer = forwardRef(function Composer(
  { value, onChange, onSubmit, onStop, busy, mode = "chat", onModeChange },
  ref
) {
  const { maxChars, minChars, maxHeight, placeholder } = MODES[mode];
  const textareaRef = useRef(null);
  const dictation = useDictation({
    onText: onChange,
    // Speaking a question sends it, like pressing Enter.
    onDone: (text) => !busy && text.length <= maxChars && onSubmit(text, { voice: true }),
  });
  const showMic = canListen && mode === "chat";
  useImperativeHandle(ref, () => ({ focus: () => textareaRef.current?.focus() }));

  useLayoutEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, maxHeight)}px`;
  }, [value, maxHeight]);

  const trimmed = value.trim();
  const tooLong = value.length > maxChars;
  const tooShort = trimmed.length < minChars;
  const canSend = !busy && !tooShort && !tooLong;
  // A long paste in chat is almost always a job posting; offer the right mode.
  const looksLikePosting =
    mode === "chat" && tooLong && value.length <= MODES.job_match.maxChars && onModeChange;

  const submit = (e) => {
    e.preventDefault();
    if (canSend) onSubmit(trimmed);
  };

  return (
    <>
      {onModeChange && (
        <div className="mb-2 flex items-center gap-1 text-sm" role="group" aria-label="Mode">
          {[
            ["chat", "Chat"],
            ["job_match", "Match a job"],
          ].map(([id, label]) => (
            <button
              key={id}
              type="button"
              aria-pressed={mode === id}
              onClick={() => {
                onModeChange(id);
                textareaRef.current?.focus();
              }}
              className={`rounded-full px-3 py-1 transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora ${
                mode === id
                  ? "bg-aurora/15 text-aurora ring-1 ring-aurora/40"
                  : "text-muted hover:bg-surface hover:text-fg"
              }`}
            >
              {label}
            </button>
          ))}
          {mode === "job_match" && (
            <span className="ml-2 hidden text-xs text-muted sm:inline">
              Fit verdict, evidence from his projects, and gaps to ask about
            </span>
          )}
        </div>
      )}
      {/* Above the box, not beside it: inline it squeezed the text area to a sliver
          in the narrow embed widget. */}
      {value.length > maxChars - 200 && (
        <div id="composer-limit" className="mb-2 flex flex-wrap items-baseline gap-x-2 gap-y-1 text-xs" aria-live="polite">
          <span className={`tabular-nums ${tooLong ? "text-danger" : "text-muted"}`}>
            {value.length.toLocaleString()} / {maxChars.toLocaleString()} characters
          </span>
          {looksLikePosting ? (
            <button
              type="button"
              onClick={() => {
                onModeChange("job_match");
                textareaRef.current?.focus();
              }}
              className="font-medium text-aurora hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
            >
              Pasting a job posting? Switch to Match a job
            </button>
          ) : (
            tooLong && <span className="text-muted">Shorten it to send.</span>
          )}
        </div>
      )}
      <form
        onSubmit={submit}
        className="flex items-end gap-2 rounded-2xl border border-line bg-surface p-2 shadow-[0_8px_30px_rgb(0_0_0/0.35)] transition focus-within:border-aurora/40"
      >
        <label htmlFor="composer" className="sr-only">
          Message Aurora
        </label>
        <textarea
          id="composer"
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e);
          }}
          placeholder={placeholder}
          style={{ maxHeight }}
          className="min-h-[44px] flex-1 resize-none bg-transparent px-3 py-2.5 text-base leading-6 sm:text-[15px] text-fg placeholder:text-muted focus:outline-none"
          aria-describedby={tooLong ? "composer-limit" : undefined}
        />
        {showMic && !busy && (
        <button
          type="button"
          onClick={() => (dictation.listening ? dictation.stop() : dictation.start(value))}
          aria-pressed={dictation.listening}
          aria-label={dictation.listening ? "Stop listening" : "Ask with your voice"}
          title={dictation.listening ? "Listening… tap to stop" : "Ask with your voice"}
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora ${
            dictation.listening
              ? "mic-live bg-danger/15 text-danger"
              : "text-muted hover:bg-raised hover:text-fg"
          }`}
        >
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <rect x="9" y="3" width="6" height="11" rx="3" />
            <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
          </svg>
        </button>
      )}
      {busy && onStop ? (
          <button
            type="button"
            onClick={onStop}
            aria-label="Stop reply"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-line bg-raised text-fg transition hover:border-aurora/50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora"
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor" aria-hidden="true">
              <rect x="6" y="6" width="12" height="12" rx="2" />
            </svg>
          </button>
        ) : (
          <button
            type="submit"
            disabled={!canSend}
            aria-label="Send message"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-aurora text-ink transition hover:bg-aurora/90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora disabled:cursor-not-allowed disabled:bg-raised disabled:text-muted"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M12 19V5M5 12l7-7 7 7" />
            </svg>
          </button>
        )}
      </form>
    </>
  );
});

export default Composer;
