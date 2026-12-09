# dear diary

> a cozy, empathetic web journal powered by Google Gemini, FastAPI, and custom agent tool calling.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3.5%20Flash-8E75C2.svg)](https://ai.google.dev/)
[![Google Cloud Run](https://img.shields.io/badge/Google%20Cloud-Run-4285F4.svg)](https://cloud.google.com/run)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## ✨ Overview

**dear diary** is an intimate, stationery-inspired digital journal where users write to **big sis**, a warm, honest, and protective older-sister AI companion. 

Users design a personalized envelope with hand-drawn crayon doodle guides, open it to chat in a cozy stationery card, receive grounded advice or compassionate listening support, and occasionally receive verified song (Spotify) or video (YouTube) recommendations tailored to their feelings. When finished, users seal their letter with a pressed flower, stamping an AI-generated second-person reflection into their private browser storage.

---

## 🎨 Core Features

- **Interactive Stationery Customizer:** Step-by-step envelope customization (5 color palettes, sender name & date, 4 wax seal emblems, 4 chibi character looks) guided by animated crayon doodle notes and arrows.
- **Physics-Inspired Envelope Animations:** Coordinated 4.8s opening and 3.8s closing sequences featuring 180° 3D envelope flips, wax seal cracks, flap opening, letter unfolding, and flower pressing.
- **Big Sis Agent Persona:**
  - Strictly lowercase tone and warm casual language.
  - Short, digestible responses (3–5 sentences) with zero clinical jargon.
  - **First-Turn Rule:** Acknowledges feelings and asks: *"do you want my honest advice, or do you just need to let it out?"* (no links on turn 1).
  - **Dynamic Mode Switching:** Seamlessly transitions between **Advice Mode** (honest perspective + 1 small step) and **Vent Mode** (pure supportive listening).
- **Genuine Function Calling with Pre-Execution Constraints:**
  - Gemini autonomously invokes `search_song` (Spotify Web API) or `search_video` (YouTube Data API v3).
  - Pre-execution gates enforce turn restrictions and a hard session ceiling (≤2 recommendations per session) before making external API calls.
  - Interactive song and video cards with album art and video thumbnails.
- **Two-Tier Hybrid Safety & Crisis Triage:**
  - **Tier 1 (Fast-Path Regex):** Detects direct self-harm or suicidal crisis patterns in 0ms at $0 API cost.
  - **Tier 2 (Contextual Structured LLM Evaluator):** Evaluates multi-turn context with Gemini Flash structured classification, distinguishing colloquial figures of speech (e.g. *"this exam is killing me"*) from genuine crisis expressions.
  - **Gentle Mode:** Confirmed crisis immediately displays unconditional warmth, suppresses recommendation tools, and attaches the **988 Suicide & Crisis Lifeline** help card.
- **Flower Pressing & Letter Sealing:**
  - Choose from 5 pressed flowers: hibiscus, lily, peony, lavender, and rose.
  - Backend `/api/seal` generates a warm 1–2 sentence second-person summary.
- **Privacy & Ephemeral Storage:**
  - Search queries are strictly sanitized into generic topic phrases (never raw diary entries).
  - No chat transcripts or diary logs are saved on the server or in cloud databases. Sealed summaries persist solely in browser `localStorage`.

---

## 🏗️ Architecture & Tech Stack

```
┌────────────────────────────────────────────────────────────────────────┐
│                          DEAR DIARY ARCHITECTURE                       │
├────────────────────────────────────────────────────────────────────────┤
│                                                                        │
│   Frontend (static/)                                                   │
│   ├── Vanilla HTML5 / CSS3 / JavaScript (No build step / frameworks)   │
│   ├── Responsive 480px Canvas (Gochi Hand & Patrick Hand Typography)   │
│   └── localStorage Persistence (dear-diary-letters & envelope)         │
│                                                                        │
│                               ▲                                        │
│                               │ HTTP (JSON API)                        │
│                               ▼                                        │
│                                                                        │
│   FastAPI Backend (app/)                                               │
│   ├── app/main.py      → Endpoints: /health, /api/chat, /api/seal      │
│   ├── app/safety.py    → Two-Tier Fast-Path Regex & Contextual LLM     │
│   ├── app/agent.py     → Big Sis Reasoning & Gemini Function Loop      │
│   ├── app/llm.py       → Unified Google GenAI Client with Fallbacks    │
│   └── app/tools/       → Spotify OAuth2 (songs.py) & YouTube v3 API    │
│                                                                        │
│                               ▲                                        │
│                               │ Google Cloud / External APIs           │
│                               ▼                                        │
│                                                                        │
│   Cloud Infrastructure & Third-Party Services                          │
│   ├── Google Gemini API (gemini-3.5-flash / gemini-3.5-flash-lite)     │
│   ├── Google Cloud Run (us-west1 / cloud-nguyen-evelynng)              │
│   ├── Google Secret Manager (GEMINI, SPOTIFY, YOUTUBE keys)            │
│   ├── Spotify Web API & YouTube Data API v3                            │
│   └── Antigravity Skill (.agent/skills/deploy-to-cloud-run)            │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 📁 Repository Structure

```text
dear-diary/
├── .agent/
│   └── skills/
│       └── deploy-to-cloud-run/
│           └── SKILL.md             # Custom Antigravity Cloud Run deployment skill
├── app/
│   ├── __init__.py
│   ├── agent.py                     # Big Sis prompt, pre-exec gates, & function calling
│   ├── llm.py                       # Unified Google GenAI client & model fallback chain
│   ├── main.py                      # FastAPI app, Pydantic schemas, & route handlers
│   ├── safety.py                    # Fast-path regex & structured crisis triage
│   └── tools/
│       ├── __init__.py
│       ├── songs.py                 # Spotify client-credentials search & token caching
│       └── videos.py                # YouTube Data API v3 snippet search
├── design/
│   └── prototype.html               # Visual design source of truth & SVG assets
├── docs/
│   ├── IMPLEMENTATION_PLAN.md       # Phased technical execution plan
│   └── REQUIREMENTS_INTERVIEW.md    # Architecture and design requirements summary
├── static/
│   ├── app.js                       # Frontend state machine & API communication
│   ├── index.html                   # HTML structure & accessible markup
│   └── style.css                    # Design tokens, CSS variables, & keyframe timelines
├── tests/
│   ├── test_agent.py                # Agent prompt & recommendation constraint tests
│   ├── test_api.py                  # FastAPI endpoint integration tests
│   ├── test_e2e.py                  # End-to-end multi-turn journaling journey tests
│   ├── test_safety.py               # Crisis regex, LLM safety, & failure distinction tests
│   └── test_tools.py                # Mocked Spotify and YouTube tool unit tests
├── .dockerignore                    # Build exclusion rules
├── .env.example                     # Environment template (no secrets committed)
├── .gitignore                       # Git exclusion rules
├── Dockerfile                       # Python 3.11-slim container with dynamic $PORT binding
├── LICENSE                          # MIT License
├── PRODUCT_SPEC.md                  # Comprehensive product specification
└── requirements.txt                 # Application Python dependencies
```

---

## 🚀 Quickstart & Local Setup

### 1. Prerequisites
- Python 3.11+
- Virtual environment tool (`venv`)
- API credentials for:
  - Google Gemini API (`GEMINI_API_KEY`)
  - Spotify Developer Dashboard (`SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`)
  - Google Cloud YouTube Data API v3 (`YOUTUBE_API_KEY`)

### 2. Installation

```bash
# Clone the repository
git clone https://github.com/minomeow12/dear-diary.git
cd dear-diary

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration

Copy `.env.example` to `.env` and fill in your API credentials:

```bash
cp .env.example .env
```

```env
GEMINI_API_KEY=your_gemini_api_key_here
SPOTIFY_CLIENT_ID=your_spotify_client_id_here
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret_here
YOUTUBE_API_KEY=your_youtube_api_key_here
PORT=8080
```

### 4. Running the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

Open [http://localhost:8080](http://localhost:8080) in your browser.

---

## 🧪 Running Automated Tests

The test suite covers unit tests, mocked external API integrations, safety triage edge cases, and full multi-turn end-to-end sessions:

```bash
pytest -v
```

All 18 automated tests validate:
- **`test_safety.py`:** Fast-path regex triggers, colloquial vent safety (`"this exam is killing me"`), indirect crisis detection, and evaluator failure isolation (`SafetyResult`).
- **`test_tools.py`:** Spotify OAuth2 token caching, empty search resilience, YouTube snippet parsing, and 403 quota error containment.
- **`test_agent.py`:** First-turn question rule, pre-execution recommendation caps (≤2 recs), and dynamic mode switching.
- **`test_api.py`:** FastAPI endpoint contracts (`/health`, `/api/chat`, `/api/seal`).
- **`test_e2e.py`:** Complete user session lifecycle from envelope opening to letter sealing.

---

## 🐳 Docker & Cloud Run Deployment

### Local Container Build & Test

```bash
# Build Docker image
docker build -t dear-diary:local .

# Run container locally
docker run --rm -d -p 8080:8080 -e PORT=8080 --name dear-diary-test dear-diary:local

# Health check verification
curl -f http://localhost:8080/health

# Stop test container
docker stop dear-diary-test
```

### Deploying to Google Cloud Run

Deploy directly using Google Cloud SDK with secrets injected from Google Secret Manager:

```bash
gcloud run deploy dear-diary \
  --project cloud-nguyen-evelynng \
  --source . \
  --region us-west1 \
  --allow-unauthenticated \
  --set-secrets GEMINI_API_KEY=gemini-api-key:latest,SPOTIFY_CLIENT_ID=spotify-client-id:latest,SPOTIFY_CLIENT_SECRET=spotify-client-secret:latest,YOUTUBE_API_KEY=youtube-api-key:latest
```

Alternatively, use the custom Antigravity skill located at `.agent/skills/deploy-to-cloud-run/SKILL.md` to autonomously validate, test, and release the application.

---

## 🔒 Security & Privacy

- **No Server-Side Logging:** User diary entries and conversation turns are processed in memory and never logged to stdout or saved in persistent server databases.
- **Sanitized Search Queries:** Only generic keyword phrases are sent to Spotify and YouTube.
- **Least-Privilege Container:** The Dockerfile creates and executes under a non-root `appuser` security context.
- **Secret Manager Injection:** Credentials are injected as runtime environment variables and never committed to source control.

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
