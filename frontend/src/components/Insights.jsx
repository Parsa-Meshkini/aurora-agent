import { useEffect, useState } from "react";
import AuroraMark from "./AuroraMark";

// Private dashboard at /insights: what visitors ask and what Aurora couldn't answer.

const TOKEN_KEY = "aurora.insightsToken";
const BAR = "#1fa894"; // validated against the dark surface (dataviz palette check)
const BAR_HOVER = "rgb(var(--aurora))";

function readToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

function saveToken(token) {
  try {
    if (token) sessionStorage.setItem(TOKEN_KEY, token);
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // Storage blocked: the token just isn't remembered.
  }
}

async function fetchInsights(token) {
  const res = await fetch("/api/insights/", { headers: { Authorization: `Bearer ${token}` } });
  if (res.status === 401) throw new Error("That token isn't right.");
  if (res.status === 404) throw new Error("Insights aren't enabled on this server (set INSIGHTS_TOKEN).");
  if (res.status === 429) throw new Error("Too many attempts. Try again later.");
  if (!res.ok) throw new Error("Couldn't load insights.");
  return res.json();
}

const shortDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" });

function relative(iso) {
  const minutes = Math.round((Date.now() - new Date(iso)) / 60000);
  if (minutes < 60) return `${Math.max(1, minutes)}m ago`;
  if (minutes < 60 * 24) return `${Math.round(minutes / 60)}h ago`;
  return `${Math.round(minutes / 1440)}d ago`;
}

function Tile({ label, value, hint }) {
  return (
    <div className="rounded-xl border border-line bg-surface/80 px-4 py-3">
      <p className="text-xs text-muted">{label}</p>
      <p className="mt-1 font-display text-2xl font-semibold tabular-nums text-fg">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
    </div>
  );
}

// Columns with a 4px rounded top, square at the baseline.
function columnPath(x, y, w, h) {
  if (h <= 0) return "";
  const r = Math.min(4, w / 2, h);
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
}

