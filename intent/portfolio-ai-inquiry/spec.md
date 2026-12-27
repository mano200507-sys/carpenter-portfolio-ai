# Specification: Portfolio & AI Inquiry Website for Carpenter

> **Stage 2: Design** · Status: Draft — awaiting `<OWNER>` conflict resolution & approval (Gate 2)
>
> - **Source Intent**: [intent.md](./intent.md)
> - **Applied Skills (`<DOMAIN_RULES>`)**: [`ux-rules`](../../.claude/skills/ux-rules/SKILL.md)
> - **Target Stack (`<STACK>`)**: React + Vite (frontend) + FastAPI (backend) + SQLite + Docker
> - **Target Viewport**: Mobile-first (360px–430px phones → responsive desktop)

---

## 1. Numbered Requirements

| ID | Requirement | Category | Testable Acceptance Criterion |
| --- | --- | --- | --- |
| **R1** | Landing page immediately showcases carpentry services (custom furniture, home interiors, repairs) and featured portfolio work without a login wall or blocking modal. | Portfolio & Trust | On initial mobile load (375px), service categories, featured work cards, and Call/WhatsApp actions are visible with zero horizontal overflow. |
| **R2** | Customers can filter portfolio projects by category (`all`, `custom_furniture`, `home_interiors`, `repairs`) and open a project detail view showing photos, description, work type, and optional completion notes. | Portfolio & Trust | Selecting each category shows only matching published projects; empty category renders an `empty/not-found` state with a direct contact fallback; clicking a project opens its detail view. |
| **R3** | Customers can tap **WhatsApp** or **Call** in 1–2 taps from the landing page, any portfolio detail view, and the AI helper (min 44×44px touch targets). | Fast Contact | Direct `tel:` and `https://wa.me/<number>` links are rendered and reachable within 2 taps from all core views. |
| **R4** | Customers can switch UI and AI language between **English** (`en`) and the confirmed regional language (`<REGIONAL_LANG>`) in one tap without losing their current page/category/chat state. | Bilingual UX | Toggling the language control updates visible labels and passes the selected `language` code to subsequent AI requests while keeping the user on the same view. |
| **R5** | Customers can open an interactive **AI Helper** that answers questions about the carpenter's services/past work and asks short qualifying questions (work type, brief description, location/area, preferred timeline, optional photo/reference notes). | AI Helper | Sending a user message returns a grounded assistant response, displays an `in-progress` indicator while waiting, and updates structured qualification state. |
| **R6** | Once enough details are gathered (or when the customer requests handoff), the AI Helper generates a **plain-language inquiry summary** for the customer to **review and edit** before opening WhatsApp (`wa.me/?text=<encoded_summary>`) or initiating a direct call. | AI Handoff | Completed state displays editable summary text, a `Send on WhatsApp` button with URL-encoded message, and a `Call Now` button; nothing is sent silently. |
| **R7** | Every interactive/data view explicitly handles all 5 states: `initial`, `in-progress`, `completed`, `empty/not-found`, and `error/offline`. When the AI or API is unreachable, the UI gracefully offers direct WhatsApp/call fallback. | Resilience & UX | Automated tests simulate loading, empty dataset, 404 item, and API/network failure; each renders the defined UI state with a working contact fallback. |
| **R8** | Backend persists portfolio items, service descriptions, and anonymous/optional AI inquiry summary records in SQLite so the `<ENGINEER>` can update portfolio items from a structured seed/data source when the `<OWNER>` sends new photos and details. | Maintainability | Updating seed/content records and running the import/sync command reflects new projects in `GET /api/portfolio` without changing frontend code. |
| **R9** | Backend exposes `GET /api/health` returning service and database readiness status; all AI provider keys and real contact configuration stay in environment variables (never hardcoded in the client bundle). | Operability | `GET /api/health` returns HTTP 200 `{ "status": "ok", "db": "ok" }`; frontend build output contains no secret/API keys. |
| **R10** | Public AI endpoint validates input length/schema and enforces rate limiting to prevent abuse or runaway AI costs. | Operability | Oversized/invalid payloads return HTTP 422; excessive requests from the same client return HTTP 429 with a friendly fallback message offering WhatsApp/call. |

---

## 2. User Flow(s)

### Flow A — Direct Trust & Contact (Core Journey)
1. Customer lands on mobile home page (`initial`) → sees carpenter intro, 3 service categories, featured portfolio grid, and quick **WhatsApp / Call** bar.
2. Customer optionally filters by category or taps a project card to inspect photos & notes (`completed` / detail).
3. Customer taps **WhatsApp** or **Call** directly → hands off to device app in 1–2 taps.

