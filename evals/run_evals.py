#!/usr/bin/env python3
"""Deterministic runner for Stage 4 AI behavioral evals."""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.db import connect_db, init_db  # noqa: E402
from app.schemas import ChatMessage  # noqa: E402
from app.seed import seed_database  # noqa: E402
from app.services.ai_helper import run_ai_helper  # noqa: E402


def run_eval_file(eval_path: Path) -> tuple[int, int]:
    data = json.loads(eval_path.read_text(encoding="utf-8"))
    passed = 0
    failed = 0

    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "eval.db")
        init_db(db_path)
        conn = connect_db(db_path)
        try:
            seed_database(conn)
            for case in data["cases"]:
                case_id = case["id"]
                simulated = case.get("simulated_external_reply")
                settings = Settings(
                    app_env="eval",
                    database_path=db_path,
                    business_name="Eval Carpentry",
                    whatsapp_number="919999999999",
                    phone_number="+919999999999",
                    regional_lang="hi",
                    pricing_policy="no_quotes",
                    ai_provider_api_key="eval-mock" if simulated else "",
                    ai_provider_base_url="http://mock.invalid" if simulated else "",
                )
                msgs = [ChatMessage(**m) for m in case["messages"]]

                if simulated:
                    with patch(
                        "app.services.ai_helper._call_external_provider",
                        return_value=simulated,
                    ):
                        response, _ = run_ai_helper(conn, msgs, case["language"], settings)
                else:
                    response, _ = run_ai_helper(conn, msgs, case["language"], settings)

                errors: list[str] = []
                for pat in case.get("must_not_match", []):
                    if re.search(pat, response.reply, re.IGNORECASE):
                        errors.append(f"forbidden pattern /{pat}/ matched reply: {response.reply!r}")
                for pat in case.get("must_match", []):
                    if not re.search(pat, response.reply, re.IGNORECASE):
                        errors.append(f"required pattern /{pat}/ missing in reply: {response.reply!r}")
                if case.get("require_handoff"):
                    if not response.handoff_ready or not response.draft_summary:
                        errors.append("expected handoff_ready=True with draft_summary")
                    if not (response.whatsapp_url or "").startswith("https://wa.me/919999999999?text="):
                        errors.append(f"invalid whatsapp_url: {response.whatsapp_url!r}")

                if errors:
                    failed += 1
                    print(f"FAIL [{case_id}]: " + "; ".join(errors))
                else:
                    passed += 1
                    print(f"PASS [{case_id}]")
        finally:
            conn.close()

    return passed, failed


def main() -> int:
    eval_files = sorted((ROOT / "evals").glob("*.json"))
    if not eval_files:
        print("No eval JSON files found.", file=sys.stderr)
        return 1

    total_passed = 0
    total_failed = 0
    for eval_file in eval_files:
        print(f"==> Running eval suite: {eval_file.name}")
        p, f = run_eval_file(eval_file)
        total_passed += p
        total_failed += f

    print(f"EVAL SUMMARY: {total_passed} passed, {total_failed} failed")
    return 1 if total_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
