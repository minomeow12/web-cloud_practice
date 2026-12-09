# Dear Diary — Product Spec

> **For the coding agent:** This file is the source of truth for *what* to build and *how it behaves*.
> `design/prototype.html` is the source of truth for *how it looks and moves*. When this file gives an exact value (color, size, timing, copy), use it exactly. When something is not specified here, copy the prototype. Do not invent new colors, fonts, copy, or animations.

---

## 1. Overview

Dear Diary is a cozy web journal. The user designs an envelope, opens it, and writes to **big sis**, a warm older-sister AI who chats back, gives honest advice, and occasionally recommends a song or video about what the user mentioned. When done, the user seals the letter with a pressed flower and it's saved to **past letters**.

Two agents are involved:

| Agent | Where it runs | Job |
| --- | --- | --- |
| **Big sis** (app agent) | Inside the deployed web app (FastAPI + LLM) | Reads the conversation, decides whether to call `search_song` / `search_video`, replies in character |
| **Coding agent harness** (Google Antigravity) | Developer machine | Builds, tests, and deploys the app using the original `deploy-to-cloud-run` skill |

**Goals:** beautiful, simple, beginner-friendly; meets every course requirement (custom tools, custom skill, Docker, Cloud Run, Secret Manager, explainable code, execution trace).

**Non-goals (do not build):** user accounts, logins, a server database, push notifications, multiple languages, chat with real humans.

---

## 2. Tech stack

- **Frontend:** plain HTML, CSS, JavaScript in `static/` (`index.html`, `style.css`, `app.js`). No frameworks, no build step.
- **Backend:** Python 3.11+, FastAPI, served by Uvicorn; serves `static/` and the API.
- **LLM:** Gemini (default). All LLM calls go through one file, `app/llm.py`, so the provider can be swapped without touching anything else.
- **Tools:** Spotify Web API (search), YouTube Data API v3 (search).
- **Deploy:** Docker → Google Cloud Run. Secrets in Google Cloud Secret Manager, injected with `--set-secrets`.

---

## 3. User flow (diary view)

The page has two views: **diary** and **past letters**. The diary view moves through six states in order:

| # | State | What the user sees | Moves on when |
| --- | --- | --- | --- |
| 1 | Design | Envelope front-up; controls appear one step at a time with crayon doodle guides | All 4 steps done and user taps **start vent session** |
| 2 | Opening | Envelope flips, wax seal cracks, flap opens, letter slides out and unfolds into the chat (~4.8 s, no input) | Sequence ends |
| 3 | Chat | Full chat card with big sis | User taps **seal today's page** (disabled while big sis is replying) |
| 4 | Closing | Chat shrinks back into the letter, letter slides into the envelope, flap closes (~3.8 s, no input) | Sequence ends |
| 5 | Pick a flower | Closed envelope + 5-flower picker | User taps a flower |
| 6 | Sealed | Flower + wax seal on envelope, confirmation, two buttons | **see past letters** → past-letters view; **write a new letter** → state 1 |

Returning to state 1 keeps the envelope design (color, name, date, seal, look), marks all steps done, flips the envelope back to the front, and shows the start button immediately. The chat is cleared.

**Past letters view** opens from the header button at any time, or from state 6. **back to diary** returns to whatever state the diary was in.

---

## 4. Big sis — agent behavior

### 4.1 Persona (core of the system prompt)

- An **older sister giving advice**: warm, honest, protective, like a big sister who's been through it and wants you to be okay.
- Replies are short: **3–5 sentences**, plain casual language, no lecturing, no clinical terms.
- **Strictly lowercase:** all agent dialogue and responses from big sis must be formatted strictly in lowercase (e.g. no capital letters, matching the cozy informal diary tone).
- Validates feelings first. In **advice** mode: honest perspective + one small practical next step. In **vent** mode: listens and reassures, no fixing.
- Never diagnoses. Never pretends to be human. Never harsh or judgmental.

### 4.2 Conversation rules

