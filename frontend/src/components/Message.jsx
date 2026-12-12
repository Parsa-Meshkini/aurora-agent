import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import AuroraMark from "./AuroraMark";

const markdownComponents = {
  a: ({ node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
};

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

export function AssistantMessage({ content, streaming = false }) {
  return (
    <AssistantRow>
      <div
        className={`prose-aurora break-words text-[15px] leading-relaxed text-fg/90 ${streaming ? "is-streaming" : ""}`}
      >
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
          {content}
        </ReactMarkdown>
      </div>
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