function DailyChart({ daily }) {
  const [hover, setHover] = useState(null);
  const width = 600;
  const height = 160;
  const top = 12;
  const slot = width / daily.length;
  const barWidth = Math.min(16, slot - 2);
  const max = Math.max(1, ...daily.map((d) => d.count));
  const plot = height - top;
  const total = daily.reduce((sum, d) => sum + d.count, 0);
  const active = hover === null ? null : daily[hover];
  // Keep the tooltip inside the chart: pin it to the bar's outer side near either edge.
  const tooltip =
    hover < 3
      ? { anchor: 0, shift: "" }
      : hover > daily.length - 4
        ? { anchor: 1, shift: "-translate-x-full" }
        : { anchor: 0.5, shift: "-translate-x-1/2" };

  return (
    <figure className="rounded-xl border border-line bg-surface/80 p-4">
      <figcaption className="flex items-baseline justify-between">
        <span className="text-sm font-medium text-fg">Questions per day</span>
        <span className="text-xs text-muted">peak {max}</span>
      </figcaption>
      <div className="relative mt-3">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="block h-40 w-full"
          preserveAspectRatio="none"
          role="img"
          aria-label={`${total} questions over the last ${daily.length} days, peak ${max} in a day`}
          onMouseLeave={() => setHover(null)}
        >
          <line x1="0" x2={width} y1={height - 0.5} y2={height - 0.5} stroke="rgb(var(--line))" />
          {daily.map((d, i) => {
            const h = (d.count / max) * plot;
            const x = i * slot + (slot - barWidth) / 2;
            return (
              <g key={d.date} onMouseEnter={() => setHover(i)}>
                {/* Full-height hit target, wider than the bar. */}
                <rect x={i * slot} y="0" width={slot} height={height} fill="transparent" />
                <path d={columnPath(x, height - h, barWidth, h)} fill={hover === i ? BAR_HOVER : BAR} />
              </g>
            );
          })}
        </svg>
        {active && (
          <div
            className={`pointer-events-none absolute -top-2 z-10 -translate-y-full whitespace-nowrap rounded-lg border border-line bg-raised px-2.5 py-1.5 text-xs shadow-lg ${tooltip.shift}`}
            style={{ left: `${((hover + tooltip.anchor) / daily.length) * 100}%` }}
          >
            <span className="text-muted">{shortDate(active.date)}</span>{" "}
            <span className="font-medium tabular-nums text-fg">{active.count}</span>
          </div>
        )}
      </div>
      <div className="mt-1.5 flex justify-between text-[11px] text-muted">
        <span>{shortDate(daily[0].date)}</span>
        <span>Today</span>
      </div>
      <details className="mt-2 text-xs text-muted">
        <summary className="cursor-pointer hover:text-fg">Show as table</summary>
        <table className="mt-2 w-full tabular-nums">
          <tbody>
            {daily
              .filter((d) => d.count)
              .map((d) => (
                <tr key={d.date} className="border-t border-line/60">
                  <td className="py-1">{shortDate(d.date)}</td>
                  <td className="py-1 text-right text-fg">{d.count}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}

function Panel({ title, hint, children }) {
  return (
    <section className="rounded-xl border border-line bg-surface/80 p-4">
      <h2 className="text-sm font-medium text-fg">{title}</h2>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
      <div className="mt-3">{children}</div>
    </section>
  );
}

const Empty = ({ children }) => <p className="text-sm text-muted">{children}</p>;

function Dashboard({ data }) {
  const rate = data.answered_rate === null ? "–" : `${Math.round(data.answered_rate * 100)}%`;
  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Tile label={`Questions, ${data.days} days`} value={data.total} hint={`${data.last_7_days} this week`} />
        <Tile label="Answered" value={rate} hint={`${data.outcomes.unanswered ?? 0} couldn't answer`} />
        <Tile
          label="Avg reply time"
          value={data.avg_latency_ms ? `${(data.avg_latency_ms / 1000).toFixed(1)}s` : "–"}
          hint="full answer, streamed"
        />
        <Tile label="Job matches" value={data.job_matches} hint="recruiter mode" />
      </div>

      <DailyChart daily={data.daily} />

      <div className="grid gap-4 md:grid-cols-2">
        <Panel title="Most asked" hint="Similar wording grouped together">
          {data.top_questions.length ? (
            <ol className="flex flex-col gap-1.5 text-sm">
              {data.top_questions.map((q) => (
                <li key={q.question} className="flex items-baseline gap-3">
                  <span className="min-w-0 flex-1 truncate text-fg/90" title={q.question}>
                    {q.question}
                  </span>
                  <span className="tabular-nums text-muted">{q.count}</span>
                </li>
              ))}
            </ol>
          ) : (
            <Empty>No questions yet.</Empty>
          )}
        </Panel>

        <Panel title="Couldn't answer" hint="Add these to persona.py or backend/knowledge/">
          {data.unanswered.length ? (
            <ul className="flex flex-col gap-1.5 text-sm">
              {data.unanswered.map((q) => (
                <li key={q.at + q.question} className="flex items-baseline gap-3">
                  <span className="min-w-0 flex-1 truncate text-fg/90" title={q.question}>
                    {q.question}
                  </span>
                  <span className="whitespace-nowrap text-xs text-muted">{relative(q.at)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <Empty>Nothing unanswered. Nice.</Empty>
          )}
        </Panel>
      </div>

      <Panel title="Tools used">
        {Object.keys(data.tools).length ? (
          <ul className="flex flex-wrap gap-2 text-sm">
            {Object.entries(data.tools).map(([name, count]) => (
              <li key={name} className="rounded-lg border border-line bg-raised px-2.5 py-1">
                <code className="text-fg/90">{name}</code>{" "}
                <span className="tabular-nums text-muted">{count}</span>
              </li>
            ))}
          </ul>
        ) : (
          <Empty>No tool calls yet.</Empty>
        )}
      </Panel>

      <p className="text-center text-xs text-muted">
        Questions are stored without IP addresses or cookies and deleted after {data.retention_days} days.
      </p>
    </div>
  );
}

export default function Insights() {
  const [token, setToken] = useState(readToken);
  const [draft, setDraft] = useState("");
  const [state, setState] = useState({ status: token ? "loading" : "locked" });

  useEffect(() => {
    if (!token) return;
    setState({ status: "loading" });
    fetchInsights(token)
      .then((data) => setState({ status: "ready", data }))
      .catch((err) => {
        saveToken("");
        setToken("");
        setState({ status: "locked", error: err.message });
      });
  }, [token]);

  function unlock(e) {
    e.preventDefault();
    const value = draft.trim();
    if (!value) return;
    saveToken(value);
    setDraft("");
    setToken(value);
  }

  function lock() {
    saveToken("");
    setToken("");
    setState({ status: "locked" });
  }

  return (
    <div className="h-full overflow-y-auto">
      <header className="border-b border-line/60 bg-ink/80 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-4xl items-center gap-3 px-4">
          <AuroraMark className="h-6 w-6" />
          <h1 className="flex-1 font-display text-lg font-semibold tracking-tight">Aurora insights</h1>
          {token && (
            <button
              type="button"
              onClick={lock}
              className="rounded-lg px-3 py-1.5 text-sm text-muted hover:bg-surface hover:text-fg"
            >
              Lock
            </button>
          )}
          <a href="/" className="rounded-lg border border-line px-3 py-1.5 text-sm text-fg/90 hover:border-aurora/40">
            Back to Aurora
          </a>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-6">
        {state.status === "locked" && (
          <form onSubmit={unlock} className="mx-auto mt-16 max-w-sm rounded-xl border border-line bg-surface p-5">
            <label htmlFor="insights-token" className="text-sm font-medium text-fg">
              Insights token
            </label>
            <p className="mt-1 text-xs text-muted">The value of INSIGHTS_TOKEN on the server.</p>
            <input
              id="insights-token"
              type="password"
              autoComplete="current-password"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              className="mt-3 w-full rounded-lg border border-line bg-raised px-3 py-2 text-base text-fg focus:border-aurora/50 focus:outline-none sm:text-sm"
            />
            {state.error && <p className="mt-2 text-sm text-danger">{state.error}</p>}
            <button
              type="submit"
              className="mt-3 w-full rounded-lg bg-aurora px-3 py-2 text-sm font-medium text-ink hover:bg-aurora/90"
            >
              Unlock
            </button>
          </form>
        )}
        {state.status === "loading" && <p className="text-sm text-muted">Loading…</p>}
        {state.status === "ready" && <Dashboard data={state.data} />}
      </main>
    </div>
  );
}