- **First reply** always: empathize, then ask once: *"do you want my honest advice, or do you just need to let it out?"*
- Remember the answer for the session as `support_mode` (`unknown` → `advice` | `vent`). Ask again only if the topic clearly shifts.
- **Follow-up questions win.** If the user asks about something big sis said or recommended ("what is this song about?", "why this video?"), answer that first: what it's about and why she picked it. Don't move the conversation on in that reply.

### 4.3 Recommendation rules

- **Keyword-driven.** Big sis picks up specific topics the user mentions (e.g. "breakup", "exam", "homesick", "my mom", "work", "anxious", "not good enough", "grief", "feeling behind", "lonely") and recommends a song or video **about that topic**, saying why: *"you mentioned your exam, so here's a song about that."*
- **Privacy in queries:** The search queries sent to Spotify and YouTube must strictly be generic, topic-based phrases (e.g. `search_video("dealing with exam stress")`) and must **never** contain raw diary text, personal details, or identifying info.
- **Pre-execution constraints:** Recommendation limits (≤2 recs per session), first-turn restrictions (no recs on first reply), and gentle-mode restrictions are enforced **before** invoking external tool APIs to prevent unnecessary network calls and quota waste.
- **Genuine Function Calling:** Gemini autonomously decides whether to invoke `search_song` or `search_video`. Verified tool results are fed back into Gemini so it can incorporate the verified item into its final conversational reply.
- Never recommend in gentle mode or when safety cannot be evaluated.

### 4.4 Mood

Detect an everyday mood word from the conversation: `lonely`, `stressed`, `sad`, `frustrated`, `hopeful`, or `reflective` (default). Used on the sealed letter and in past letters. Never clinical.

---

## 5. Safety

1. **Hybrid Crisis Evaluation:**
   - **Fast-Path Heuristics:** Obvious self-harm or crisis patterns are detected instantly for immediate zero-latency, zero-cost triage.
   - **Contextual LLM Evaluator (`app/safety.py`):** For non-obvious turns, a structured classification prompt evaluates relevant conversation context to accurately detect indirect crisis expressions while avoiding false positives on colloquial vents like *"this exam is killing me"*.
   - **Evaluator Failure vs Crisis Distinction:** If the safety evaluator encounters an unrecoverable API error or timeout, safety evaluation failure is explicitly distinguished from confirmed crisis risk; recommendations are disabled and the system fails safe to Gentle Mode with crisis resources.
2. **Gentle mode (crisis detected or safety failure):** Big sis responds with warm, non-fixing empathy, calls **no** tools, and attaches the 988 Lifeline card to her bubble. The conversation continues safely.
3. **Normal mode:** Reply as usual with standard Big Sis persona.
4. **Privacy & Logging:** Never log diary content, user messages, or credentials.
5. **Always on:** Footer disclaimer under the composer; no clinical diagnoses.

---

## 6. Custom tools

Both tools follow one pattern: **the agent picks, the tool verifies** (fetches a real item so nothing is made up).

| Tool | Agent sends | Tool returns | API |
| --- | --- | --- | --- |
| `search_song(title, artist)` | The song the agent chose for the user's keyword | `{title, artist, url, art}` or `null` | Spotify Web API `/v1/search` (client-credentials) |
| `search_video(query)` | A search phrase built from the keyword, e.g. `"coping with homesickness"` | `{title, channel, video_id, thumbnail}` or `null` | YouTube Data API v3 `search.list` |

If a tool fails or finds nothing, return `null`; big sis simply replies without a sticker. Never crash the reply.

---

## 7. Visual design

### 7.1 Design tokens

Define as CSS variables on `:root`. Page-level tokens get dark-mode values (`@media (prefers-color-scheme: dark)`); paper, envelopes, bubbles, and avatars keep fixed colors in both modes.

