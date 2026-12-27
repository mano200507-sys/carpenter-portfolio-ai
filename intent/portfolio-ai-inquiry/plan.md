# Implementation Plan: Portfolio & AI Inquiry Website

> **Stage 3: Build — Prompt 3.2 (Read-Only Plan)** · Status: Draft — awaiting `<ENGINEER>` approval (**Gate 3** before writing code)
>
> - **Source Intent**: [intent.md](./intent.md)
> - **Source Spec**: [spec.md](./spec.md)
> - **Visual Mock**: [mock.html](./mock.html)
> - **Note on pending Gate 2 items (`C1–C6`)**: Defaults use safe, non-destructive placeholders via env vars and clearly labeled seed data (`pricing_policy=no_quotes`, `regional_lang=hi` placeholder slot configurable via env, no PII stored, strict per-IP rate limiting) so `<OWNER>` can swap final values without code rewrites.

---

## 1. Files to Create or Modify

### Backend (`backend/`)
- `backend/requirements.txt` — FastAPI, Uvicorn, Pydantic v2, pytest, httpx, ruff.
- `backend/pyproject.toml` — ruff & pytest config.
- `backend/app/__init__.py`
- `backend/app/config.py` — Environment-driven settings (`APP_ENV`, `DATABASE_URL`, `BUSINESS_NAME`, `SERVICE_AREA`, `WHATSAPP_NUMBER`, `PHONE_NUMBER`, `REGIONAL_LANG`, `PRICING_POLICY`, `AI_PROVIDER_API_KEY`, `AI_RATE_LIMIT_PER_MIN`, `CORS_ORIGINS`).
- `backend/app/db.py` — SQLite connection helper, schema migration/init (`projects`, `services`, `inquiry_logs`).
- `backend/app/schemas.py` — Pydantic request/response models matching `spec.md` §3 (`HealthResponse`, `SiteConfigResponse`, `ProjectItem`, `PortfolioResponse`, `ChatRequest`, `ChatResponse`).
- `backend/app/seed.py` — Idempotent loader reading `backend/seed/content.json` into `services` and `projects`.
- `backend/seed/content.json` — Clearly labeled placeholder services & sample projects (replaceable when `<OWNER>` sends real photos).
- `backend/app/services/ai_helper.py` — Grounded AI inquiry qualifier with provider abstraction (deterministic offline/fallback mode when `AI_PROVIDER_API_KEY` is unset, plus live HTTP adapter hook when configured). Enforces no-price-quotes rule when `PRICING_POLICY=no_quotes` and generates editable plain-text summary + `wa.me` link.
- `backend/app/services/rate_limit.py` — Lightweight in-memory sliding-window per-IP rate limiter for `POST /api/ai/chat`.
- `backend/app/main.py` — FastAPI routes (`/api/health`, `/api/site-config`, `/api/portfolio`, `/api/portfolio/{slug}`, `/api/ai/chat`), CORS, structured error handlers.
- `backend/tests/conftest.py` — Isolated temp SQLite DB fixture and FastAPI `TestClient`.
- `backend/tests/test_api.py` — Unit/integration tests covering health, site-config, portfolio filtering/404, seed idempotency, AI validation (422), rate limiting (429), AI handoff summary + `wa.me` URL, and no-price-promise guardrail.

### Frontend (`frontend/`)
- `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/eslint.config.js`
- `frontend/src/types.ts` — Shared TypeScript interfaces matching `spec.md` §3 and explicit UI state union (`initial | in-progress | completed | empty | error`).
- `frontend/src/api.ts` — Typed fetch client with error normalization and offline detection.
- `frontend/src/i18n/copy.ts` — Centralized English (`en`) and configurable regional language (`local`) copy dictionary.
- `frontend/src/styles/theme.css` — Mobile-first wood/linen palette matching approved `mock.html`, min 44×44px touch targets, zero horizontal overflow.
- `frontend/src/components/Header.tsx` — Brand header + one-tap `EN / Regional` switcher preserving view/filter/chat state.
- `frontend/src/components/StickyContactBar.tsx` — Persistent 1–2 tap `WhatsApp` and `Call Now` actions.
- `frontend/src/components/PortfolioView.tsx` — Category filter chips (`all`, `custom_furniture`, `home_interiors`, `repairs`), project cards, and explicit `in-progress`, `empty`, and `error` states.
- `frontend/src/components/ProjectDetailView.tsx` — Full project view, back button, contact CTAs, plus `empty` (404), `in-progress`, and `error` states.
- `frontend/src/components/AIHelperView.tsx` — Conversational helper, quick starter prompts, typing indicator (`in-progress`), editable summary card (`completed`) with `Send on WhatsApp` & `Call Now`, plus `empty` and `error/offline` fallback.
- `frontend/src/App.tsx` — View switcher (`portfolio`, `detail`, `ai`), state preservation on language toggle, initial config/portfolio load.
- `frontend/src/main.tsx` — React root mount.
- `frontend/src/__tests__/app.test.tsx` — Vitest + Testing Library tests covering `R1–R7` (including all 5 UI states and bilingual toggle preserving context).

### Container / Infrastructure
- `backend/Dockerfile` — Minimal Python 3.12-slim image, non-root user, healthcheck.
- `frontend/Dockerfile` — Multi-stage Node build → lightweight Nginx static server serving built assets and proxying `/api` to `backend`.
- `infra/nginx.conf` — Reverse proxy routing `/api/*` → `backend:8000` and SPA fallback for `/`.
- `compose.yml` — Services `backend` and `frontend`, persistent named volume for SQLite DB, health checks, only required public port exposed.
- `.env.example` — Documents all required env vars with safe placeholder values (no real secrets).

