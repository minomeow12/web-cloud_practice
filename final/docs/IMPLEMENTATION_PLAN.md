# Implementation Plan — Dear Diary Web Application

**Target Environment:** Local macOS / Google Cloud Run (`cloud-nguyen-evelynng`, `us-west1`)  
**Status:** Phase 1 Completed (Pending Approval for Phase 2)  

---

## Phase 1: Environment Setup & Project Configuration (Completed)
1. **Dependency & Exclusion Configuration:**
   - Created `.gitignore` and `.dockerignore` ensuring `.env`, `.env.*`, `__pycache__`, virtualenv directories, and `.DS_Store` are strictly excluded.
   - Created `.env.example` with empty template keys (`GEMINI_API_KEY`, `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `YOUTUBE_API_KEY`, `PORT`).
   - Created `requirements.txt` with `fastapi`, `uvicorn[standard]`, `google-genai`, `httpx`, `pydantic`, `python-dotenv`, `pytest`, `pytest-asyncio`.
2. **Specification & Skill Updates:**
   - Updated `.agent/skills/deploy-to-cloud-run/SKILL.md` and `PRODUCT_SPEC.md` to explicitly reference `--project cloud-nguyen-evelynng`, pre-execution tool constraints, genuine function calling with tool feedback loop, hybrid contextual safety architecture with structured output, and privacy/query sanitization.
   - Created `design/prototype.html` as the source of truth for visual layout, SVG assets, and animation curves.

---

## Phase 2: Backend Architecture & Core Services (`app/`)
1. **`app/llm.py` — Unified LLM Client:**
   - Single abstraction layer for Google Gemini API (`google-genai`).
   - Manages API initialization, structured JSON schema handling, and fallback error containment without logging sensitive content.
2. **`app/safety.py` — Hybrid Contextual Crisis Evaluation:**
   - Heuristic fast-path regex for immediate high-confidence crisis pattern detection ($0 token cost, 0ms latency).
   - Contextual Gemini Flash crisis check for non-obvious turns using structured classification output.
   - Evaluates multi-turn context to prevent false positives (e.g. *"this exam is killing me"*) and catch indirect crisis expressions.
   - Explicitly distinguishes evaluator failure (timeout, network error) from confirmed crisis risk; disables recommendations and fails safe to Gentle Mode with 988 support card.
3. **`app/tools/songs.py` — Spotify Integration:**
   - Spotify Web API client credentials authentication with in-memory bearer token caching and automatic expiration refresh.
   - Implements `search_song(title, artist)` returning `{title, artist, url, art}` or `null` on failure.
   - Enforces generic topic queries (never sends raw diary text).
4. **`app/tools/videos.py` — YouTube Integration:**
   - YouTube Data API v3 query builder with `search.list`.
   - Implements `search_video(query)` returning `{title, channel, video_id, thumbnail}` or `null` on failure.
   - Enforces generic topic queries.
5. **`app/agent.py` — Big Sis Agent Engine:**
   - System prompt with Big Sis persona (warm older sister, strictly lowercase, 3–5 sentences, no clinical terms).
   - Enforces pre-execution constraints (turn count, ≤2 recommendations per session, gentle mode) **before** executing tools.
   - Genuine Gemini function calling loop: Gemini autonomously decides whether to invoke `search_song` or `search_video` (or neither), executes the verified search, feeds tool results back into Gemini, and produces the final structured JSON response (`message`, `mood`, `support_mode`).
6. **`app/main.py` — FastAPI Application & Endpoints:**
   - `GET /health` → `{"status": "ok"}`
   - `POST /api/chat` → Handles safety check, agent tool loop, rec limit enforcement, and JSON response.
   - `POST /api/seal` → Generates 1–2 sentence second-person summary of the conversation.
   - Static file mounting: serves `static/` at `/`.

---

## Phase 3: Frontend Implementation (`static/`)
1. **`static/index.html`:**
   - Clean HTML structure derived directly from `design/prototype.html`.
   - Accessible markup, safe-area padding for mobile viewports, meta tags for viewport scaling.
2. **`static/style.css`:**
   - CSS design tokens (`:root` light and dark mode colors, Patrick Hand and Gochi Hand typography).
   - Geometric coordinate styling for the 480px responsive canvas.
   - CSS transition and keyframe animations (envelope flip, seal crack, letter unfold, flower drop).
3. **`static/app.js`:**
   - State machine managing 6 diary states (Design → Opening → Chat → Closing → Pick a Flower → Sealed).
   - Live backend API integration (`/api/chat` and `/api/seal`) with typing animation and error bubble handling.
   - `localStorage` management for `dear-diary-letters` and `dear-diary-envelope`.
   - Smooth fallback to client-side summaries if `/api/seal` encounters network latency.

---

## Phase 4: Automated Testing Suite (`tests/`)
1. **`tests/test_safety.py`:**
   - Unit tests for regex crisis detection.
   - Mocked LLM safety tests (verifying self-harm flags vs. non-crisis venting like *"this exam is killing me"* and indirect crisis expressions).
   - Evaluator failure distinction and fail-safe fallback tests.
2. **`tests/test_tools.py`:**
   - Unit tests for Spotify token caching, query parsing, and network error resilience.
   - Unit tests for YouTube query construction, empty results, and quota error handling.
   - Query sanitization / privacy verification tests.
3. **`tests/test_agent.py`:**
   - Agent behavior tests: first-turn question rule, pre-execution recommendation limit enforcement (≤2 recs), genuine function calling feedback loop, and lowercase validation.
4. **`tests/test_api.py`:**
   - Integration tests for FastAPI endpoints: `/health`, `/api/chat`, and `/api/seal`.

---

## Phase 5: Containerization & Local Verification
1. **`Dockerfile`:**
   - Multi-stage or lightweight Python 3.11-slim container.
   - Dynamic port binding: `CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}`.
2. **Local Container Smoke Test:**
   - Build container: `docker build -t dear-diary:local .`
   - Run container locally with test port mapping.
   - Verify health check: `curl -f http://localhost:8080/health`.

---

## Phase 6: Cloud Run Deployment & Verification (Antigravity Skill)
1. **Pre-flight Checks:**
   - Verify GCP project ID: `cloud-nguyen-evelynng`.
   - Confirm Cloud Run API and Secret Manager API are enabled.
   - Verify secrets exist in Secret Manager (`gemini-api-key`, `spotify-client-id`, `spotify-client-secret`, `youtube-api-key`).
   - Verify Cloud Run service account has `roles/secretmanager.secretAccessor`.
2. **User Approval Gate:**
   - Present final pre-deployment checklist and request explicit approval.
3. **Cloud Run Deployment:**
   ```bash
   gcloud run deploy dear-diary \
     --project cloud-nguyen-evelynng \
     --source . \
     --region us-west1 \
     --allow-unauthenticated \
     --set-secrets GEMINI_API_KEY=gemini-api-key:latest,SPOTIFY_CLIENT_ID=spotify-client-id:latest,SPOTIFY_CLIENT_SECRET=spotify-client-secret:latest,YOUTUBE_API_KEY=youtube-api-key:latest
   ```
4. **Post-Deployment Verification:**
   - Verify live service URL `/health`.
   - Verify live `/api/chat` interaction.
   - Report final deployment URL and preserve execution trace.
