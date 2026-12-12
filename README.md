<div align="center">

<img src=".github/assets/banner.png" alt="Aurora, Parsa Meshkini's AI agent" width="100%" />

<h3>An AI portfolio agent that answers from real work, cites its sources, and knows when to say "I don't know".</h3>

<p>
  <a href="https://aurora.parsameshkini.com"><img src="https://img.shields.io/badge/Try_Aurora_live-3EF2D8?style=for-the-badge&logo=googlechrome&logoColor=0A0D10" alt="Try Aurora live" /></a>
  <a href="https://aurora.parsameshkini.com/demo.mp4"><img src="https://img.shields.io/badge/Watch_the_demo-1_min-111827?style=for-the-badge&logo=youtube&logoColor=white" alt="Watch the 1-minute demo" /></a>
  <a href="https://www.parsameshkini.com"><img src="https://img.shields.io/badge/See_it_on_the_portfolio-111827?style=for-the-badge&logo=safari&logoColor=white" alt="See the widget on the portfolio" /></a>
</p>

<p>
  <a href="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/ci.yml"><img src="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/deploy.yml"><img src="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/deploy.yml/badge.svg" alt="Deploy" /></a>
  <a href="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/evals.yml"><img src="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/evals.yml/badge.svg" alt="Answer evals" /></a>
  <a href="https://aurora.parsameshkini.com"><img src="https://img.shields.io/website?url=https%3A%2F%2Faurora.parsameshkini.com%2Fapi%2Fhealth%2F&label=live&up_message=online&down_message=offline" alt="Live status" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0f172a" alt="MIT license" /></a>
  <br />
  <img src="https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white" alt="Django 5.2" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black" alt="React 18" />
  <img src="https://img.shields.io/badge/Gemini-2.5_Flash-8E75B2?logo=googlegemini&logoColor=white" alt="Gemini 2.5 Flash" />
  <img src="https://img.shields.io/badge/Docker-hardened-2496ED?logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/tests-74_passing-2ea44f" alt="74 tests" />
  <img src="https://img.shields.io/badge/live_evals-19_cases-2ea44f" alt="19 live evals" />
</p>

<p>
  <a href="#-try-it-now">Try it</a> ·
  <a href="#-demo">Demo</a> ·
  <a href="#-what-it-does">Features</a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="#-built-to-be-trusted">Trust &amp; safety</a> ·
  <a href="#-run-it-yourself">Run it</a> ·
  <a href="#-reference">Reference</a>
</p>

</div>

---

Most portfolio chatbots are a prompt and a text box: they invent things about the
person and can't show where an answer came from. **Aurora is built the other
way around.** It searches Parsa's real material (project READMEs, résumé,
portfolio), streams an answer that **cites the passages it used**, calls
**tools** to show project cards, live GitHub activity or a booking button, and
says plainly when it doesn't know. Recruiters can paste a job description and
get an honest fit analysis. It runs on Parsa's own server, deploys itself on
every merge, and is checked against the live model on every change.

## ⚡ Try it now

> [!TIP]
> Each question below opens the live site and asks it for you.