### Independent Verifier (Prompt 3.6)
- `.claude/agents/verifier.md` — Read-only + Bash verifier subagent specification to check `R1–R10` against `spec.md` with zero edits.

---

## 2. Order of Work

1. **Gate 3 Approval**: `<ENGINEER>` reviews and approves this `plan.md`.
2. **Prompt 3.3 — Backend / Core Layer**: Implement `backend/` + seed loader + automated pytest suite; run `pytest` and `ruff`, report exact output.
3. **Prompt 3.4 — Frontend / Client Layer**: Implement `frontend/` matching `mock.html` & `ux-rules` + Vitest suite; run tests, lint, and `npm run build`.
4. **Prompt 3.5 — Containerize / Infrastructure**: Add Dockerfiles, `infra/nginx.conf`, `compose.yml`, `.env.example`; build, start, and smoke-test `/api/health` and SPA routing.
5. **Prompt 3.6 — Independent Verifier**: Create `.claude/agents/verifier.md` and run read-only verification against `spec.md` (`R1–R10`), confirming **zero mismatches** before Stage 4.

---

## 3. Technical Risks & Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| No live AI provider key during local dev / testing | AI chat fails or blocks verification | Implement safe, deterministic rule-based fallback inside `ai_helper.py` when `AI_PROVIDER_API_KEY` is empty, returning grounded qualification questions & summary. |
| Public `/api/ai/chat` abused by bots | Unexpected AI cost or downtime | Enforce max 20 messages, max 800 chars/message (422), and per-IP sliding-window rate limit (429) with graceful WhatsApp/call fallback. |
| Secret leakage into frontend bundle | Compromised API keys | Keep all AI calls and env secrets exclusively on `backend/`; `frontend/` only reads public non-secret values from `GET /api/site-config`. |
| Unconfirmed Gate 2 owner items (`C1–C6`) | Wrong language/number/pricing shown | Drive business name, numbers, regional lang, and pricing policy from env vars and clearly flagged placeholder seed data. |
| SQLite lock / persistence loss on container restart | Portfolio updates lost | Store SQLite DB on a dedicated Docker named volume (`sqlite_data`) with WAL mode enabled and idempotent seeding on startup. |

---

## 4. Rejected Alternatives (and Why)

- **Separate PostgreSQL container for MVP**: Rejected — unnecessary operational overhead for a low-write portfolio site where `<ENGINEER>` updates projects infrequently; SQLite matches `<STACK>` and simplifies backups.
- **Calling AI API directly from React frontend**: Rejected — leaks API keys in the browser bundle and violates `R9`/`R10`.
- **Mandatory user login / server-side chat inbox**: Rejected — adds friction against `ux-rules` fast contact path and stores unnecessary PII before `<OWNER>` requests it (`C4`).
- **Auto-sending WhatsApp via paid Business API in v1**: Rejected — `intent.md` asks for AI to prepare a summary and open WhatsApp/call directly so the customer reviews before sending (`R6`).

---

## 5. Requirement-to-Test Matrix

| Requirement | Automated Test(s) |
| --- | --- |
| **R1** (Landing shows services, portfolio & Call/WhatsApp without modal/login) | `frontend`: `renders landing portfolio and contact CTAs without blocking modal` |
| **R2** (Category filter, empty state & project detail view) | `backend`: `test_portfolio_category_filter`, `test_portfolio_not_found_404`<br>`frontend`: `filters projects by category and opens detail view`, `shows empty state for empty category` |
| **R3** (1–2 tap WhatsApp & Call links on landing, detail & AI handoff) | `frontend`: `renders WhatsApp and Call links across landing, detail, and AI handoff` |
| **R4** (One-tap bilingual toggle preserving view/filter/chat state) | `frontend`: `toggles language without resetting selected category or view`<br>`backend`: `test_ai_chat_rejects_unsupported_language` |
| **R5** (AI helper answers & qualifies with in-progress indicator) | `backend`: `test_ai_chat_returns_qualifying_reply`<br>`frontend`: `shows in-progress indicator while waiting for AI reply` |
| **R6** (Editable summary + pre-filled `wa.me` link & Call before send) | `backend`: `test_ai_chat_builds_handoff_summary_and_wa_url`, `test_ai_never_quotes_prices_under_no_quotes_policy`<br>`frontend`: `allows editing summary and updates WhatsApp href before sending` |
| **R7** (All 5 states + WhatsApp/call fallback on failure/offline) | `frontend`: `renders error/offline state with direct WhatsApp and Call fallback on API failure`, `renders project not-found state on 404` |
| **R8** (SQLite persistence & seed update workflow) | `backend`: `test_seed_is_idempotent_and_persists_projects` |
| **R9** (`/api/health` + no secrets in frontend bundle) | `backend`: `test_health_endpoint`<br>Stage 3 build check: grep `frontend/dist` for secret/key names |
| **R10** (Input validation 422 + rate limiting 429) | `backend`: `test_ai_chat_validation_422`, `test_ai_chat_rate_limit_429` |

---

## Gate 3 Checklist

- [ ] `<ENGINEER>` approves this `plan.md` before **Prompt 3.3 (Backend / Core Layer)** begins.
- [ ] Verifier subagent (`.claude/agents/verifier.md`) reports **zero mismatches** against `spec.md` before Stage 4.
