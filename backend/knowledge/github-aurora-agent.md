---
title: Aurora Agent
url: https://github.com/Parsa-Meshkini/aurora-agent
---

> Aurora: Parsa Meshkini's AI assistant. Django + React chat grounded in a personal profile, powered by Google Gemini, with a live aurora UI and production-grade rate limiting.

An AI portfolio assistant that answers questions about Parsa Meshkini: grounded, rate-limited and self-hosted.

  Live demo ·
  Quick start ·
  Architecture ·
  API ·
  Roadmap

  
  
  
  
  
  
  
  
  
  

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

  

  
    
    
  
  
    Multi-turn chat with Markdown replies
    Responsive on mobile
  

## Features

| | |
| --- | --- |
| 🌌 **Live aurora sky** | A canvas-rendered northern-lights scene (curtains, rays, stars, horizon) at ~30 fps. It pauses in background tabs and stays still for `prefers-reduced-motion`. |
| 💬 **Natural conversation** | Multi-turn context, suggested starter questions, GitHub-flavoured Markdown replies, and clear error and rate-limit states with one-click retry. |
| 🎯 **Grounded answers** | A single editable persona file defines what Aurora knows. It won't reveal its instructions or speak on Parsa's behalf. |
| 🛡️ **Production-hardened** | Rate limits at nginx and in Django, a site-wide daily cap on Gemini calls, a strict CSP and HSTS, and a non-root, read-only container. |
| ♿ **Accessible** | Keyboard-first navigation, visible focus rings, `aria-live` replies, and 16px inputs so iOS doesn't zoom. |
| 📦 **One-image deploy** | The React build is served by Django and WhiteNoise from the same origin, so there's no CORS and only one container to run. |

## Architecture

```mermaid
flowchart LR
    U([Visitor]) -->|HTTPS| N["nginxTLS · edge rate limits"]
    subgraph C["Docker container (read-only, non-root)"]
        G["gunicorn + Django"]
        W["WhiteNoisebuilt React app"]
        A["/api/ask/validate · throttle · budget"]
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

Project layout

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
| `200` | `{ "reply": "..." }` | Success |
| `400` | `{ "error": "invalid_request" }` | Empty or oversized message |
| `429` | `{ "detail": "..." }` + `Retry-After` | Per-IP rate limit hit |
| `502` | `{ "error": "upstream_error" }` | Gemini call failed |
| `503` | `{ "error": "busy" \| "unavailable" }` | Daily cap reached, Gemini quota hit, or not configured |

Limits: messages up to 2,000 characters, with history trimmed to the latest 12 turns or 12k characters.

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
| **Headers** | CSP, HSTS, `X-Frame-Options: DENY`, COOP, Permissions-Policy, `Cache-Control: no-store` on API responses |
| **Container** | Non-root UID, read-only root filesystem, all Linux capabilities dropped, `no-new-privileges`, 512 MB / 1 CPU / 128 PID limits, rotated logs, healthcheck with auto-restart |

Found a vulnerability? Please report it privately as described in [SECURITY.md](SECURITY.md).

## Deployment

Self-host behind nginx with Let's Encrypt

1. **DNS:** add an `A` record for your subdomain that points at the server.
2. **Configure:** clone the repo on the server, then create `backend/.env` from the production block in `.env.example`.
3. **Run:** `docker compose up -d --build`. The app listens on `127.0.0.1:8020` only.
4. **Proxy and TLS:** install [`deploy/nginx/aurora.parsameshkini.com.conf`](deploy/nginx/aurora.parsameshkini.com.conf), then run
   `sudo certbot --nginx -d aurora.parsameshkini.com`.

**Update:** `git pull && docker compose up -d --build`

## Development

```bash
# Backend: lint, format and tests
cd backend && ruff check . && ruff format --check . && python manage.py test chat

# Frontend: production build
cd frontend && npm run build
```

Every pull request runs the same checks in CI, plus `manage.py check --deploy` and a Docker build with a smoke test.
`main` is protected: changes land through a pull request with green CI and linear history.
See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow.

## Roadmap

- [ ] Stream replies token by token (SSE)
- [ ] Retrieval over real project docs and the résumé, with source citations
- [ ] Tool use: live GitHub activity, project cards, "book a call"
- [ ] Conversation sharing links and transcript export
- [ ] Privacy-friendly analytics on the questions visitors ask most
- [ ] Voice input and spoken replies
- [ ] Embeddable `` widget for the main portfolio site

## Author

**Parsa Meshkini**
[Website](https://www.parsameshkini.com) · [LinkedIn](https://linkedin.com/in/parsameshkini) · [GitHub](https://github.com/Parsa-Meshkini) · parsa@parsameshkini.com

## License

Released under the [MIT License](LICENSE).

Built under the northern lights ✦ Powered by Google Gemini