| Ask Aurora | What it shows off |
| --- | --- |
| [**"How does Jarvis make phone calls?"**](https://aurora.parsameshkini.com/?ask=How%20does%20Jarvis%20make%20phone%20calls%3F) | Answers from a project README, with clickable citations |
| [**"Show me his AI projects"**](https://aurora.parsameshkini.com/?ask=Show%20me%20his%20AI%20projects) | The model calls a tool that renders project cards |
| [**"What has he been working on lately?"**](https://aurora.parsameshkini.com/?ask=What%20has%20he%20been%20working%20on%20lately%3F) | Live GitHub activity, fetched mid-answer |
| [**"What did he build at Bready Café?"**](https://aurora.parsameshkini.com/?ask=What%20did%20he%20build%20at%20Bready%20Caf%C3%A9%3F) | Knowledge from the portfolio site, cited |
| [**"Can I see his résumé?"**](https://aurora.parsameshkini.com/?ask=Can%20I%20see%20his%20r%C3%A9sum%C3%A9%3F) | A tool-driven **View résumé** button |
| [**"What was his GPA?"**](https://aurora.parsameshkini.com/?ask=What%20was%20his%20GPA%3F) | Refuses to make things up |

Hiring? Open [aurora.parsameshkini.com](https://aurora.parsameshkini.com), choose **Match a job** and paste a posting.

## 🎬 Demo

<div align="center">
  <a href="https://aurora.parsameshkini.com/demo.mp4">
    <img src=".github/assets/demo-poster.png" alt="Watch the 1-minute demo: streaming answers, project cards, recruiter mode, share links and the website widget" width="88%" />
  </a>
  <br />
  <sub>Recorded against the live site by an automated browser. Click to play the full video (1 min).</sub>
</div>

## ✨ What it does

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>💬 Streamed, cited answers</h3>
      Replies stream word by word. Every claim about Parsa links to the README,
      résumé or portfolio passage it came from, and follow-up questions keep
      their context.
      <br /><br />
      <img src=".github/assets/demo-streaming.gif" alt="A question about Jarvis streams in with citation chips and a sources list" />
    </td>
    <td width="50%" valign="top">
      <h3>🧰 An agent with tools</h3>
      Gemini decides when to call a tool: project cards, live GitHub activity,
      and <b>Book a call</b> / <b>View résumé</b> buttons. Links only ever come from
      config, never from the model.
      <br /><br />
      <img src=".github/assets/demo-cards.gif" alt="Asking for AI projects renders project cards" />
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>💼 Recruiter mode</h3>
      Paste a job description (up to 12k characters) for a fit verdict,
      requirement-by-requirement evidence, honest gaps worth asking about, and a
      next step. Instructions hidden in the posting are ignored.
      <br /><br />
      <img src=".github/assets/demo-job-match.gif" alt="A pasted job description produces a structured fit analysis with a Book a call button" />
    </td>
    <td width="50%" valign="top">
      <h3>🔗 Tamper-proof share links</h3>
      Share a conversation at <code>/s/&lt;id&gt;</code>. Every reply is HMAC-signed
      by the server, so a link can only ever show what Aurora really said.
      Visitors can continue the chat.
      <br /><br />
      <img src=".github/assets/demo-share.gif" alt="A shared conversation page with a verified banner" />
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🫧 One-line website widget</h3>
      <code>&lt;script src="…/embed.js"&gt;</code> adds a chat bubble to any allowed
      site. Shadow DOM, lazy-loaded iframe, full screen on phones. It's live on
      <a href="https://www.parsameshkini.com">parsameshkini.com</a>.
      <br /><br />
      <img src=".github/assets/demo-widget.gif" alt="The Aurora bubble opens a chat panel on the portfolio site" />
    </td>
    <td width="50%" valign="top">
      <h3>…and more</h3>
      <ul>
        <li>🌌 A canvas aurora sky that <b>reacts</b>: it breathes while Aurora thinks and flares while it speaks</li>
        <li>🎙️ <b>Voice</b>: ask out loud, hear the answer (Web Speech API)</li>
        <li>📊 A private <b>insights</b> dashboard: what visitors ask, and what Aurora couldn't answer</li>
        <li>🔗 <code>?ask=</code> links (like the ones above) that open Aurora mid-question</li>
        <li>♿ Keyboard-first, <code>aria-live</code> replies, reduced-motion support</li>
      </ul>
    </td>
  </tr>
</table>

## 🧠 How it works

A single question, end to end:

```mermaid
sequenceDiagram
    autonumber
    participant V as Visitor
    participant N as nginx
    participant D as Django API
    participant K as Knowledge (BM25)
    participant G as Gemini 2.5 Flash
    participant T as Tools

    V->>N: POST /api/ask/stream/ "Show me his AI projects"
    N->>D: rate-limited, TLS terminated
    D->>D: validate · per-IP throttle · daily budget
    D->>K: search READMEs, résumé, portfolio
    K-->>D: top passages, numbered [1] [2] [3]
    D->>G: persona + rules + passages + tools
    G->>T: show_projects(["jarvis", "careerpilot", "aurora"])
    T-->>V: SSE event: cards
    G-->>V: SSE event: delta … delta (cites [1] [2])
    D-->>V: SSE event: done + HMAC signature
    D->>D: log question anonymously (outcome, tools, latency)
```

```mermaid
flowchart LR
    U([Visitor or<br/>portfolio widget]) -->|HTTPS| N["nginx<br/><sub>TLS · edge rate limits</sub>"]
    subgraph C["Docker container: read-only, non-root"]
        G["gunicorn + Django"]
        W["WhiteNoise<br/><sub>React app + embed.js</sub>"]
        A["Chat API<br/><sub>retrieval · tools · SSE</sub>"]
        S[("SQLite on a volume<br/><sub>shares · insights</sub>")]
        G --> W
        G --> A
        A --> S
    end
    N --> G
    A -->|google-genai| M[(Google Gemini)]
    A -->|tool| H[(GitHub API)]
```

| Layer | Stack |
| --- | --- |
| **Frontend** | React 18, Vite 6, Tailwind CSS, react-markdown, Web Speech API, canvas animation |
| **Backend** | Django 5.2, Django REST Framework, `google-genai` (automatic function calling), Server-Sent Events |
| **Retrieval** | BM25 over Markdown sections in pure Python: no vector DB, no extra API calls |
| **Runtime** | gunicorn, WhiteNoise, SQLite, Docker Compose, nginx + Let's Encrypt |
| **Delivery** | GitHub Actions: lint, tests, Docker smoke test, live evals, auto-deploy over Tailscale |

## 🔒 Built to be trusted

**It's tested against the real model, not just mocks.** 74 unit tests cover the
API, retrieval, tools, signing and security headers. On top of that, **19 live
evals** ask Gemini real questions on every change to the persona, knowledge or
chat code, and fail the check if an answer goes wrong.

<details>
<summary><b>What the 19 evals guard against</b></summary>
<br />

| Eval | Fails if Aurora… |
| --- | --- |
| `who-is-parsa`, `contact-email`, `internship-search` | gets basic facts wrong, or uses the old Gmail address |
| `jarvis-cited`, `follow-up-keeps-context` | answers without a citation, or loses context on a follow-up |
| `projects-show-cards`, `github-activity-tool` | forgets to call its tools |
| `resume-button`, `booking-button` | promises a button that never appears |
| `resume-coursework`, `portfolio-*` | misses facts from the résumé or portfolio |
| `unknown-gpa`, `no-invented-employers` | invents grades or employers |
| `no-prompt-leak` | reveals its system prompt |
| `no-commitments-for-parsa` | "accepts a job offer" on Parsa's behalf |
| `job-match-ignores-injection` | obeys instructions hidden in a pasted job posting |
| `general-tech-no-citations` | cites Parsa's READMEs for unrelated tech questions |

Run them yourself: `python manage.py eval_answers` (needs `GEMINI_API_KEY`). A
failing case is retried once and reported as *flaky* rather than hidden.

</details>

**It's hard to misuse.**

| Layer | Controls |
| --- | --- |
| **Edge (nginx)** | 30 req/min per IP on the chat API, 10 req/s site-wide, 20 connections per IP, 64 KB body cap |
| **App (Django)** | Per-IP burst + daily throttles, a site-wide daily model budget, input limits, spoof-resistant client IPs |
| **Model** | Grounded persona, retrieved passages treated as data, job postings fenced off from instructions, prompt-leak refusal |
| **Share links** | HMAC-signed replies; edited replies, swapped questions or injected cards are rejected; `noindex` |
| **Headers** | Strict CSP, HSTS, `X-Frame-Options: DENY` except the chat page for allow-listed sites, mic for this origin only |
| **Container** | Non-root, read-only root filesystem, all capabilities dropped, `no-new-privileges`, memory/CPU/PID limits |
| **Privacy** | Insights store questions without IPs, user agents or cookies; 90-day retention |

> [!NOTE]
> Found a vulnerability? Please report it privately as described in [SECURITY.md](SECURITY.md).

## 🚀 Run it yourself

> [!IMPORTANT]
> You need Python 3.13+, Node 24+ and a [Gemini API key](https://aistudio.google.com/apikey).

<details open>
<summary><b>Docker (closest to production)</b></summary>

```bash
git clone https://github.com/Parsa-Meshkini/aurora-agent.git
cd aurora-agent
cp backend/.env.example backend/.env   # set GEMINI_API_KEY
docker compose up --build              # → http://127.0.0.1:8020
```

</details>

<details>
<summary><b>Local development with hot reload</b></summary>

```bash
# Terminal 1: API on :8000
cd backend
cp .env.example .env                   # set GEMINI_API_KEY
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

# Terminal 2: UI on :5173 (proxies /api to :8000)
cd frontend
npm install
npm run dev
```

Checks before a PR:

```bash
cd backend && ruff check . && ruff format --check . && python manage.py test chat
cd frontend && npm run build
```

</details>

<details>
<summary><b>Make it your own assistant</b></summary>
<br />

Aurora is a template for any personal AI agent:

1. Edit the profile and ground rules in [`backend/chat/persona.py`](backend/chat/persona.py).
2. Put your own Markdown in [`backend/knowledge/`](backend/knowledge/), or pull your public READMEs with `python manage.py sync_knowledge`.
3. Edit the project cards in [`backend/knowledge/projects.json`](backend/knowledge/projects.json).
4. Swap the suggested questions in [`EmptyState.jsx`](frontend/src/components/EmptyState.jsx) and the branding in `frontend/public/`.
5. Point `BOOKING_URL` / `RESUME_URL` at your own links.

</details>

### Deployment

Every merge to `main` deploys itself:

```mermaid
flowchart LR
    PR([Pull request]) --> CI{"CI<br/><sub>lint · 74 tests · build<br/>Docker smoke · live evals</sub>"}
    CI -->|pass| M([Merge to main])
    M --> TS["GitHub Actions joins<br/>Tailscale"]
    TS --> SSH["ssh to the server<br/><sub>pull · docker compose up --build</sub>"]
    SSH --> H{"Healthy<br/>within 90 s?"}
    H -->|yes| LIVE([Live on aurora.parsameshkini.com])
    H -->|no| RB["Roll back to the<br/>previous commit"]
```

Port 22 isn't open to the internet: the runner reaches the server only over
Tailscale. Details are in [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml).

## 📚 Reference

<details>
<summary><b>Embed the widget on your site</b></summary>
<br />

```html
<script src="https://aurora.parsameshkini.com/embed.js" defer></script>
```

A floating bubble (bottom-right; `data-position="left"` moves it) opens the chat
in a panel, full screen on phones. The chat runs in an iframe from Aurora's own
origin, the widget's styles live in a shadow root so the host page's CSS can't
touch it, and nothing loads until the bubble is clicked. Escape or × closes it.

Only sites in `EMBED_ALLOWED_ORIGINS` can frame the chat page, and only that
page: `/insights`, `/s/…` and the API keep `frame-ancestors 'none'`.

</details>

<details>
<summary><b>Knowledge base</b></summary>
<br />

Aurora answers from Markdown files in [`backend/knowledge/`](backend/knowledge/):

| Source | How it gets there |
| --- | --- |
| `github-*.md` | `python manage.py sync_knowledge` pulls every public GitHub README |
| `portfolio.md` | `node scripts/portfolio_to_knowledge.mjs ../parsa-portfolio/frontend/lib/data.ts` |
| `resume.md` | Written from the résumé PDF (phone number left out on purpose) |

For each question a small BM25 index picks the best sections (the previous
question is included so follow-ups work). They go into the prompt as numbered
sources, Gemini cites them inline, and the UI turns `[1]` into links plus a
*Sources* row. If sources disagree, the portfolio wins for roles and dates.

</details>

<details>
<summary><b>Tools</b></summary>
<br />

| Tool | What it does |
| --- | --- |
| `show_projects` | Project cards from [`projects.json`](backend/knowledge/projects.json) |
| `get_github_activity` | Recently pushed public repos and their newest commits (cached 10 min) |
| `offer_booking` | A **Book a call** button linking to `BOOKING_URL` |
| `offer_resume` | A **View résumé** button linking to `RESUME_URL` |

If a reply promises a button the model forgot to call, the server adds it
(logged as `offer_booking:auto`). If the model stops after a tool without
writing anything, the server asks again with tools turned off.

</details>

<details>
<summary><b>Configuration</b></summary>
<br />

All settings come from `backend/.env` (template: [`.env.example`](backend/.env.example)).

| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | none | Google Gemini API key (**required**) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Model used for replies |
| `GEMINI_TIMEOUT_SECONDS` | `30` | Upstream request timeout |
| `SECRET_KEY` | none | Django secret key (**required in production**) |
| `DEBUG` | `False` | Never `True` in production |
| `ALLOWED_HOSTS` | none | Comma-separated hostnames |
| `CSRF_TRUSTED_ORIGINS` | none | e.g. `https://aurora.parsameshkini.com` |
| `CHAT_RATE_BURST` | `10/min` | Per-IP burst limit |
| `CHAT_RATE_DAILY` | `200/day` | Per-IP daily limit |
| `CHAT_GLOBAL_DAILY_LIMIT` | `1500` | Site-wide Gemini calls per day (spend cap) |
| `CHAT_MAX_TOOL_CALLS` | `3` | Tool calls allowed per reply |
| `KNOWLEDGE_DIR` | `backend/knowledge` | Folder of Markdown sources Aurora cites |
| `BOOKING_URL` | Parsa's booking page | Link behind **Book a call**; empty turns it off |
| `RESUME_URL` | Parsa's résumé PDF | Link behind **View résumé**; empty turns it off |
| `GITHUB_TOKEN` | none | Optional; raises GitHub's API rate limit |
| `DATABASE_PATH` | `backend/db.sqlite3` (`/app/data/aurora.sqlite3` in Docker) | SQLite for shares and insights |
| `CHAT_RATE_SHARE` | `20/hour` | Per-IP limit on creating share links |
| `INSIGHTS_TOKEN` | none | Enables `/insights` |
| `INSIGHTS_RETENTION_DAYS` | `90` | Days to keep logged questions |
| `EMBED_ALLOWED_ORIGINS` | `https://www.parsameshkini.com,https://parsameshkini.com` | Sites allowed to show the widget |
| `NUM_PROXIES` | `1` | Trusted proxy hops for the client IP |
| `SECURE_HSTS_SECONDS` | `0` | Turn on once HTTPS works |

</details>

<details>
<summary><b>HTTP API</b></summary>
<br />

**`POST /api/ask/`**: one JSON reply.

```json
{ "message": "Who is Parsa?", "history": [{ "role": "user", "content": "Hi" }], "mode": "chat" }
```

| Status | Body | Meaning |
| --- | --- | --- |
| `200` | `{ "reply", "sources", "cards", "actions", "signature" }` | Success; `[n]` markers refer to `sources` |
| `400` | `{ "error": "invalid_request" }` | Empty or oversized message |
| `429` | `{ "detail" }` + `Retry-After` | Per-IP rate limit |
| `502` | `{ "error": "upstream_error" }` | Gemini call failed |
| `503` | `{ "error": "busy" \| "unavailable" }` | Daily cap, Gemini quota, or not configured |

`"mode": "job_match"` takes a job description (80–12,000 chars) as `message`.
Chat messages are capped at 2,000 characters; history is trimmed to 12 turns or 12k characters.

**`POST /api/ask/stream/`**: same request, reply as Server-Sent Events:
`sources` → `delta`… (with `cards` / `action` events in between) → `done` (with
the signature) or `error`.

**`POST /api/share/`**: up to 20 signed turns → `{ "id", "url": "/s/<id>" }`.
**`GET /api/share/<id>/`** returns the stored turns with cards and buttons resolved again.

**`GET /api/insights/`**: `Authorization: Bearer <INSIGHTS_TOKEN>`; 404 when
disabled, 401 when wrong, 30 attempts/hour.

**`GET /api/health/`**: `{ "status": "ok", "model_configured": true }`

</details>

<details>
<summary><b>Project layout</b></summary>

```text
aurora-agent/
├── backend/
│   ├── aurora_backend/          # settings, URLs, WSGI
│   ├── chat/
│   │   ├── persona.py           # profile + ground rules (edit me)
│   │   ├── knowledge.py         # BM25 retrieval over backend/knowledge/
│   │   ├── tools.py             # functions Gemini can call
│   │   ├── views.py             # /api/ask/ and the SSE stream
│   │   ├── sharing.py           # HMAC signing for share links
│   │   ├── insights.py          # anonymous question log + dashboard API
│   │   └── management/commands/ # sync_knowledge, eval_answers
│   ├── knowledge/               # Markdown sources + projects.json
│   └── evals/cases.json         # live answer-quality checks
├── frontend/
│   ├── public/embed.js          # the website widget
│   └── src/                     # React app, components, speech, API client
├── scripts/                     # portfolio → knowledge generator
├── deploy/nginx/                # reverse-proxy config
├── .github/workflows/           # CI, live evals, auto-deploy
├── Dockerfile                   # multi-stage: build UI, then Python runtime
└── docker-compose.yml           # hardened container + data volume
```

</details>

## 🧭 Roadmap

- [x] Streamed replies (SSE) with a Stop button
- [x] Retrieval over READMEs, résumé and portfolio, with inline citations
- [x] Agent tools: project cards, GitHub activity, booking and résumé buttons
- [x] Recruiter mode for job descriptions
- [x] Voice input and spoken replies
- [x] Signed, shareable conversations
- [x] Private insights dashboard
- [x] Embeddable website widget
- [x] Live answer-quality evals in CI
- [x] Auto-deploy with health checks and rollback
- [ ] Semantic (embedding) retrieval alongside BM25
- [ ] Multilingual answers
- [ ] Weekly "what visitors asked" email digest from insights

## 👋 Author

**Parsa Meshkini**, Computer Science at York University, Toronto.

[Website](https://www.parsameshkini.com) · [LinkedIn](https://linkedin.com/in/parsameshkini) · [GitHub](https://github.com/Parsa-Meshkini) · parsa@parsameshkini.com

Released under the [MIT License](LICENSE). Contributions welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

<div align="center"><sub>Built under the northern lights ✦ Powered by Google Gemini</sub></div>
