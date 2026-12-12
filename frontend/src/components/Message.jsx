import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import AuroraMark from "./AuroraMark";
import { canSpeak, speak, stopSpeaking, useIsSpeaking } from "../lib/speech";

// "[2]", "[1, 3]" -- but not array indexing like items[1] or Markdown links.
const CITATION = /(?<!\w)\[(\d{1,2}(?:\s*,\s*\d{1,2})*)\](?!\()/g;
const citationNumbers = (group) => group.split(",").map((n) => n.trim());

// Turn citation markers into links the renderer below shows as chips.
function linkCitations(content, sources) {
  if (!sources.length) return content;
  const known = new Set(sources.map((s) => String(s.id)));
  return content.replace(CITATION, (match, group) => {
    const numbers = citationNumbers(group);
    if (!numbers.every((n) => known.has(n))) return match;
    return numbers.map((n) => `[${n}](#cite-${n})`).join("");
  });
}

function citedSources(content, sources) {
  const cited = new Set(
    [...content.matchAll(CITATION)].flatMap((m) => citationNumbers(m[1]).map(Number))
  );
  return sources.filter((s) => cited.has(s.id));
}

function markdownComponents(sources) {
  const byId = Object.fromEntries(sources.map((s) => [`#cite-${s.id}`, s]));
  return {
    a: ({ node, href, children, ...props }) => {
      const source = byId[href];
      if (source) {
        return (
          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="citation"
            title={source.title}
            aria-label={`Source ${source.id}: ${source.title}`}
          >
            {source.id}
          </a>
        );
      }
      return (
        <a href={href} {...props} target="_blank" rel="noopener noreferrer">
          {children}
        </a>
      );
    },
  };
}

function SourceList({ sources }) {
  return (
    <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
      <span className="text-muted">Sources</span>
      {sources.map((s) => (
        <a
          key={s.id}
          href={s.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 rounded-full border border-line bg-surface/80 px-2.5 py-1 text-fg/80 transition hover:border-aurora/50 hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
        >
          <span className="font-medium text-aurora">{s.id}</span>
          {s.title}
        </a>
      ))}
    </div>
  );
}

export function UserMessage({ content, kind = "text" }) {
  if (kind === "job") {
    const firstLine = content.split("\n").find((line) => line.trim()) ?? "Job description";
    return (
      <div className="fade-in flex justify-end">
        <details className="group max-w-[85%] rounded-2xl rounded-br-md border border-aurora/25 bg-raised px-4 py-2.5 text-[15px] text-fg sm:max-w-[75%]">
          <summary className="cursor-pointer list-none">
            <span className="block text-xs font-medium uppercase tracking-wide text-aurora">
              Job description · {content.length.toLocaleString()} characters
            </span>
            <span className="mt-0.5 block truncate text-fg/90">{firstLine}</span>
            <span className="mt-1 block text-xs text-muted group-open:hidden">Show full posting</span>
          </summary>
          <p className="mt-2 max-h-72 overflow-y-auto whitespace-pre-wrap break-words text-sm leading-relaxed text-fg/80">
            {content}
          </p>
        </details>
      </div>
    );
  }
  return (
    <div className="fade-in flex justify-end">
      <p className="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl rounded-br-md bg-raised px-4 py-2.5 text-[15px] leading-relaxed text-fg sm:max-w-[75%]">
        {content}
      </p>
    </div>
  );
}

function AssistantRow({ children }) {
  return (
    <div className="fade-in flex gap-3">
      <AuroraMark className="mt-0.5 h-8 w-8 shrink-0" />
      <div className="min-w-0 flex-1 pt-1">{children}</div>
    </div>
  );
}

function ProjectCard({ card }) {
  return (
    <article className="flex flex-col overflow-hidden rounded-xl border border-line bg-surface/90 transition hover:border-aurora/40">
      <div className="h-1 bg-gradient-to-r from-[#3ef2a0] via-[#38d2f8] to-[#a78bfa]" aria-hidden="true" />
      <div className="flex flex-1 flex-col gap-2 p-3.5">
        <h3 className="font-display text-[15px] font-semibold text-fg">{card.name}</h3>
        <p className="text-sm leading-snug text-muted">{card.tagline}</p>
        <ul className="flex flex-wrap gap-1.5" aria-label="Tech stack">
          {card.stack.slice(0, 6).map((tech) => (
            <li key={tech} className="rounded-md bg-raised px-1.5 py-0.5 text-[11px] text-fg/75">
              {tech}
            </li>
          ))}
        </ul>
        <div className="mt-auto flex gap-3 pt-1 text-sm">
          {card.repo && (
            <a href={card.repo} target="_blank" rel="noopener noreferrer" className="text-aurora hover:underline">
              Code ↗
            </a>
          )}
          {card.details && (
            <a href={card.details} target="_blank" rel="noopener noreferrer" className="text-aurora hover:underline">
              Details ↗
            </a>
          )}
          {card.demo && (
            <a href={card.demo} target="_blank" rel="noopener noreferrer" className="text-aurora hover:underline">
              Live demo ↗
            </a>
          )}
        </div>
      </div>
    </article>
  );
}

const ACTION_ICONS = {
  booking: "M8 2v3M16 2v3M3.5 9h17M5 4.5h14A1.5 1.5 0 0 1 20.5 6v13a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 19V6A1.5 1.5 0 0 1 5 4.5Z",
  resume: "M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Zm0 0v5h5M9 13h6M9 17h6",
};

function ActionButton({ action }) {
  return (
    <a
      href={action.url}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex items-center gap-2 rounded-xl bg-aurora px-4 py-2 text-sm font-medium text-ink transition hover:bg-aurora/90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora"
    >
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d={ACTION_ICONS[action.kind] ?? ACTION_ICONS.resume} />
      </svg>
      {action.label}
    </a>
  );
}

function ListenButton({ id, content }) {
  const speaking = useIsSpeaking(id);
  return (
    <button
      type="button"
      onClick={() => (speaking ? stopSpeaking() : speak(id, content))}
      aria-pressed={speaking}
      className="inline-flex items-center gap-1.5 rounded-md px-1.5 py-1 text-xs text-muted transition hover:bg-surface hover:text-fg focus-visible:outline focus-visible:outline-2 focus-visible:outline-aurora"
    >
      <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        {speaking ? (
          <rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor" />
        ) : (
          <path d="M4 9v6h4l5 4V5L8 9H4Zm12.5-.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12" />
        )}
      </svg>
      {speaking ? "Stop" : "Listen"}
    </button>
  );
}

export function AssistantMessage({
  id,
  content,
  sources = [],
  cards = [],
  actions = [],
  streaming = false,
}) {
  const cited = citedSources(content, sources);
  return (
    <AssistantRow>
      <div
        className={`prose-aurora break-words text-[15px] leading-relaxed text-fg/90 ${streaming ? "is-streaming" : ""}`}
      >
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents(sources)}>
          {linkCitations(content, sources)}
        </ReactMarkdown>
      </div>
      {cards.length > 0 && (
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {cards.map((card) => (
            <ProjectCard key={card.id} card={card} />
          ))}
        </div>
      )}
      {actions.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {actions.map((action) => (
            <ActionButton key={action.kind} action={action} />
          ))}
        </div>
      )}
      {!streaming && cited.length > 0 && <SourceList sources={cited} />}
      {!streaming && canSpeak && content && (
        <div className="mt-2 -ml-1.5">
          <ListenButton id={id} content={content} />
        </div>
      )}
    </AssistantRow>
  );
}

export function TypingIndicator() {
  return (
    <AssistantRow>
      <div className="flex h-7 items-center gap-1" role="status" aria-label="Aurora is thinking">
        <span className="typing-dot h-1.5 w-1.5 rounded-full bg-aurora" />
        <span className="typing-dot h-1.5 w-1.5 rounded-full bg-aurora" />
        <span className="typing-dot h-1.5 w-1.5 rounded-full bg-aurora" />
      </div>
    </AssistantRow>
  );
}

export function ErrorNotice({ message, onRetry }) {
  return (
    <div
      role="alert"
      className="fade-in flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border border-danger/30 bg-danger/[0.06] px-4 py-3 text-sm text-fg/90"
    >
      <span className="min-w-0 flex-1">{message}</span>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-lg border border-line bg-surface px-3 py-1.5 text-sm font-medium text-fg transition hover:border-aurora/50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-aurora"
        >
          Retry
        </button>
      )}
    </div>
  );
}