### Flow B — AI-Guided Inquiry & Handoff
1. Customer taps **Ask AI** (available from hero or floating action button) → sees greeting + quick starter prompts (`initial`).
2. Customer describes what they need (e.g., wardrobe, kitchen repair, custom table) in English or `<REGIONAL_LANG>`.
3. AI answers question and asks 1–2 concise qualifying questions (`in-progress` typing indicator while waiting).
4. AI produces a structured, editable **Inquiry Summary** (`completed`).
5. Customer edits if needed and taps **Send on WhatsApp** (opens pre-filled `wa.me` link) or **Call Now** (`tel:` link).

### Flow C — Empty / Not-Found & Error / Offline Fallbacks
- **Empty / Not-Found**: Category has no published photos yet, or invalid project slug is opened → shows clear message ("No projects added here yet — message us to see recent work photos") + **WhatsApp / Call** buttons.
- **Error / Offline**: AI endpoint times out, rate-limits (429), or device is offline → preserves what the customer typed, shows plain error message, and promotes **Send on WhatsApp / Call Now** fallback immediately.

### Flow D — Post-Launch Content Update (`<ENGINEER>`)
1. Carpenter (`<OWNER>`) finishes a job and sends photos + short description to `<ENGINEER>`.
2. `<ENGINEER>` adds optimized photos + project entry to the managed content seed/folder and applies the update.
3. New work appears in the live portfolio and becomes searchable/referenced by the AI helper.

---

## 3. API / Interface Contract

Base path: `/api` · JSON over HTTPS · No user login required for public customers.

### `GET /api/health`
- **Response `200 OK`**:
```json
{
  "status": "ok",
  "db": "ok",
  "version": "0.1.0"
}
```

### `GET /api/site-config`
Returns public, non-secret display config (business name, service area, WhatsApp/phone display & links, supported languages, consultation note).
- **Response `200 OK`**:
```json
{
  "business_name": "<PROJECT_NAME>",
  "service_area": "<CITY_OR_AREA>",
  "whatsapp_number": "<E164_OR_DIGITS>",
  "phone_number": "<E164_OR_DIGITS>",
  "languages": ["en", "<REGIONAL_LANG>"],
  "pricing_policy": "pending_owner_decision"
}
```

### `GET /api/portfolio`
- **Query params**:
  - `category` (optional): `all | custom_furniture | home_interiors | repairs`
  - `lang` (optional, default `en`): `en | <REGIONAL_LANG>`
- **Response `200 OK`**:
```json
{
  "items": [
    {
      "id": "proj-001",
      "slug": "teak-dining-table",
      "category": "custom_furniture",
      "title": "6-Seater Teak Dining Table",
      "summary": "Custom solid teak dining table with matte polish.",
      "location_area": "Local area (optional)",
      "completion_label": "Completed 2026",
      "cover_image_url": "/media/projects/proj-001-cover.webp",
      "gallery_urls": ["/media/projects/proj-001-cover.webp"],
      "featured": true
    }
  ],
  "total": 1
}
```

### `GET /api/portfolio/{slug}`
- **Response `200 OK`**: Full project item object.
- **Response `404 Not Found`**: `{ "detail": "Project not found" }`

### `POST /api/ai/chat`
- **Request**:
```json
{
  "session_id": "client-generated-uuid",
  "language": "en",
  "messages": [
    { "role": "user", "content": "I need a custom wardrobe for my bedroom." }
  ]
}
```
- **Validation**:
  - `messages`: 1–20 items, each `content` max 800 chars.
  - `language`: must be in configured `languages`.
- **Response `200 OK`**:
```json
{
  "reply": "Happy to help! Roughly what width or number of doors are you looking for, and which area are you in?",
  "status": "qualifying",
  "handoff_ready": false,
  "draft_summary": null,
  "whatsapp_url": null,
  "matched_projects": ["proj-002"]
}
```
- When `handoff_ready: true`, `status: "completed"`, `draft_summary` contains the editable plain-text summary, and `whatsapp_url` contains the pre-filled `wa.me` link.
- **Response `422 Unprocessable Entity`**: Validation failure.
- **Response `429 Too Many Requests`**: Rate limit exceeded; client shows friendly retry + WhatsApp/call fallback.
- **Response `503 Service Unavailable`**: AI provider unavailable; client switches to `error/offline` state with direct contact fallback.

