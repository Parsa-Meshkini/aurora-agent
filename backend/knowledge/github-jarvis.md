---
title: Jarvis
url: https://github.com/Parsa-Meshkini/Jarvis
---

> Autonomous AI agent that takes natural language commands, searches real businesses via Google Maps, calls them using Twilio + ElevenLabs AI voice, checks your Google Calendar, and books appointments — all hands-free. Built with FastAPI, GPT-4o-mini, React, PostgreSQL, Redis, and Docker.

# Jarvis — Autonomous AI Assistant

> Your personal AI that actually does things. Jarvis understands your request, finds the best options, calls businesses on your behalf, and books appointments — all from a single command.

---

## What Jarvis Can Do

- **AI Planning** — Breaks down your request into a step-by-step execution plan using GPT-4o-mini
- **Real Location Search** — Finds actual businesses near you using Google Maps in real time
- **Voice Calling** — Calls businesses on your behalf and holds a natural two-way conversation
- **Calendar Aware** — Checks your real Google Calendar before booking anything
- **Memory** — Remembers your name, location, and preferences between sessions
- **Task History** — Every task is saved to a database so you can review what Jarvis did

### Example

```
You: "Book me a haircut tomorrow afternoon"

Jarvis:
  ✓ Found 52 Barbershop nearby ⭐ 4.6
  ✓ Checked calendar — free tomorrow afternoon
  ✓ Called salon and negotiated a 2pm slot
  ✓ Added to Google Calendar
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI + Python 3.11 |
| AI Planning | OpenAI GPT-4o-mini |
| Voice AI | OpenAI GPT-4o-mini + ElevenLabs |
| Location Search | Google Maps Places API |
| Calendar | Google Calendar API |
| Voice Calls | Twilio + ElevenLabs |
| Database | PostgreSQL + SQLAlchemy async |
| Task Queue | ARQ (Redis-backed) |
| Tunnel | ngrok |
| Frontend | React + Vite + Tailwind CSS |
| Auth | JWT + Google OAuth |
| Containerization | Docker Compose |

---

## Project Structure

---

## Prerequisites

- Docker Desktop
- ngrok account (free) — [dashboard.ngrok.com](https://dashboard.ngrok.com)
- OpenAI API key — [platform.openai.com](https://platform.openai.com)
- Google Cloud project with Maps + Calendar APIs enabled
- Twilio account (for real phone calls)
- ElevenLabs account (for AI voice)

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/Parsa-Meshkini/Jarvis.git
cd Jarvis
```

### 2. Create your `.env` file

```bash
cp .env.example .env
```

Fill in all values:

### 3. Start everything

```bash
docker compose up --build -d
```

This starts: PostgreSQL, Redis, API, Worker, Frontend, and ngrok.

### 4. Update Twilio webhook

After Docker starts, run this to automatically point Twilio at your current ngrok URL:

```bash
python3 scripts/update_twilio_webhook.py
```

### 5. Open the app

Visit [http://localhost:3000](http://localhost:3000)

---

## Running Locally (without Docker)

```bash
# Terminal 1 — API
python run.py

# Terminal 2 — Background worker
PYTHONPATH=. arq app.workers.agent_worker.WorkerSettings

# Terminal 3 — Frontend
cd frontend && npm run dev

# Terminal 4 — ngrok
ngrok http 8000
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/command` | Submit a task to Jarvis |
| GET | `/tasks` | List recent tasks |
| GET | `/tasks/{id}` | Get task details |
| POST | `/memory` | Save a user preference |
| GET | `/memory` | Get all preferences |
| DELETE | `/memory/{key}` | Delete a preference |
| POST | `/auth/register` | Create account |
| POST | `/auth/login` | Sign in |
| GET | `/auth/google` | Google OAuth sign-in |
| GET | `/voice/active` | List active voice calls |
| GET | `/voice/status/{sid}` | Get call transcript |

---

## How It Works

### Booking Flow

1. **Search** — Finds businesses near the user using Google Maps
2. **Calendar check** — Verifies the user is free at the requested time
3. **Call** — Jarvis calls the business using Twilio, speaks using ElevenLabs, listens with Twilio STT, thinks with OpenAI
4. **Calendar add** — Adds the confirmed booking to Google Calendar

---

## Voice System

When Jarvis makes a call:

- **Outbound**: Twilio dials the business
- **Speech synthesis**: ElevenLabs generates natural-sounding voice
- **Speech recognition**: Twilio STT transcribes what the business says
- **AI response**: OpenAI decides what to say next
- **Webhook**: `/voice/booking-respond` handles each turn of the conversation

The live conversation transcript appears in the Voice tab of the dashboard in real time.

---

## Dashboard Features

- **Command bar** — Type any request in natural language
- **Task tab** — See the full execution plan and results with step-by-step breakdown
- **Voice tab** — Live transcript of active phone calls
- **Memory tab** — View and edit saved preferences (name, location, preferred time)
- **History sidebar** — Browse all past tasks

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ | Powers all AI planning and voice conversation |
| `GOOGLE_MAPS_API_KEY` | ✅ | Business search |
| `GOOGLE_CALENDAR_CREDENTIALS` | Optional | Real calendar integration (JSON) |
| `TWILIO_ACCOUNT_SID` | Optional | Real phone calls |
| `TWILIO_AUTH_TOKEN` | Optional | Twilio auth |
| `ELEVENLABS_API_KEY` | Optional | AI voice (falls back to Polly) |
| `NGROK_AUTHTOKEN` | ✅ | Public webhook URL for Twilio |
| `GOOGLE_CLIENT_ID` | Optional | Google Sign-In |
| `GOOGLE_CLIENT_SECRET` | Optional | Google Sign-In |

Without Twilio credentials, call steps are simulated. Without ElevenLabs, Twilio's Polly neural voice is used.

---

## Built With

- [FastAPI](https://fastapi.tiangolo.com/)
- [OpenAI](https://platform.openai.com/)
- [Twilio](https://www.twilio.com/)
- [ElevenLabs](https://elevenlabs.io/)
- [Google Maps Platform](https://developers.google.com/maps)
- [Google Calendar API](https://developers.google.com/calendar)
- [React](https://react.dev/) + [Vite](https://vitejs.dev/) + [Tailwind CSS](https://tailwindcss.com/)
- [PostgreSQL](https://www.postgresql.org/)
- [Redis](https://redis.io/)
- [Docker](https://www.docker.com/)
- [ngrok](https://ngrok.com/)

---

## License

MIT
