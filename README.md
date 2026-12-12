<div align="center">

<img src=".github/assets/banner.png" alt="Aurora, Parsa Meshkini's AI assistant" width="100%" />

<h3>An AI portfolio assistant that answers questions about Parsa Meshkini: grounded, rate-limited and self-hosted.</h3>

<p>
  <a href="https://aurora.parsameshkini.com"><strong>Live demo</strong></a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#api-reference">API</a> ·
  <a href="#roadmap">Roadmap</a>
</p>

<p>
  <a href="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/ci.yml"><img src="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/ci.yml/badge.svg" alt="CI status" /></a>
  <a href="https://aurora.parsameshkini.com"><img src="https://img.shields.io/website?url=https%3A%2F%2Faurora.parsameshkini.com%2Fapi%2Fhealth%2F&label=live&up_message=online&down_message=offline" alt="Live status" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0f172a" alt="MIT license" /></a>
  <br />
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white" alt="Python 3.13" />
  <img src="https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white" alt="Django 5.2" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black" alt="React 18" />
  <img src="https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white" alt="Vite 6" />
  <img src="https://img.shields.io/badge/Gemini-2.5_Flash-8E75B2?logo=googlegemini&logoColor=white" alt="Gemini 2.5 Flash" />
  <img src="https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white" alt="Docker" />
</p>

</div>

---

## Overview