| Token | Light | Dark | Used for |
| --- | --- | --- | --- |
| `--bg` | `#E9EAF2` | `#23241F` | Page background |
| `--ink` | `#3F4134` | `#E9EAF2` | Page text, logo |
| `--muted` | `#70735F` | `#BFBC95` | Secondary page text |
| `--panel` | `#F6F6F9` | `#2E2F28` | Flower tiles, past-letter cards |
| `--line` | `#BFBC95` | `#70735F` | Page-level borders |
| `--d1` | `#A8566A` | `#E8A5B4` | Doodle 1, start button |
| `--d2` | `#5F6234` | `#C9D08F` | Doodle 3 |
| `--d3` | `#8A6D3B` | `#D9CFA0` | Doodle 4 |
| `--d4` | `#6A5A8E` | `#CECBF6` | Doodle 2, "all set" note, status messages |

Fixed colors (both modes):

| Name | Value | Used for |
| --- | --- | --- |
| Paper | `#FFFDF8` | Letter and chat card |
| Paper ink | `#3F4134` | All text on paper, bubbles, stickers |
| Paper muted | `#70735F` | Dates, subtitles, disclaimer |
| Rose | `#D9BAC0` | User bubble, send button, seal button, user avatar circle |
| Sage | `#B8BF80` | Big sis bubble outline, sticker icon tile, big sis avatar circle |
| Khaki | `#BFBC95` | Paper borders, sticker border, composer border |
| Divider | `#E9EAF2` | Lines inside chat card, letter rule lines |
| Sticker fill | `#F4F4EC` | Song/video stickers |
| Help card | fill `#F9F0F2`, border `#D9BAC0` | 988 card |
| Wax | fill `#F4F1EA`, 3 px border `#BFBC95`, emblem `#70735F` | Wax seals |

### 7.2 Typography

- **Patrick Hand** (Google Fonts) — default for everything. Fallback: `'Comic Sans MS', cursive, sans-serif`.
- **Gochi Hand** (Google Fonts) — logo, doodle notes, start button, status messages, past-letters heading.
- **All text displays lowercase:** `body { text-transform: lowercase }`; inputs, textareas, buttons inherit. All app branding, format, UI copy, and agent responses must strictly be lowercase (e.g. "dear diary", "big sis"). Stored text keeps its original case.

| Text | Font | Size |
| --- | --- | --- |
| Logo "dear diary" | Gochi Hand | 30 px |
| Doodle notes | Gochi Hand | 20 px |
| Start button label | Gochi Hand | 25 px |
| Status messages | Gochi Hand | 22 px |
| Past letters heading | Gochi Hand | 28 px |
| Chat bubbles | Patrick Hand | 18 px, line-height 1.35 |
| Composer | Patrick Hand | 17 px |
| Big sis name / status | Patrick Hand | 19 / 14 px |
| Sticker title / subtitle | Patrick Hand | 16 / 14 px |
| Disclaimer | Patrick Hand | 13 px |
| Envelope "from" / date | Patrick Hand | 16 / 13 px |
| "to: my big sis" | Patrick Hand | 18 px |

**Radii:** bubbles 22 px (tail corner 6 px), chat card 18 px, stickers & cards 16 px, picker tiles 14 px, envelope 6 px, letter 4 px, pills & round buttons 999 px.

### 7.3 Envelope options

| Color | Envelope | Flap & inside | Ink on envelope | Lace |
| --- | --- | --- | --- | --- |
| dusty rose (default) | `#D9BAC0` | `#C9A3AB` | `#3F4134` | `#F7EEF0` |
| sage | `#B8BF80` | `#A5AC6E` | `#2E3020` | `#F0F2DE` |
| khaki | `#BFBC95` | `#ADA982` | `#3F4134` | `#F3F1E6` |
| olive | `#70735F` | `#5F6250` | `#F4F4EE` | `#D9DBCC` |
| cream | `#F4F1EA` | `#E3DFD3` | `#3F4134` | `#FFFFFF` |

- The flap always has **lace trim** (a 3 px line plus a dotted 11 px line along both flap edges).
- **Wax seal emblems:** flower, heart, moon, feather (simple line icons). The stamp on the front shows the chosen emblem.

### 7.4 Avatars (original chibi-style art)

