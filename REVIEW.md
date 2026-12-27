# REVIEW.md — PR Review Policy

Every pull request must complete **three mandatory review passes** before merge. No exceptions.

## Mandatory Review Passes

### 1. Bugs & Regressions
- Does the change break any existing user flow (`portfolio`, `detail`, `ai` handoff) or API contract?
- Are all 5 explicit UI states (`initial`, `in-progress`, `completed`, `empty`, `error`) still handled with a 1–2 tap WhatsApp/Call fallback?
- Are edge cases covered by automated tests (failing-test-first for bug fixes, with `LOCK_TESTS=1` enforced during the fix)?
- Does `./scripts/check.sh` pass cleanly (pytest, ruff, Vitest, ESLint, build, secret scan, AI evals)?

### 2. Security & Privacy
- **Secrets**: Zero hardcoded API keys, tokens, or real contact credentials in `frontend/`, `frontend/dist/`, tests, or committed `.env` files.
- **Auth & Input**: Public endpoints enforce strict Pydantic validation (`422`), rate limiting (`429`), and clean error responses (`503` on upstream failure).
- **PII / Data Leaks**: `inquiry_logs` and server logs must never store raw customer messages, names, phone numbers, or home addresses.
- **Guardrails**: Under Gate 2 `C1` (`no_quotes`), the AI must never quote prices or promise delivery dates, and must never silently send WhatsApp messages without an editable customer review step.
- **Production Gate**: Changes must never weaken `.claude/hooks/lock_tests.py`, `.claude/hooks/release_gate.py`, or the `"production"` approval requirement in `.github/workflows/deploy.yml`.

### 3. Spec & Plan Compliance
- Every change traces back to `intent/portfolio-ai-inquiry/spec.md` (`R1–R10`) and `plan.md`.
- Allowed category enums only: `custom_furniture`, `home_interiors`, `repairs` (query param also allows `all`).
- Portfolio content updates live in `backend/seed/content.json`, never hardcoded in React.
- Customer-facing copy stays centralized in `frontend/src/i18n/copy.ts` (bilingual `en` + regional slot).
- Any rule conflict discovered during review is flagged openly to `<OWNER>` rather than silently resolved.

## Severity Definitions

| Severity | Meaning | Merge Impact |
| --- | --- | --- |
| **Important** | Breaks behavior, leaks secrets/PII, weakens a guardrail/hook, or violates `spec.md` / `ux-rules`. | **Blocks merge** — must be fixed and re-verified before approval. |
| **Nit** | Minor style, naming, or clarity suggestion with zero behavioral/spec impact. | Non-blocking — **max 5 per PR**. |