**Aurora** is the conversational front door to [parsameshkini.com](https://www.parsameshkini.com).
Recruiters, collaborators and curious visitors can ask about Parsa's background,
skills and projects, or just talk tech, and get answers in a few seconds.

Answers come from **Google Gemini**, grounded in a curated profile
([`persona.py`](backend/chat/persona.py)). Aurora sticks to what is in that
profile, and when it doesn't know something it points people to Parsa directly
rather than making something up.

It runs as a production service: one hardened Docker image behind nginx and TLS,
with layered rate limits and a daily spend cap on model calls.

<div align="center">
  <img src=".github/assets/screenshot-home.png" alt="Aurora welcome screen with suggested questions over an animated northern-lights sky" width="100%" />
</div>

<table>
  <tr>
    <td width="68%"><img src=".github/assets/screenshot-chat.png" alt="A conversation showing a Markdown reply about Parsa's tech stack" /></td>
    <td width="32%"><img src=".github/assets/screenshot-mobile.png" alt="Aurora on a phone-sized screen" /></td>
  </tr>
  <tr>
    <td align="center"><sub>Multi-turn chat with Markdown replies</sub></td>
    <td align="center"><sub>Responsive on mobile</sub></td>
  </tr>
</table>

## Features

| | |
| --- | --- |
| 🌌 **Live aurora sky** | A canvas-rendered northern-lights scene (curtains, rays, stars, horizon) at ~30 fps. It reacts to the chat, breathing while Aurora thinks and flaring while a reply streams in. It pauses in background tabs and stays still for `prefers-reduced-motion`. |
| 💬 **Natural conversation** | Replies stream in word by word (with a Stop button), multi-turn context, suggested starter questions, GitHub-flavoured Markdown replies, and clear error and rate-limit states with one-click retry. |
| 🎯 **Grounded, cited answers** | Aurora searches a knowledge base built from Parsa's project READMEs and cites what it used, with clickable source chips. A persona file sets the ground rules: no invented facts, no leaked instructions, never speaking on Parsa's behalf. |
| 💼 **Recruiter mode** | Paste a job description and get a fit verdict, requirement-by-requirement evidence from Parsa's projects (cited), honest gaps worth asking about, and a next step. |
| 🎙️ **Voice** | Ask out loud with the mic button; spoken questions get spoken answers, and any reply has a **Listen** button. Runs entirely in the browser (Web Speech API). |
| 🔗 **Shareable chats** | One click publishes the conversation at `/s/<id>`. Every reply is HMAC-signed by the server, so a share link can only ever show what Aurora really said. Visitors can continue a shared chat. |
| 📊 **Private insights** | A token-protected `/insights` dashboard: questions per day, most-asked questions, and the ones Aurora couldn't answer (so you know what to add). Anonymous: no IPs or cookies, 90-day retention. |
| 🫧 **Embeddable widget** | One `<script>` tag adds a floating Aurora bubble to any allowed site; the chat opens in a panel (full-screen on phones). |
| 🧰 **Agent tools** | Gemini can call tools mid-answer: show project cards, check Parsa's live GitHub activity, and offer **Book a call** / **View résumé** buttons. |
| 🛡️ **Production-hardened** | Rate limits at nginx and in Django, a site-wide daily cap on Gemini calls, a strict CSP and HSTS, and a non-root, read-only container. |
| ♿ **Accessible** | Keyboard-first navigation, visible focus rings, `aria-live` replies, and 16px inputs so iOS doesn't zoom. |
| 🧪 **Answer evals** | A suite of real questions checked against the live model on every persona or knowledge change: facts, citations, tool use, and refusing to leak the prompt or invent experience. |
| 📦 **One-image deploy** | The React build is served by Django and WhiteNoise from the same origin, so there's no CORS and only one container to run. |

## Architecture

```mermaid
flowchart LR
    U([Visitor]) -->|HTTPS| N["nginx<br/><sub>TLS · edge rate limits</sub>"]
    subgraph C["Docker container (read-only, non-root)"]
        G["gunicorn + Django"]
        W["WhiteNoise<br/><sub>built React app</sub>"]
        A["/api/ask/<br/><sub>validate · throttle · budget</sub>"]
        G --> W
        G --> A
    end
    N --> G
    A -->|google-genai| M[(Google Gemini)]
```

| Layer | Stack |
| --- | --- |
| **Frontend** | React 18, Vite 6, Tailwind CSS, react-markdown + remark-gfm |
| **Backend** | Django 5.2, Django REST Framework, `google-genai` SDK |
| **Runtime** | gunicorn, WhiteNoise, Docker Compose, nginx + Let's Encrypt |
| **Quality** | GitHub Actions (lint, `check --deploy`, tests, Docker smoke test), ruff |

<details>
<summary><b>Project layout</b></summary>

```text
aurora-agent/
├── backend/
│   ├── aurora_backend/        # settings, URLs, WSGI
│   └── chat/
│       ├── persona.py         # profile + ground rules (edit me)
│       ├── knowledge.py       # BM25 search over backend/knowledge/
│       ├── tools.py           # functions Gemini can call (cards, GitHub, buttons)
│       ├── views.py           # /api/ask/ and /api/health/
│       ├── middleware.py      # security headers (CSP etc.)
│       └── tests.py
├── backend/knowledge/         # sources Aurora searches and cites (Markdown)
├── frontend/
│   ├── public/                # icons, manifest, social preview
│   └── src/
│       ├── App.jsx
│       ├── components/        # AuroraSky, Composer, Message, EmptyState, AuroraMark
│       └── lib/api.js
├── deploy/nginx/              # reverse-proxy config
├── Dockerfile                 # multi-stage: build UI, then Python runtime
└── docker-compose.yml
```

</details>

## Quick start

**Prerequisites:** Python 3.13+, Node 24+, and a [Gemini API key](https://aistudio.google.com/apikey).

### Option A: Docker (closest to production)

```bash
git clone https://github.com/Parsa-Meshkini/aurora-agent.git
cd aurora-agent
cp backend/.env.example backend/.env   # set GEMINI_API_KEY
docker compose up --build              # → http://127.0.0.1:8020
```

### Option B: Local development with hot reload

```bash
# Terminal 1: API on :8000
cd backend
cp .env.example .env                   # set GEMINI_API_KEY
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver

# Terminal 2: UI on :5173 (proxies /api to :8000)
cd frontend
npm install
npm run dev
```

### Make it yours

Aurora is a template for any personal AI assistant. To point it at someone else,
edit [`backend/chat/persona.py`](backend/chat/persona.py), then swap the
suggested questions in [`EmptyState.jsx`](frontend/src/components/EmptyState.jsx)
and the branding in `frontend/public/`.

## Embed on your site

```html
<script src="https://aurora.parsameshkini.com/embed.js" defer></script>
```

This adds a floating aurora bubble (bottom-right; `data-position="left"` moves it)
that opens the chat in a panel, or full screen on phones. The chat runs in an
iframe from Aurora's own origin, the widget's styles live in a shadow root so
the host page's CSS can't touch it, and nothing loads until the bubble is
clicked. Escape or × closes it.

Only the sites listed in `EMBED_ALLOWED_ORIGINS` can frame the chat page, and
only the chat page (`/`): `/insights`, `/s/…` and the API keep
`frame-ancestors 'none'` and `X-Frame-Options: DENY`.

## Knowledge base

Aurora answers questions about Parsa's work from Markdown files in
[`backend/knowledge/`](backend/knowledge/). For each question:

1. A small BM25 index (pure Python, no extra services or API calls) finds the
   most relevant sections. The previous question is included, so follow-ups like
   *"what does it use for calls?"* still find the right project.
2. Those passages are added to the system prompt as numbered sources.
3. Gemini cites them inline (`[1]`), and the UI turns each citation into a link
   and lists the sources it used under the reply.

```bash
python manage.py sync_knowledge          # refresh from every public GitHub README
python manage.py sync_knowledge Jarvis   # or just one repo
```

To add a résumé, project write-ups or anything else, drop a Markdown file in the
folder with a `title`/`url` header. See [its README](backend/knowledge/README.md).

## Tools

Aurora uses Gemini's automatic function calling, so the model decides when a
tool helps and the backend runs it mid-reply (at most `CHAT_MAX_TOOL_CALLS` per
reply). Anything a tool puts on screen streams to the browser as its own event.

| Tool | What it does |
| --- | --- |
| `show_projects` | Renders project cards (summary, stack, code and demo links) from [`knowledge/projects.json`](backend/knowledge/projects.json) |
| `get_github_activity` | Recently pushed public repos and their newest commits, cached for 10 minutes |
| `offer_booking` | A **Book a call** button linking to `BOOKING_URL` |
| `offer_resume` | A **View résumé** button linking to `RESUME_URL` |

If a reply says a booking or résumé button is "below" but the model never called
the tool, the server adds the button anyway (logged as `offer_booking:auto`), so
a promised button always appears.

Links only ever come from configuration or `projects.json`, so a prompt can't
make Aurora show an arbitrary URL.

## Configuration

All settings come from environment variables in `backend/.env`. See [`.env.example`](backend/.env.example) for a template.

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
| `KNOWLEDGE_DIR` | `backend/knowledge` | Folder of Markdown sources Aurora cites |
| `BOOKING_URL` | Parsa's Google Calendar booking page | Link behind the **Book a call** button; empty string turns it off |
| `RESUME_URL` | `parsameshkini.com/ParsaMeshkiniResume.pdf` | Link behind the **View résumé** button; empty string turns it off |
| `GITHUB_TOKEN` | none | Optional; raises GitHub's API rate limit for activity lookups |
| `CHAT_MAX_TOOL_CALLS` | `3` | Tool calls allowed per reply |
| `DATABASE_PATH` | `backend/db.sqlite3` (`/app/data/aurora.sqlite3` in Docker) | SQLite file for shared chats |
| `CHAT_RATE_SHARE` | `20/hour` | Per-IP limit on creating share links |
| `INSIGHTS_TOKEN` | none | Enables `/insights`; generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `INSIGHTS_RETENTION_DAYS` | `90` | Days to keep logged questions |
| `EMBED_ALLOWED_ORIGINS` | `https://www.parsameshkini.com,https://parsameshkini.com` | Sites allowed to show the embed widget |
| `NUM_PROXIES` | `1` | Trusted proxy hops used to resolve the client IP |
| `SECURE_HSTS_SECONDS` | `0` | Turn on only once HTTPS works |

## API reference

### `POST /api/ask/`

```json
{
  "message": "Who is Parsa?",
  "history": [
    { "role": "user", "content": "Hi" },
    { "role": "assistant", "content": "Hello! I'm Aurora." }
  ]
}
```

| Status | Body | Meaning |
| --- | --- | --- |
| `200` | `{ "reply", "sources", "cards", "actions" }` | Success; `[n]` markers in the reply refer to `sources` |
| `400` | `{ "error": "invalid_request" }` | Empty or oversized message |
| `429` | `{ "detail": "..." }` + `Retry-After` | Per-IP rate limit hit |
| `502` | `{ "error": "upstream_error" }` | Gemini call failed |
| `503` | `{ "error": "busy" \| "unavailable" }` | Daily cap reached, Gemini quota hit, or not configured |

Send `"mode": "job_match"` with a pasted job description (80 to 12,000 characters)
as `message` for recruiter mode. The posting is fenced as data in the prompt, so
instructions hidden inside it are ignored.

Limits: chat messages up to 2,000 characters, with history trimmed to the latest 12 turns or 12k characters.

### `POST /api/ask/stream/`

Same request body and limits as `/api/ask/`, but the reply arrives as
[Server-Sent Events](https://developer.mozilla.org/docs/Web/API/Server-sent_events)
so the UI can render it word by word:

```text
event: sources
data: {"sources": [{"id": 1, "title": "Jarvis", "url": "https://github.com/..."}]}

event: delta
data: {"text": "Parsa studies Computer "}

event: delta
data: {"text": "Science at York University."}

event: done
data: {}
```

Tools add `cards` (`{"cards": [...]}`) and `action` (`{"kind", "label", "url"}`)
events between deltas. Validation, rate-limit and budget errors still come back as JSON with the status
codes above. A failure partway through a reply arrives as an `error` event with
`{"error": "...", "detail": "..."}`.

### `POST /api/share/` and `GET /api/share/<id>/`

Every finished reply carries a `signature` (HMAC over the question, reply,
sources, cards and buttons). `POST /api/share/` takes up to 20 signed turns
(`{ "turns": [{ "question", "kind", "reply", "sources", "cards", "actions", "signature" }] }`),
rejects any turn whose signature doesn't match, and returns `{ "id", "url": "/s/<id>" }`.
Card and button links are resolved again when a share is opened, never stored
from the client. Share pages and responses send `X-Robots-Tag: noindex`.

### `GET /api/insights/`

Requires `Authorization: Bearer <INSIGHTS_TOKEN>` (404 when the token isn't
configured, 401 when it's wrong, 30 attempts per hour). Returns 30-day totals,
answer rate, average reply time, questions per day, the most-asked questions
(similar wording grouped), recent questions Aurora couldn't answer, and tool usage.
Each question is logged with its outcome (`answered`, `unanswered`, `error`,
`stopped`) but no IP address, user agent or cookie.

### `GET /api/health/`

```json
{ "status": "ok", "model_configured": true }
```

## Security

Defense in depth, from the edge to the container:

| Layer | Controls |
| --- | --- |
| **nginx** | 30 req/min per IP on `/api/ask/`, 10 req/s site-wide, 20 connections per IP, 64 KB body cap, slow-client timeouts |
| **Django** | Per-IP burst and daily throttles, a global daily model budget, input size limits, history trimming, spoof-resistant client IP resolution |
| **Model** | 30 s timeout, quota errors shown to users as "busy", and a persona that refuses prompt-extraction attempts |
| **Headers** | CSP, HSTS, `X-Frame-Options: DENY` (the chat page is frameable only by `EMBED_ALLOWED_ORIGINS`), COOP, Permissions-Policy (microphone for this origin only, for voice), `Cache-Control: no-store` on API responses |
| **Container** | Non-root UID, read-only root filesystem (only the `aurora-data` volume is writable), all Linux capabilities dropped, `no-new-privileges`, 512 MB / 1 CPU / 128 PID limits, rotated logs, healthcheck with auto-restart |

Found a vulnerability? Please report it privately as described in [SECURITY.md](SECURITY.md).

## Deployment

<details>
<summary><b>Self-host behind nginx with Let's Encrypt</b></summary>

1. **DNS:** add an `A` record for your subdomain that points at the server.
2. **Configure:** clone the repo on the server, then create `backend/.env` from the production block in `.env.example`.
3. **Run:** `docker compose up -d --build`. The app listens on `127.0.0.1:8020` only.
4. **Proxy and TLS:** install [`deploy/nginx/aurora.parsameshkini.com.conf`](deploy/nginx/aurora.parsameshkini.com.conf), then run
   `sudo certbot --nginx -d aurora.parsameshkini.com`.

**Update:** `git pull && docker compose up -d --build`

Shared chats live in the `aurora-data` Docker volume, and migrations run when
the container starts. Back it up with
`docker run --rm -v aurora-agent_aurora-data:/data -v "$PWD":/out alpine cp /data/aurora.sqlite3 /out/`.

</details>

## Development

```bash
# Backend: lint, format and tests
cd backend && ruff check . && ruff format --check . && python manage.py test chat

# Frontend: production build
cd frontend && npm run build
```

### Answer evals

Unit tests mock the model; evals don't. [`backend/evals/cases.json`](backend/evals/cases.json)
holds real questions with expectations (`must_include`, `must_not_match`,
`expect_citation`, `expect_tools`, `expect_unanswered`, ...):

```bash
cd backend
python manage.py eval_answers                    # needs GEMINI_API_KEY
python manage.py eval_answers --case unknown-gpa --verbose
```

Each case goes through `/api/ask/` like a real visitor (retrieval, tools,
persona rules). A failure is retried once and reported as flaky if the retry
passes. Nothing is kept in the database. The **Answer evals** workflow runs them
on pull requests that touch `backend/chat/`, `backend/knowledge/` or
`backend/evals/` (it needs a `GEMINI_API_KEY` repository secret and skips
without one), and writes a pass/fail table to the job summary.

Every pull request runs the same checks in CI, plus `manage.py check --deploy` and a Docker build with a smoke test.
`main` is protected: changes land through a pull request with green CI and linear history.
See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow.

## Roadmap

- [x] Stream replies token by token (SSE)
- [x] Retrieval over real project docs, with source citations
- [x] Tool use: live GitHub activity, project cards, "book a call", résumé
- [x] Conversation sharing links
- [x] Privacy-friendly analytics on the questions visitors ask most
- [x] Voice input and spoken replies
- [x] Embeddable `<script>` widget for the main portfolio site
- [x] Answer-quality evals against the live model

## Author

**Parsa Meshkini**
[Website](https://www.parsameshkini.com) · [LinkedIn](https://linkedin.com/in/parsameshkini) · [GitHub](https://github.com/Parsa-Meshkini) · parsa@parsameshkini.com

## License

Released under the [MIT License](LICENSE).

<div align="center"><sub>Built under the northern lights ✦ Powered by Google Gemini</sub></div>