Shared style: big round head, large dark eyes with two white highlights and lashes, pink blush, tiny nose and mouth, small body. 40 px circle in chat, 30 px in the picker. **Looks are never labeled by gender** (screen-reader labels "look 1"–"look 4").

| Avatar | Look | Skin | Outfit |
| --- | --- | --- | --- |
| big sis (sage circle) | Long dark hair, center part, dusty-rose flower clip | `#F2CDB0` | `#F4F1EA` |
| look 1 | Long wavy dark hair, sage leaf clip | `#F5D3B8` | `#D9BAC0` |
| look 2 | Auburn bob, straight bangs, freckles | `#EBC3A0` | `#B8BF80` |
| look 3 | Short curly dark hair | `#C68E64` | `#BFBC95` |
| look 4 | Short tousled hair, sage beanie | `#E9BC94` | `#70735F` |

Copy the SVGs from the prototype. Do **not** use or trace any third-party character art.

### 7.5 Flowers

hibiscus, lily, peony, lavender, rose. The prototype uses simple drawn SVGs. They may be replaced with **free-license** pressed-flower cutouts (PNG with transparent background) or original illustrations in `static/assets/flowers/`. Never use images without a reuse license.

---

## 8. Layout and geometry

All diary-view art sits on one fixed **480 px-wide canvas** that scales as a whole on narrow screens. Positions are in canvas pixels.

- Header: max-width 720 px, centered, padding `16px 16px 4px`; logo left, **past letters** pill right.
- Canvas wrapper: centered, 8 px below header; height animates (0.9 s) to `canvasHeight × scale`.
- `scale = min(1, (viewportWidth − 16) / 480)`, applied with `transform: scale()` from top-left; recompute on resize.
- Below the canvas: 520 px max-width column for status text, flower picker, buttons.

| State | Canvas height | Envelope top |
| --- | --- | --- |
| Design / pick a flower / sealed | 420 | 70 |
| Letter sliding out | 590 | 300 |
| Chat | 632 | 300 (hidden) |

| Element | Position / size |
| --- | --- |
| Envelope | x 30, 420 × 270, perspective 1200 px |
| Flap | top 0, height 156, triangle to center, origin top center |
| Wax seal | centered on flap tip (210, 156 in envelope), 62 × 72 oval |
| Sealing flower | centered on flap tip, 130 × 130 |
| Folded letter | inside envelope, inset 26 left/right, height 320, bottom 10 |
| Start button | x 110, y 346, 260 × 62 |
| Chat card (letter size) | x 56, y 20, 368 × 320, radius 4 |
| Chat card (full) | x 12, y 20, 456 × 600, radius 18 |

Envelope front (inside 420 × 270):

| Element | Position |
| --- | --- |
| From + date | left 18, top 14 (name input 130 wide, date 150 wide) |
| Postmark | right 80, top 18, 50 px circle, rotated −14°, "dear" over short date |
| Stamp | right 16, top 14, 54 × 62, 2 px dashed |
| Seal choices | right 12, top 86, gap 4 |
| "to: my big sis" + 2 lines | left 160, top 132, right 30; lines 26 px apart |
| Color dots | left 18, bottom 18, gap 7 |
| Look choices | right 14, bottom 14, gap 6 |

Doodle notes (canvas coords, text baseline) and arrows:

| Step | Note at | Arrow |
| --- | --- | --- |
| 1. pick a color! | (28, 384) | from (90, 362) curving up to (76, 330) |
| 2. write your name here! | (24, 30) | from (62, 40) curving down to (76, 78) |
| 3. pick your wax seal! | (262, 30) | from (456, 40) down the right edge to (444, 168) |
| 4. pick your look! | (296, 392) | from (424, 370) curving up to (412, 344) |

**Layering in envelope back (bottom → top):** flap body 1, folded letter 2, V-shaped front pocket 3, closed flap 4, wax seal & flower 5–6. When the flap opens, its layer drops to 1 so the letter slides out in front.

---

## 9. Components

