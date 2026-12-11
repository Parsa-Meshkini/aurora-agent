import AuroraMark from "./AuroraMark";

const SUGGESTIONS = [
  { title: "Who is Parsa?", hint: "Background and studies" },
  { title: "What's his tech stack?", hint: "Languages and frameworks" },
  { title: "How can I contact him?", hint: "Email, LinkedIn, website" },
  { title: "What can you help with?", hint: "What Aurora knows" },
];

export default function EmptyState({ onPick }) {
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
    </div>
  );
}
