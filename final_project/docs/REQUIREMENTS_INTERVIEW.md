# Requirements Interview Summary — Dear Diary

**Date:** December 3, 2026  
**Architect:** Senior Software Architect (Antigravity)  
**Stakeholder / Lead Developer:** Evelyn Ng  
**Status:** Approved & Finalized  

---

## 1. Product Vision & Visual Design
- **Concept:** A cozy, empathetic web journal where users design an envelope, open it to chat with **Big Sis** (a warm older-sister AI who validates feelings and gives grounded advice or listening support), and seal the letter with a pressed flower saved to local browser storage.
- **Visual Design Source of Truth:** `design/prototype.html` provides the exact inline SVG assets (chibi avatar looks 1–4, Big Sis avatar, wax seal emblems, lace flap trim, crayon doodle arrows, and 5 flower SVGs: hibiscus, lily, peony, lavender, rose), color tokens, typography (Patrick Hand & Gochi Hand), and CSS cubic-bezier animation timelines.
- **Strict Lowercase Rule:** All UI copy, brand labels ("dear diary", "big sis"), inputs, and agent dialogue must be displayed and returned strictly in lowercase.

---

## 2. Safety & Crisis Intervention Architecture (Option C: Hybrid Fast-Path with Context & Reliable Structured Classification)
- **Evaluation Pipeline:**
  1. **Instant Heuristic Check (Regex):** Obvious crisis signals (e.g. self-harm, suicidal ideation) immediately trigger Gentle Mode without making an LLM call, ensuring $0 API cost and zero latency.
  2. **Contextual LLM Crisis Evaluator (`app/safety.py`):** For non-obvious turns, a structured classification prompt evaluates relevant conversation context (detecting indirect crisis expressions while avoiding false positives on colloquial vents like *"this exam is killing me"*).
  3. **Evaluator Failure vs Crisis Distinction:** Evaluator failure (timeout, network error, rate limit) is explicitly distinguished from confirmed crisis risk; tool recommendations are disabled, and the system fails safe to Gentle Mode.
- **Gentle Mode Behavior:**
  - Big Sis responds warmly and empathetically without fixing or lecturing.
  - No tools (Spotify/YouTube) are called.
  - The 988 Crisis Lifeline help card is attached to the bubble.
  - The conversation remains open and supportive.
- **Privacy & Logging:** Never log diary content, user messages, or credentials.

---

## 3. Tool Calling & External APIs (Genuine Gemini Function Calling with Pre-Execution Constraints)
- **Genuine Function Calling:** Gemini autonomously decides whether to invoke `search_song` or `search_video` (or respond with no tool). Tool results are fed back into Gemini before it produces its final conversational reply.
- **Pre-execution Constraints:** Recommendation limits (≤2 recs per session), first-turn restrictions (no recs on first reply), and gentle-mode restrictions are enforced **before** invoking external tool APIs.
- **Privacy in Queries:** Only generic, non-identifying search queries (e.g. topic keywords) are sent to Spotify and YouTube—never raw diary text.
- **Spotify Tool (`search_song`):** Uses Spotify Web API Client Credentials flow with in-memory token caching and automatic expiration renewal.
- **YouTube Tool (`search_video`):** Queries YouTube Data API v3 (`search.list`).
- **Failure / Quota Behavior:** If external APIs return errors, quotas are exceeded, or credentials are missing, tools return `null` and Big Sis gracefully replies without a sticker bubble—the application never crashes.
- **Early Verification:** API connectivity and secret presence are verified early without presenting mocked data as live integrations.

---

## 4. Agent Decision-Making & Output Structure (Option C: Gemini Structured JSON with Robust Fallback)
- **Response Format:** Gemini produces structured JSON containing:
  ```json
  {
    "message": "lowercase response...",
    "mood": "lonely | stressed | sad | frustrated | hopeful | reflective",
    "support_mode": "advice | vent"
  }
  ```
- **Fallback Handling:** If JSON parsing fails, the backend seamlessly extracts the text message and defaults the mood to `reflective` and support mode to the prior session state.
- **Conversation State:** The backend remains 100% stateless. The client sends the conversation history on each `POST /api/chat`.

---

## 5. Letter Sealing & Summary Generation (Option C: Hybrid AI Summary with Client Fallback)
- **Endpoint `POST /api/seal`:** During the 3.8-second closing envelope animation, the frontend sends the conversation history to `/api/seal` to generate a warm 1–2 sentence second-person summary.
- **Fallback Policy:** If `/api/seal` encounters network delay or fails, the frontend immediately uses client-side template summaries, ensuring the flower-pressing and sealing animation never freezes.
- **Storage:** Sealed letters and envelope preferences are saved in `localStorage` under `dear-diary-letters` and `dear-diary-envelope`. Full diary transcripts are never stored on the server or in browser persistence.

---

## 6. Automated Testing Suite (Option B: Comprehensive Pytest Unit & Mocked Integration Suite)
- **Test Categories:**
  - `tests/test_safety.py`: Crisis detection regex, contextual LLM safety checks, false positive tests (e.g. "this exam is killing me"), indirect crisis expressions, evaluator failure distinction, and fail-safe fallback.
  - `tests/test_tools.py`: Mocked Spotify/YouTube client credentials auth, caching, generic query privacy, and error resilience.
  - `tests/test_agent.py`: Prompt assembly, pre-execution recommendation limits (≤2 recs), first-turn rules, tool response feed-back loop, and lowercase enforcement.
  - `tests/test_api.py`: FastAPI endpoint contracts for `/health`, `/api/chat`, and `/api/seal`.
  - Smoke tests for local Docker container verification.

---

## 7. Cloud Deployment & Infrastructure Target
- **GCP Project ID:** `cloud-nguyen-evelynng` (Existing class project; no new GCP project created or existing resources modified).
- **Service Name:** `dear-diary`
- **Region:** `us-west1`
- **Port:** Dynamically binds to `$PORT` (default 8080).
- **Secrets Management:**
  - **Local:** Read from git-ignored and docker-ignored `.env`. Commit only `.env.example` with empty values.
  - **Cloud Run:** Injected securely via Google Secret Manager with `--set-secrets`:
    - `GEMINI_API_KEY=gemini-api-key:latest`
    - `SPOTIFY_CLIENT_ID=spotify-client-id:latest`
    - `SPOTIFY_CLIENT_SECRET=spotify-client-secret:latest`
    - `YOUTUBE_API_KEY=youtube-api-key:latest`
- **Permissions:** Runtime service account granted `roles/secretmanager.secretAccessor`.
- **Deployment Skill:** `.agent/skills/deploy-to-cloud-run/SKILL.md` configured explicitly with `--project cloud-nguyen-evelynng`.
