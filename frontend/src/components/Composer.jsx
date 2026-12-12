import { forwardRef, useLayoutEffect, useRef, useImperativeHandle } from "react";

export const MAX_CHARS = 2000;

const Composer = forwardRef(function Composer({ value, onChange, onSubmit, onStop, busy }, ref) {
  const textareaRef = useRef(null);
  useImperativeHandle(ref, () => ({ focus: () => textareaRef.current?.focus() }));

  useLayoutEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 180)}px`;
  }, [value]);

  const trimmed = value.trim();
  const tooLong = value.length > MAX_CHARS;
  const canSend = !busy && trimmed.length > 0 && !tooLong;

  const submit = (e) => {
    e.preventDefault();
    if (canSend) onSubmit(trimmed);
  };

  return (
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
        placeholder="Ask about Parsa's work, skills or background…"
        className="max-h-[180px] min-h-[44px] flex-1 resize-none bg-transparent px-3 py-2.5 text-base leading-6 sm:text-[15px] text-fg placeholder:text-muted focus:outline-none"
        aria-describedby={tooLong ? "composer-limit" : undefined}
      />
      {value.length > MAX_CHARS - 200 && (
        <span
          id="composer-limit"
          className={`self-center text-xs tabular-nums ${tooLong ? "text-danger" : "text-muted"}`}
        >
          {value.length}/{MAX_CHARS}
        </span>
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
  );
});

export default Composer;