**Header.** Logo (Gochi Hand 30 px, `--ink`). Past letters pill: transparent, 1.5 px `--line` border, 17 px, mail icon 18 px; hover border `--muted`.

**Design steps (strict order).** Each control is hidden until the previous step is done, then pops in. Earlier steps stay editable.
1. **Color dots** — 24 px circles, 2 px border `rgba(0,0,0,.18)`; selected: border in ink color, scale 1.18.
2. **From + date** — transparent inputs, 1.5 px dashed bottom border, placeholder "your name" (55% opacity), max 20 chars; date defaults to today. Step completes on Enter or after a 1.1 s typing pause.
3. **Seal choices** — pill buttons (14 px, 1.5 px border, opacity .6) with a 15 px icon; selected: opacity 1, 2.5 px border.
4. **Look choices** — 4 round buttons, 2 px padding, 30 px avatar on `#E9EAF2`; no text.

**Doodle guide.** One SVG overlay on the canvas, `pointer-events: none`. Only the current step's note shows. Note wiggles (rotate ±3°, 1.6 s loop). Arrow: 2.5 px round-cap stroke, draws itself via `stroke-dashoffset`.

**Start button.** Hand-drawn outline (two wobbly paths, 2.5 px and 1.5 px, `--d1`), transparent background, label Gochi Hand 25 px. "all set, open it!" (19 px, `--d4`) 24 px above. Wiggles on hover. Only appears after step 4.

**Folded letter.** Paper card: "dear diary," (20 px) top-left, long date (13 px, muted) top-right, five 28 px rule lines.

