#!/usr/bin/env python3
"""PreToolUse hook (Edit|Write) that blocks edits to test files when LOCK_TESTS=1.

Exits with code 2 and a clear stderr message when blocked.
Reads hook JSON payload from stdin (tool_name, tool_input.file_path / path).
"""

from __future__ import annotations

import json
import os
import re
import sys

TEST_PATH_PATTERNS = re.compile(
    r"(^|/)(tests?|__tests__|evals)(/|$)"
    r"|(^|/)test_[^/]+\.py$"
    r"|[^/]+\.(test|spec)\.(ts|tsx|js|jsx)$",
    re.IGNORECASE,
)


def is_test_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return bool(TEST_PATH_PATTERNS.search(normalized))


def main() -> int:
    if os.getenv("LOCK_TESTS") != "1":
        return 0

    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    tool_input = payload.get("tool_input") or {}
    target = str(
        tool_input.get("file_path")
        or tool_input.get("path")
        or tool_input.get("TargetFile")
        or ""
    )

    if target and is_test_path(target):
        print(
            f"BLOCKED (LOCK_TESTS=1): Refusing to edit test file '{target}'. "
            "Fix the implementation code so the locked failing test passes without altering tests.",
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
