import AuroraMark from "./AuroraMark";

const SUGGESTIONS = [
  { title: "Who is Parsa?", hint: "Background and studies" },
  { title: "What's his tech stack?", hint: "Languages and frameworks" },
  { title: "How can I contact him?", hint: "Email, LinkedIn, website" },
  { title: "What can you help with?", hint: "What Aurora knows" },
];

export default function EmptyState({ onPick, onJobMatch }) {
  return (
    <div className="fade-in flex flex-1 flex-col justify-center py-10">
      <AuroraMark className="h-11 w-11" />
      <h2 className="mt-5 font-display text-3xl font-semibold tracking-tight text-fg sm:text-4xl">
        Hi, I'm Aurora.
      </h2>
      <p className="mt-2 max-w-md text-[15px] leading-relaxed text-muted">
        Parsa Meshkini's AI assistant. Ask me about his background, skills and work, or anything tech.
      </p>

      <ul className="mt-8 grid gap-2 sm:grid-cols-2">
        {SUGGESTIONS.map((s) => (
          <li key={s.title}>
            <button
              type="button"
              onClick={() => onPick(s.title)}
              className="group flex w-full flex-col items-start rounded-xl border border-line bg-surface/70 px-4 py-3 text-left transition hover:border-aurora/40 hover:bg-surface focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora"
            >
              <span className="text-[15px] font-medium text-fg">{s.title}</span>
              <span className="mt-0.5 text-sm text-muted group-hover:text-fg/70">{s.hint}</span>
            </button>
          </li>
        ))}
      </ul>

      {onJobMatch && (
        <button
          type="button"
          onClick={onJobMatch}
          className="group mt-2 flex w-full items-center gap-3 rounded-xl border border-aurora/30 bg-aurora/[0.06] px-4 py-3 text-left transition hover:border-aurora/60 hover:bg-aurora/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora"
        >
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-aurora/15 text-aurora" aria-hidden="true">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M9 6V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v1m-9 0h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2Zm-2 6h16" />
            </svg>
          </span>
          <span className="min-w-0">
            <span className="block text-[15px] font-medium text-fg">Hiring? Match a job description</span>
            <span className="block text-sm text-muted group-hover:text-fg/70">
              Paste a posting and see how Parsa's experience lines up
            </span>
          </span>
        </button>
      )}
    </div>
  );
}
