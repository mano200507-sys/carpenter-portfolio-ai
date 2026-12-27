# Incident Triage & Close-the-Loop Runbook (Stage 6)

> Run `monitor/detect.py` **outside** the production host so alerts still fire if the server goes down.

## Escalation Bands (`monitor/bands.yaml`)

| Signal | Permitted Action |
| --- | --- |
| `> 1σ` (minor blip) | **Log only** — do not wake AI or humans. |
| `> 2σ` or slow drift | **Read-only diagnosis** and summary report. |
| `> 3σ` (incident) | Run pre-approved `./scripts/rollback.sh` + draft `intent/incident-<SLUG>/intent.md`. |

## Prompt 6.2 — Headless Incident Triage (`> 3σ`)

**Allowed tools (strictly restricted):**
- Read / search files
- `git log` (read-only)
- `./scripts/rollback.sh` (pre-approved by `.claude/hooks/release_gate.py`)
- Write `intent/incident-<SLUG>/intent.md`

**Template (`intent/incident-<SLUG>/intent.md`):**
```markdown
# Incident Intent: <TITLE>

## Problem
<What broke for customers, in plain language>

## Evidence
- Source reading: `monitor/last.json`
- Breached metric(s): <metric, current, baseline mean, sigma>
- Suspected commit(s) from `git log`: <SHA + summary>

## Action taken
- <e.g., Ran ./scripts/rollback.sh <previous_good_sha> and verified /api/health returned ok>

## Open questions
- <Root cause details needing <OWNER> or <ENGINEER> confirmation>
```

## Prompt 6.3 — Close the Loop (after Gate 6 `<OWNER>` review)

1. Add a regression **eval/test** under `evals/` (or `backend/tests/` / `frontend/src/__tests__/`) that catches this failure mode automatically.
2. Propose **one concise line** for `AGENTS.md` under *Things AI Gets Wrong* to prevent a repeat.
3. Feed the reviewed `intent/incident-<SLUG>/intent.md` back into **Stage 1: Plan**.