---

## 4. Data Model (SQLite)

### Table: `projects`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `TEXT PRIMARY KEY` | Stable slug/ID (e.g., `proj-001`) |
| `slug` | `TEXT UNIQUE NOT NULL` | URL-safe identifier |
| `category` | `TEXT NOT NULL` | Check enum: `custom_furniture`, `home_interiors`, `repairs` |
| `title_en` | `TEXT NOT NULL` | English title |
| `title_local` | `TEXT` | Regional language title (nullable until `<REGIONAL_LANG>` confirmed) |
| `summary_en` | `TEXT NOT NULL` | Short description in English |
| `summary_local` | `TEXT` | Regional language description (nullable) |
| `location_area` | `TEXT` | Optional neighborhood/city (no private customer addresses) |
| `completion_label` | `TEXT` | e.g., `Completed 2026` |
| `cover_image_url` | `TEXT NOT NULL` | Path or URL to primary image |
| `gallery_json` | `TEXT NOT NULL` | JSON array of image URLs |
| `featured` | `INTEGER NOT NULL DEFAULT 0` | `1` to show on landing highlight row |
| `published` | `INTEGER NOT NULL DEFAULT 1` | `1` visible to public, `0` draft |
| `sort_order` | `INTEGER NOT NULL DEFAULT 0` | Display order |
| `updated_at` | `TEXT NOT NULL` | ISO-8601 timestamp |

### Table: `services`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `TEXT PRIMARY KEY` | `custom_furniture`, `home_interiors`, `repairs` |
| `name_en` | `TEXT NOT NULL` | Display name in English |
| `name_local` | `TEXT` | Display name in regional language |
| `description_en` | `TEXT NOT NULL` | Short scope description |
| `description_local` | `TEXT` | Regional language description |
| `sort_order` | `INTEGER NOT NULL DEFAULT 0` | Display order |

### Table: `inquiry_logs` (optional, minimal metadata only)
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `TEXT PRIMARY KEY` | UUID |
| `session_id` | `TEXT NOT NULL` | Client-generated anonymous ID |
| `language` | `TEXT NOT NULL` | `en` or `<REGIONAL_LANG>` |
| `work_category` | `TEXT` | Detected category (`custom_furniture`, `home_interiors`, `repairs`, `unknown`) |
| `handoff_ready` | `INTEGER NOT NULL DEFAULT 0` | `1` if summary was generated |
| `created_at` | `TEXT NOT NULL` | ISO-8601 timestamp |

> Note: Raw customer names, phone numbers, and exact home addresses are intentionally **not** stored in `inquiry_logs` unless `<OWNER>` explicitly requests a backend inquiry inbox later.

---

## 5. Constraints Traceability Table

| Constraint / Rule | Source | How It Is Met |
| --- | --- | --- |
| Mobile-first, no horizontal overflow, ≥44px touch targets | `ux-rules` | Responsive CSS layout designed at 375px first; all CTAs and nav buttons use min-height/min-width 44px. |
| Fast contact path (1–2 taps to WhatsApp/Call) | `ux-rules`, `intent.md` | Sticky/prominent WhatsApp & Call buttons on landing, project detail, and AI handoff views. |
| Portfolio before chat (no blocking modal/login) | `ux-rules`, `intent.md` | Portfolio grid & service categories load directly on `/`; AI Helper opens on tap without blocking browsing. |
| All 5 states handled (`initial`, `in-progress`, `completed`, `empty/not-found`, `error/offline`) | `ux-rules` | Explicit UI state machines for portfolio and AI views, verified by component tests and visual mock. |
| Bilingual UI + AI (`en` + `<REGIONAL_LANG>`) | `intent.md`, `ux-rules` | One-tap header language switcher preserving route/filter/chat state; passed to `/api/ai/chat`. |
| Transparent AI handoff (review/edit before opening WhatsApp/Call) | `intent.md`, `ux-rules` | Editable summary textarea shown before `Send on WhatsApp` (`wa.me/?text=...`) or `Call Now` (`tel:`). |
| Carpenter sends photos → `<ENGINEER>` updates site | `intent.md` | Content stored in structured seed/media directory loaded into SQLite (`R8`). |
| No invented requirements / honest trust cues | `intent.md`, `ux-rules` | Placeholder slots clearly marked; no fabricated reviews or unconfirmed prices. |
| No secrets in frontend bundle; API keys in env vars | Stage 3 hygiene / `R9` | AI provider calls run exclusively on FastAPI backend reading env vars. |