**Chat card.**
- Header (12 × 14 px padding, divider below): big sis avatar 40 px, "big sis" / "here for you", right-aligned rose pill **seal today's page** with 16 px mail icon.
- Messages (14 px padding, 12 px gap, scrolls): starts with "dear diary," (20 px, muted) and the long date right-aligned.
- Row: 40 px avatar (rose circle for user, sage for big sis) + bubble; user rows mirrored right. New rows fade up 12 px over 0.4 s.
- Bubble: 9 × 15 px padding, max-width 76%, 18 px. User: rose fill, bottom-right corner 6 px. Big sis: white fill, 1.5 px sage border, bottom-left corner 6 px.
- Typing: three 7 px muted dots, bob 4 px, 0.15 s stagger.
- Sticker (8 px under big sis's text): sticker fill, 1.5 px khaki border, 16 px radius, 8 × 12 px padding; 34 px sage tile with 18 px music/video icon; title 16 px; subtitle 14 px muted (artist or "short video"); play icon right. Tapping opens the song URL or `https://www.youtube.com/watch?v=<video_id>` in a new tab.
- Help card (gentle mode): help-card colors, phone icon, **call or text 988**, then "the suicide & crisis lifeline (us). free and available 24/7."
- Composer: textarea 42 px tall, 21 px radius, 1.5 px khaki border, white, placeholder "today i feel…"; send = 42 px rose circle with paper-plane icon, 50% opacity while disabled.
- Disclaimer under composer: 13 px, muted, centered.

**Flower picker.** Grid of 5 tiles (min 88 px, 10 px gap): `--panel` fill, 1.5 px `--line` border, 56 px flower + name (17 px). Hover: lift 3 px, border `--muted`.

**Sealed state.** Final wax seal 64 × 74 with "sealed" over short date (13 px, muted). Buttons: solid rose pill **see past letters**, outline pill **write a new letter**.

**Past letters.** **back to diary** pill; heading (Gochi Hand 28 px). Card: `--panel`, 1.5 px `--line`, 16 px radius; 72 × 48 mini envelope in the letter's color with a darker flap triangle and 30 px flower centered; long date (19 px); "[mood] · sealed with a [flower]" (15 px, muted). Tap → detail card: paper, 18 px radius, 54 px flower, date (Gochi Hand 24 px), mood · flower, "big sis's summary: …", then that session's stickers, or "no songs or videos this time, just talking."

---

## 10. Animations

Every motion is a CSS transition/keyframe toggled by classes; JS only adds classes on a timeline.

Easings: **smooth** `cubic-bezier(.2,.8,.2,1)` · **flip** `cubic-bezier(.45,.05,.25,1)` · **bounce** `cubic-bezier(.3,1.6,.5,1)` · **flap** `cubic-bezier(.3,.7,.3,1)`.

**Design**

| Element | Change | Duration | Easing |
| --- | --- | --- | --- |
| Step control appears | opacity 0→1, scale .5→1 | .45 s / .55 s | bounce |
| Doodle arrow | dashoffset length→0 | 1 s | ease-out |
| Doodle note | fade in after .5 s, then wiggle loop | .4 s | ease-in-out |
| Start outline | path 1 draws; path 2 after .7 s | .9 s each | ease-out |
| Start label | clip-path reveal left→right | 1 s after 1 s | steps(18) |

**Opening (from tap)**

| t | Element | Change | Dur | Easing |
| --- | --- | --- | --- | --- |
| 0 | doodles, start button | fade out | .4 s | linear |
| 0 | envelope | rotateY 0→180° | 1 s | flip |
| 1.05 s | wax seal | scale→1.35, rotate 18°, opacity→0 | .45 s | ease |
| 1.45 s | flap | scaleY 1→−1 | .8 s | flap |
| 1.85 s | flap | z 4→1 | — | — |
| 1.95 s | envelope / canvas | top 70→300 / height 420→590 | .9 s | smooth |
| 1.95 s | letter | translateY 150→−110 px | 1 s | smooth |
| 2.95 s | letter | translateY −110→−220 px | 1 s | smooth |
| 3.95 s | chat card | shown at letter size; folded letter hidden | — | — |
| 4.0 s | envelope | opacity→0, translateY +60 px | .6 s | ease |
| 4.0 s | chat card / canvas | grow to full / height 632 | .8 s | smooth |
| 4.8 s | chat contents | fade in, focus textarea | .4 s | ease |

**Chat:** typing row appears .45 s after send; reply types in 2 characters every 16 ms once the API responds; sticker/help card appears when typing ends.

**Closing (from tap)**

| t | Element | Change | Dur |
| --- | --- | --- | --- |
| 0 | chat contents | fade out | .35 s |
| .35 s | chat card / envelope | shrink to letter size / fade in | .8 s |
| 1.25 s | letter | swap to folded letter; translateY −220→150 px | 1 s |
| 2.3 s | envelope / canvas | top 300→70 / height 590→420 | .9 s |
| 3.0 s | flap | scaleY −1→1, z back to 4 | .8 s |
| 3.8 s | flower picker | appears with status message | — |

**Sealing (from flower tap)**

| t | Element | Change | Dur | Easing |
| --- | --- | --- | --- | --- |
| 0 | flower | opacity 0→1, scale .3→1, rotate −60°→0° | .6 s | `cubic-bezier(.3,1.5,.5,1)` |
| .55 s | wax seal | opacity 0→1, scale 1.8→1 | .45 s | `cubic-bezier(.3,1.4,.5,1)` |
| 1.15 s | status + buttons | appear; letter saved | — | — |

**Write a new letter:** remove seal & flower (.3 s), then rotate envelope back to front (1 s, flip).

**Reduced motion:** with `prefers-reduced-motion: reduce`, skip flips/slides and cross-fade between states.

---

## 11. Exact copy (all displayed lowercase)

| Where | Text |
| --- | --- |
| Logo | dear diary |
| Header button | past letters |
| Doodles | 1. pick a color! · 2. write your name here! · 3. pick your wax seal! · 4. pick your look! |
| Envelope | from: · to: my big sis · postmark "dear" + short date |
| Start | start vent session · all set, open it! |
| Chat header | big sis · here for you · seal today's page |
| Composer placeholder | today i feel… |
| Disclaimer | dear diary is a supportive journal, not a replacement for professional care. |
| Help card | call or text 988, the suicide & crisis lifeline (us). free and available 24/7. |
| API error bubble | hmm, my pen ran out of ink. try sending that again? |
| Flower prompt | pick a flower to seal today's letter |
| Sealed | sealed with a [flower] · saved to past letters |
| Sealed buttons | see past letters · write a new letter |
| Past letters | back to diary · past letters · no sealed letters yet. your first one will land here. |
| Detail | big sis's summary: … · no songs or videos this time, just talking. |

---

## 12. API contract

The backend is **stateless**; the frontend sends the whole conversation every time.

### `POST /api/chat`

Request:
```json
{
  "messages": [
    {"role": "user", "text": "my exam is tomorrow and i'm freaking out"},
    {"role": "sis", "text": "hey you. do you want my honest advice, or do you just need to let it out?"},
    {"role": "user", "text": "advice please"}
  ],
  "support_mode": "unknown",
  "recs_given": [{"type": "song", "title": "Unwritten"}]
}
```

Response:
```json
{
  "message": "okay, honest big sis advice: ... you mentioned your exam, so here's a song about that.",
  "mood": "stressed",
  "support_mode": "advice",
  "gentle": false,
  "song": {"title": "Unwritten", "artist": "Natasha Bedingfield", "url": "https://open.spotify.com/track/...", "art": "https://..."},
  "video": null
}
```

- `song` / `video` are `null` unless the agent called that tool and it found something.
- Backend never returns more than 2 total recommendations per session (checks `recs_given`) and none on the first reply or in gentle mode.
- `gentle: true` → frontend shows the help card, no stickers.
- Frontend stores `support_mode` and any returned recs and sends them back next time.
- On network/server error, frontend shows the API error bubble and re-enables send.

### `POST /api/seal`

Request: `{"messages": [...]}` → Response:
```json
{"summary": "you wrote about exam stress. big sis shared honest advice and reminded you that small steps count.", "mood": "stressed"}
```
Summary: 1–2 sentences, second person, warm, no quotes longer than a few words.

### `GET /health` → `{"status": "ok"}`

---

## 13. Browser storage

All `localStorage` reads/writes wrapped in `try/catch`; render correctly if storage is empty or unavailable.

`dear-diary-letters` — JSON array, newest first:
```json
[{
  "id": 1795758481295,
  "date": "2026-11-26",
  "flower": "lily",
  "color": "rose",
  "mood": "stressed",
  "summary": "...",
  "recs": [{"type": "song", "title": "Unwritten", "subtitle": "Natasha Bedingfield", "url": "..."}]
}]
```

`dear-diary-envelope` — `{"color": "rose", "name": "...", "seal": "flower", "look": 0}`. If present on load, skip the guided steps and show the start button.

The full conversation is **not** stored anywhere.

---

## 14. Backend architecture

Request flow for `/api/chat`:
1. `safety.evaluate(messages)` → Fast-path heuristic check + contextual LLM evaluation with structured classification output.
2. If crisis detected or safety check fails → return warm gentle reply (no tools executed, `gentle: true`, 988 card attached).
3. Else → check pre-execution constraints (turn count, `recs_given` limit). If recs allowed, provide `search_song` and `search_video` tools to Gemini.
4. Gemini autonomously decides whether to invoke a tool. If a tool is called, the backend executes the verified search and feeds the function response back to Gemini.
5. Gemini generates the final structured JSON response (`message`, `mood`, `support_mode`).
6. Build and return `/api/chat` response JSON.

```
dear-diary/
  PRODUCT_SPEC.md
  design/
    prototype.html          visual source of truth
  app/
    main.py                 FastAPI: serves static/, /api/chat, /api/seal, /health
    llm.py                  the only file that talks to the LLM provider
    agent.py                big sis system prompt + tool loop
    safety.py               crisis check
    tools/
      songs.py              search_song (Spotify)
      videos.py             search_video (YouTube)
  static/
    index.html  style.css  app.js
  .agent/skills/deploy-to-cloud-run/SKILL.md   (confirm Antigravity's skills path)
  Dockerfile
  requirements.txt
  .env.example  .gitignore  .dockerignore
```

- App listens on `$PORT` (default 8080).
- Never log diary text.

---

## 15. Deployment & secrets

| Secret (Secret Manager) | Env var | Used by |
| --- | --- | --- |
| `gemini-api-key` | `GEMINI_API_KEY` | llm.py |
| `spotify-client-id` | `SPOTIFY_CLIENT_ID` | songs.py |
| `spotify-client-secret` | `SPOTIFY_CLIENT_SECRET` | songs.py |
| `youtube-api-key` | `YOUTUBE_API_KEY` | videos.py |

- Locally: `.env` (git-ignored and docker-ignored). Commit only `.env.example` with empty values.
- Cloud Run service account needs **Secret Manager Secret Accessor**.

- **GCP Project ID:** `cloud-nguyen-evelynng`
- **Region:** `us-west1`
- **Service Name:** `dear-diary`

```bash
gcloud run deploy dear-diary \
  --project cloud-nguyen-evelynng \
  --source . \
  --region us-west1 \
  --allow-unauthenticated \
  --set-secrets GEMINI_API_KEY=gemini-api-key:latest,SPOTIFY_CLIENT_ID=spotify-client-id:latest,SPOTIFY_CLIENT_SECRET=spotify-client-secret:latest,YOUTUBE_API_KEY=youtube-api-key:latest
```

**Custom skill `deploy-to-cloud-run`** instructs the coding agent to: (1) confirm no keys in source and `.env` is ignored; (2) create/validate the Dockerfile and `$PORT`; (3) build and run the container locally and hit `/health`; (4) confirm the secrets exist in Secret Manager (ask the user for any missing values, never hardcode); (5) deploy with `--set-secrets` and report the URL; (6) test the live URL: `/health` plus one sample diary entry.

---

## 16. Responsiveness & accessibility

- Viewport: `width=device-width, initial-scale=1, viewport-fit=cover`; pad `:root` with safe-area insets.
- Under 496 px wide, the canvas scales (≈0.73 on a 375 px phone); nothing scrolls sideways. Past letters and below-canvas content use normal responsive layout.
- Icon-only buttons have `aria-label`s; decorative SVGs are `aria-hidden`.
- Enter sends, Shift+Enter = new line. Focus moves to the textarea when the chat opens.
- Disclaimer and help card are real text.
- Works in light and dark mode.

---

## 17. Acceptance checklist

- [ ] Envelope controls appear strictly in order (color → name/date → seal → look); doodle arrows draw themselves; start button sketches in last.
- [ ] All 5 colors, 4 seals, 4 looks match the prototype.
- [ ] Opening sequence plays in order with the listed timings, no jumps.
- [ ] Bubbles, avatars, typing dots, typed-in replies, stickers match the prototype.
- [ ] Replies come from `/api/chat`; first reply asks advice-or-vent; ≤ 2 recs per session; never on first reply.
- [ ] Recs reference the user's keyword ("you mentioned …").
- [ ] "what is this song about?" gets an answer about the last rec.
- [ ] A crisis test message triggers gentle mode with the 988 card and no stickers.
- [ ] Sealing plays the closing sequence; flower lands centered behind the seal; letter saved.
- [ ] Past letters list/detail match the prototype and survive a refresh.
- [ ] "write a new letter" keeps the envelope design and flips to the front.
- [ ] All text lowercase; light + dark mode; 375 px phone.
- [ ] No API keys in the repo; app deployed on Cloud Run with secrets from Secret Manager.

---

## 18. Demo plan

1. Live app: a vent-only exchange, then one that triggers a keyword song and a video.
2. Safety: show the crisis check step and gentle mode with a pre-written test entry.
3. Code tour: `agent.py` tool loop, one tool, `safety.py`, `llm.py` swap point.
4. Antigravity: open the `deploy-to-cloud-run` skill and walk the execution trace from build to live URL.
5. Security: secrets in Secret Manager, none in the repo.
