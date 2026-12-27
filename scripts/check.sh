#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "==> [1/6] Backend tests (pytest)"
if [[ -x "backend/.venv/Scripts/pytest.exe" ]]; then
  (cd backend && ./.venv/Scripts/pytest.exe -q)
elif [[ -x "backend/.venv/bin/pytest" ]]; then
  (cd backend && ./.venv/bin/pytest -q)
else
  (cd backend && pytest -q)
fi

echo "==> [2/6] Backend lint (ruff)"
if [[ -x "backend/.venv/Scripts/ruff.exe" ]]; then
  (cd backend && ./.venv/Scripts/ruff.exe check .)
elif [[ -x "backend/.venv/bin/ruff" ]]; then
  (cd backend && ./.venv/bin/ruff check .)
else
  (cd backend && ruff check .)
fi

echo "==> [3/6] Frontend tests (Vitest)"
(cd frontend && npm test -- --run)

echo "==> [4/6] Frontend lint (ESLint)"
(cd frontend && npm run lint)

echo "==> [5/6] Frontend typecheck & production build"
(cd frontend && npm run build)

echo "==> [6/6] Secret scan on frontend/dist"
if grep -rnE "AI_PROVIDER_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY|sk-[A-Za-z0-9]{10,}" frontend/dist/assets/; then
  echo "ERROR: Potential secret leaked in frontend/dist/assets/" >&2
  exit 1
fi

if [[ -f "evals/run_evals.py" ]]; then
  echo "==> [evals] AI behavioral evals"
  if [[ -x "backend/.venv/Scripts/python.exe" ]]; then
    ./backend/.venv/Scripts/python.exe evals/run_evals.py
  elif [[ -x "backend/.venv/bin/python" ]]; then
    ./backend/.venv/bin/python evals/run_evals.py
  else
    python evals/run_evals.py
  fi
fi

if command -v docker >/dev/null 2>&1; then
  echo "==> [docker] Build check"
  docker compose build
else
  echo "==> [docker] SKIPPED (docker CLI not installed on this host)"
fi

echo "ALL CHECKS PASSED"
