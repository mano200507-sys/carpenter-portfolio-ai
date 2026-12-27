# AGENTS.md — Carpenter Portfolio & AI Inquiry Website

> Read this file at the start of every session. Keep it under one page.
> Source docs: `intent/portfolio-ai-inquiry/{intent.md,spec.md,plan.md}` · UX rules: `.claude/skills/ux-rules/SKILL.md`

## Stack
- **Frontend**: React + Vite + TypeScript (mobile-first responsive CSS)
- **Backend**: FastAPI + Python 3.12 + SQLite
- **Infra**: Docker + Docker Compose (`.env` / `.env.example`)

## Exact Commands (from repo root)
```bash
# Single fail-fast verification (created in Stage 4)
./scripts/check.sh

# Backend
cd backend && pytest -q
cd backend && ruff check .
cd backend && uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend && npm test -- --run
cd frontend && npm run lint
cd frontend && npm run build
cd frontend && npm run dev

# Full stack (Docker)
docker compose up --build -d
docker compose down
```

## Folder Layout
```text
AGENTS.md
REVIEW.md                          # Stage 5 PR review policy
intent/portfolio-ai-inquiry/       # intent.md, spec.md, mock.html, plan.md
backend/                           # FastAPI app, SQLite layer, seed data, pytest tests
frontend/                          # React + Vite UI, components, Vitest tests
infra/ | compose.yml               # Dockerfile(s), compose config, .env.example
.claude/{skills,agents,hooks}/     # Policy skills, verifier agent, guardrails
evals/                             # Stage 4 AI behavioral evals
monitor/                           # Stage 6 deterministic anomaly detection
scripts/{check.sh,rollback.sh}     # Verification & rollback scripts
.github/workflows/{ci,deploy}.yml  # Automated CI & gated production deploy
```

## Conventions
- Keep API contracts in `backend/app/schemas.py` matching `spec.md` §3 exactly.
- Keep all customer-facing copy centralized in `frontend/src/i18n/` (`en` + regional language slot).
- Use explicit UI state types (`initial | in-progress | completed | empty | error`) for data and AI views.
- Use `snake_case` in Python/SQLite/JSON payloads; `camelCase` in TypeScript; `PascalCase` for React components.
- Update portfolio content via `backend/seed/content.json` + loader script (`python -m app.seed`) — never hardcode project lists in React.

## Things AI Gets Wrong (Non-Negotiable Gotchas)
1. **Allowed enums only**: `projects.category` must be strictly `custom_furniture`, `home_interiors`, or `repairs` (query param also allows `all`). Never invent extra categories.
2. **Never leak secrets or PII**: AI provider keys, `WHATSAPP_NUMBER`, and `PHONE_NUMBER` come from env vars on the backend; never hardcode API keys in `frontend/` and never log raw customer messages, names, or addresses in `inquiry_logs` or logs.
3. **Never silently promise prices or send messages**: Until `<OWNER>` resolves Gate 2 `C1`, the AI must **never** quote prices or dates, and must show an editable summary before opening `wa.me` or `tel:`.
4. **Never fabricate testimonials or fake portfolio claims**: Keep sample/seed data clearly marked as placeholder until `<OWNER>` supplies real photos and copy.
5. **All 5 states + contact fallback required**: Every portfolio/detail/AI view must handle `initial`, `in-progress`, `completed`, `empty/not-found`, and `error/offline` with a working 1–2 tap WhatsApp/Call fallback.
