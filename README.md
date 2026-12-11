<p align="center">
  <img src=".github/assets/banner.png" alt="Aurora — Parsa Meshkini's AI assistant" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/ci.yml"><img src="https://github.com/Parsa-Meshkini/aurora-agent/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license" /></a>
  <img src="https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/django-5.2-092E20?logo=django&logoColor=white" alt="Django 5.2" />
  <img src="https://img.shields.io/badge/react-18-61DAFB?logo=react&logoColor=black" alt="React 18" />
</p>

<p align="center">
  <b><a href="https://aurora.parsameshkini.com">aurora.parsameshkini.com</a></b>
</p>

Aurora is the AI assistant on Parsa Meshkini's website. Visitors can ask about
his background, skills and work, or chat about tech in general. Replies come
from **Google Gemini**, grounded in a short profile
([`backend/chat/persona.py`](backend/chat/persona.py)) so it doesn't invent
facts about him.

## Highlights

- **Live aurora sky.** A canvas-rendered northern-lights backdrop (curtains, rays,
  stars, horizon) at ~30 fps, paused in background tabs and static for
  `prefers-reduced-motion`.
- **Conversational.** Multi-turn context, suggested questions, Markdown replies,
  clear error and rate-limit states with Retry.
- **Production-hardened.** Layered rate limits, a site-wide daily cap on model
  calls, strict security headers, and a locked-down container (see
  [Production safeguards](#production-safeguards)).
- **Accessible.** Keyboard navigation, visible focus, `aria-live` replies,
  16px inputs to avoid iOS zoom.

## Architecture

```mermaid
flowchart LR
    U[Browser] -->|HTTPS| N[nginx<br/>TLS + edge rate limits]
    N --> G[gunicorn + Django<br/>Docker container]
    G -->|static UI| W[WhiteNoise<br/>built React app]
    G -->|/api/ask/| A[Chat view<br/>validation, throttles,<br/>daily budget]
    A -->|google-genai| M[(Google Gemini)]
```

One Docker image serves both the API and the built frontend from the same
origin, so there is no CORS to configure in production.

| Part | Tech |
| --- | --- |
| Frontend | React 18, Vite, Tailwind CSS, react-markdown |
| Backend | Django 5.2, Django REST Framework, `google-genai` |
| Serving | gunicorn, WhiteNoise, nginx, Docker Compose |
| Quality | GitHub Actions CI, ruff, Django test suite, Dependabot |

## Project structure

```text
aurora-agent/
├── backend/
│   ├── aurora_backend/      # settings, URLs, WSGI
│   └── chat/
│       ├── persona.py       # what Aurora knows about Parsa (edit me)
│       ├── views.py         # /api/ask/ and /api/health/
│       ├── middleware.py    # security headers (CSP, etc.)
│       └── tests.py
├── frontend/
│   ├── public/              # icons, manifest, social preview image
│   └── src/
│       ├── App.jsx
│       ├── components/      # AuroraSky, Composer, Message, EmptyState, AuroraMark
│       └── lib/api.js
├── deploy/nginx/            # reverse-proxy config for aurora.parsameshkini.com
├── Dockerfile               # multi-stage: build UI, then Python runtime
└── docker-compose.yml
```

## API

`POST /api/ask/`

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
| 200 | `{ "reply": "..." }` | Success |
| 400 | `{ "error": "invalid_request" }` | Empty or oversized message |
| 429 | `{ "detail": "..." }` + `Retry-After` | Per-IP rate limit |
| 502 | `{ "error": "upstream_error" }` | Gemini call failed |
| 503 | `{ "error": "busy" \| "unavailable" }` | Daily cap reached, Gemini quota, or not configured |

`GET /api/health/` returns `{ "status": "ok", "model_configured": true }`.

## Running locally

```bash
# Backend (Python 3.12+)
cd backend
cp .env.example .env          # add your GEMINI_API_KEY
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py runserver

# Frontend (Node 20+), in another terminal. Proxies /api to :8000
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

Or run the production image: `docker compose up --build`, then open
http://127.0.0.1:8020.

### Checks

```bash
cd backend && ruff check . && ruff format --check . && python manage.py test chat
cd frontend && npm run build
```

## Production safeguards

| Layer | Protection |
| --- | --- |
| nginx | 30 req/min per IP on `/api/ask/`, 10 req/s site-wide, 20 connections per IP, 64 KB body cap, slow-client timeouts |
| Django | 10 msg/min and 200/day per IP; site-wide cap of 1,500 Gemini calls/day; 2,000-char messages; history trimmed to 12 turns / 12k chars |
| Gemini | 30 s timeout; quota errors shown as "busy"; persona refuses to leak its prompt or speak for Parsa |
| Headers | CSP, HSTS, `X-Frame-Options: DENY`, COOP, Permissions-Policy, `no-store` on API responses |
| Container | Non-root user, read-only filesystem, all capabilities dropped, 512 MB / 1 CPU limits, rotated logs, healthcheck + auto-restart |

All limits are adjustable through environment variables (see
[`backend/.env.example`](backend/.env.example)).

## Deployment

1. DNS: an `A` record for `aurora` pointing at the server.
2. On the server, clone the repo and create `backend/.env` from the production
   block in `backend/.env.example`.
3. `docker compose up -d --build` (listens on `127.0.0.1:8020`).
4. Install [`deploy/nginx/aurora.parsameshkini.com.conf`](deploy/nginx/aurora.parsameshkini.com.conf),
   then `certbot --nginx -d aurora.parsameshkini.com`.

Updates: `git pull && docker compose up -d --build`.

## Contributing & security

See [CONTRIBUTING.md](CONTRIBUTING.md). Please report vulnerabilities privately
as described in [SECURITY.md](SECURITY.md).

## Contact

- Website: https://www.parsameshkini.com
- Email: parsa@parsameshkini.com
- LinkedIn: https://linkedin.com/in/parsameshkini

## License

[MIT](LICENSE) © Parsa Meshkini