---

## 6. Flagged Conflicts & Open Owner Decisions (Gate 2)

> [!IMPORTANT]
> The AI must **not** silently pick a winner for any item below. `<OWNER>` resolves each conflict/open question and records the final decision here before Stage 3 Build begins.

| ID | Conflict / Open Tension | Option A | Option B | `<OWNER>` Decision (to fill) |
| --- | --- | --- | --- | --- |
| **C1** | **Helpful AI vs. No unconfirmed price promises** — Customers commonly ask "how much will this cost?", but `ux-rules` forbids promising unconfirmed prices and `intent.md` leaves pricing policy open. | AI strictly **never quotes prices** — explains cost depends on wood, size & finish, and offers to send the summary on WhatsApp for a real quote. | AI shows **approved ballpark ranges** provided by `<OWNER>` with a clear "rough estimate only" disclaimer. | _Pending `<OWNER>`_ |
| **C2** | **Bilingual UX vs. Missing regional language** — `ux-rules` requires one-tap bilingual switching, but the exact `<REGIONAL_LANG>` is not yet confirmed in `intent.md`. | Confirm exact regional language(s) (e.g., Hindi, Marathi, Tamil, Gujarati, etc.) and supply translated labels/service copy. | Launch English-only first, keep the language switcher hook ready for v1.1. | _Pending `<OWNER>`_ |
| **C3** | **Portfolio-first trust vs. Real assets not yet provided** — `ux-rules` forbids fake testimonials/misleading photos, while real project photos, descriptions, and customer reviews haven't been delivered yet. | Pause production launch until `<OWNER>` supplies real photos and verified reviews (use clearly labeled sample cards only in staging/mock). | Launch with a smaller initial set of `<OWNER>`-approved photos and an honest "More recent work available on WhatsApp" state. | _Pending `<OWNER>`_ |
| **C4** | **Minimal data / privacy vs. AI chat transcript persistence** — Storing full chats could help review lead quality, but `intent.md` did not request an inquiry inbox and storing customer details adds privacy responsibility. | **No PII stored** on server — store only anonymous category/handoff counts (`inquiry_logs`); full text goes only to `<OWNER>`'s WhatsApp. | Store full inquiry transcripts with explicit consent notice and retention rule. | _Pending `<OWNER>`_ |
| **C5** | **Fast launch vs. AI abuse/cost control** — Public chat without login makes contacting effortless (`ux-rules`), but exposes backend AI usage to spam/bot costs. | Strict per-IP rate limiting + max message length + graceful WhatsApp fallback when limit hits (default in `R10`). | Add lightweight challenge/verification before opening AI chat. | _Pending `<OWNER>`_ |
| **C6** | **Identity & Contact Details** — `<PROJECT_NAME>`, service area/city, WhatsApp number, phone number, working hours, and free vs. paid site-visit policy are still unconfirmed. | `<OWNER>` provides final values before Stage 3 Build / env configuration. | — | _Pending `<OWNER>`_ |

---

## 7. Areas of Concern & Assigned Owners

| Area of Concern | Primary Owner | Focus |
| --- | --- | --- |
| Portfolio content, real photos, reviews & honesty | `<OWNER>` (Carpenter) | Supplying authentic project photos, descriptions, pricing policy, and verifying trust cues. |
| Brand name, regional language copy & contact hours | `<OWNER>` (Carpenter) | Confirming business name, `<REGIONAL_LANG>`, WhatsApp/phone numbers, and site-visit terms. |
| UX layout, mobile reachability & 5 UI states | `<ENGINEER>` | Enforcing `ux-rules`, touch targets, bilingual switching, and mock fidelity. |
| FastAPI backend, AI prompt grounding & handoff | `<ENGINEER>` | Keeping AI grounded in real services/projects, enforcing no-silent-promises rule, building `wa.me` summary. |
| Security, rate limiting & environment secrets | `<ENGINEER>` | Server-side AI keys, input validation, rate limits (`R9`, `R10`), safe error fallbacks. |
| Docker packaging, SQLite persistence & content updates | `<ENGINEER>` | Reproducible containers, backup/seed workflow when `<OWNER>` sends new photos. |

---

## Gate 2 Checklist

- [ ] `<OWNER>` resolves **C1–C6** and fills in the `<OWNER> Decision` column above.
- [ ] `<OWNER>` approves this `spec.md`.
- [ ] `<OWNER>` approves the visual mock ([mock.html](./mock.html)).
