import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import AuroraMark from "./AuroraMark";

const CITATION = /(?<![\w\]])\[(\d{1,2})\](?!\()/g;

// Turn "[2]" markers into links the renderer below shows as citation chips.
function linkCitations(content, sources) {
  if (!sources.length) return content;
  const known = new Set(sources.map((s) => String(s.id)));
  return content.replace(CITATION, (match, n) => (known.has(n) ? `[${n}](#cite-${n})` : match));
}

function citedSources(content, sources) {
  const cited = new Set([...content.matchAll(CITATION)].map((m) => Number(m[1])));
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

export function UserMessage({ content }) {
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

export function AssistantMessage({ content, sources = [], streaming = false }) {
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
      {!streaming && cited.length > 0 && <SourceList sources={cited} />}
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
