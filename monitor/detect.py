#!/usr/bin/env python3
"""Deterministic anomaly detector for key site metrics (NO AI logic).

Intended to run OUTSIDE the production host so detection still works if the server goes down.
Uses a rolling 30-day baseline (mean & population stddev) and classifies each metric into:
- ok          (<= 1 sigma)
- log_only    (> 1 sigma minor blip)
- read_only_diagnosis (> 2 sigma or slow drift)
- rollback_and_draft_intent (> 3 sigma incident)
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MONITOR_DIR = Path(__file__).resolve().parent
DEFAULT_BANDS_PATH = MONITOR_DIR / "bands.yaml"
DEFAULT_OUTPUT_PATH = MONITOR_DIR / "last.json"

SEVERITY_ORDER = {
    "ok": 0,
    "log_only": 1,
    "read_only_diagnosis": 2,
    "rollback_and_draft_intent": 3,
}


def load_bands_config(path: Path = DEFAULT_BANDS_PATH) -> dict[str, Any]:
    """Minimal stdlib parser for monitor/bands.yaml so the monitor has zero external deps."""
    config: dict[str, Any] = {
        "baseline_window_days": 30,
        "bands": {
            "minor_blip": {"sigma_threshold": 1.0, "action": "log_only"},
            "drift_warning": {"sigma_threshold": 2.0, "action": "read_only_diagnosis"},
            "incident": {"sigma_threshold": 3.0, "action": "rollback_and_draft_intent"},
        },
        "metrics": {
            "error_rate": {"direction": "higher_is_worse", "unit": "ratio"},
            "latency_ms": {"direction": "higher_is_worse", "unit": "ms"},
            "availability": {"direction": "lower_is_worse", "unit": "ratio"},
        },
    }
    if not path.exists():
        return config

    section: str | None = None
    subkey: str | None = None
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.split("#", 1)[0].rstrip()
        if not stripped.strip():
            continue
        indent = len(stripped) - len(stripped.lstrip(" "))
        text = stripped.strip()
        if ":" not in text:
            continue
        key, val = (part.strip() for part in text.split(":", 1))
        if indent == 0:
            if val:
                config[key] = int(val) if val.isdigit() else val
                section = None
                subkey = None
            else:
                section = key
                subkey = None
        elif indent == 2 and section:
            if not val:
                subkey = key
                config.setdefault(section, {}).setdefault(subkey, {})
        elif indent == 4 and section and subkey:
            parsed: Any = val
            try:
                parsed = float(val)
            except ValueError:
                pass
            config[section][subkey][key] = parsed
    return config


def compute_sigma_deviation(
    baseline_values: list[float],
    current_value: float,
    direction: str,
) -> tuple[float, float, float]:
    if not baseline_values:
        raise ValueError("Baseline values cannot be empty")
    mean = statistics.fmean(baseline_values)
    stddev = statistics.pstdev(baseline_values)
    diff = (mean - current_value) if direction == "lower_is_worse" else (current_value - mean)

    if stddev == 0.0:
        if diff <= 0.0:
            return 0.0, mean, stddev
        # Non-zero degradation against a flat baseline is treated as an extreme breach.
        return 99.0, mean, stddev

    sigma = max(0.0, diff / stddev)
    return round(sigma, 3), round(mean, 6), round(stddev, 6)


def detect_slow_drift(baseline_values: list[float], direction: str) -> bool:
    """Detect consistent monotonic drift across the latest 5 baseline points vs earlier half."""
    if len(baseline_values) < 10:
        return False
    early_mean = statistics.fmean(baseline_values[:-5])
    recent_mean = statistics.fmean(baseline_values[-5:])
    stddev = statistics.pstdev(baseline_values[:-5])
    if stddev == 0.0:
        return False
    delta = (early_mean - recent_mean) if direction == "lower_is_worse" else (recent_mean - early_mean)
    return (delta / stddev) >= 1.5


def evaluate_snapshot(
    snapshot: dict[str, Any],
    bands_config: dict[str, Any],
) -> dict[str, Any]:
    window_days = int(bands_config["baseline_window_days"])
    bands = bands_config["bands"]
    metric_specs = bands_config["metrics"]

    results: dict[str, Any] = {}
    overall_action = "ok"
    overall_band = "ok"

    for metric_name, spec in metric_specs.items():
        if metric_name not in snapshot.get("current", {}) or metric_name not in snapshot.get("baseline", {}):
            continue
        series = [float(x) for x in snapshot["baseline"][metric_name][-window_days:]]
        current = float(snapshot["current"][metric_name])
        direction = str(spec["direction"])

        sigma, mean, stddev = compute_sigma_deviation(series, current, direction)
        slow_drift = detect_slow_drift(series, direction)

        if sigma > float(bands["incident"]["sigma_threshold"]):
            band = "incident"
            action = str(bands["incident"]["action"])
        elif sigma > float(bands["drift_warning"]["sigma_threshold"]) or slow_drift:
            band = "drift_warning"
            action = str(bands["drift_warning"]["action"])
        elif sigma > float(bands["minor_blip"]["sigma_threshold"]):
            band = "minor_blip"
            action = str(bands["minor_blip"]["action"])
        else:
            band = "ok"
            action = "ok"

        results[metric_name] = {
            "current": current,
            "baseline_mean": mean,
            "baseline_stddev": stddev,
            "sigma": sigma,
            "slow_drift": slow_drift,
            "direction": direction,
            "unit": spec.get("unit", ""),
            "band": band,
            "action": action,
        }

        if SEVERITY_ORDER[action] > SEVERITY_ORDER[overall_action]:
            overall_action = action
            overall_band = band

    # Guard against NaN / Infinity sneaking into JSON output
    for metric_data in results.values():
        for k in ("current", "baseline_mean", "baseline_stddev", "sigma"):
            if not math.isfinite(float(metric_data[k])):
                metric_data[k] = 0.0

    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "source": snapshot.get("source", "unknown"),
        "baseline_window_days": window_days,
        "overall_band": overall_band,
        "permitted_action": overall_action,
        "metrics": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic anomaly detection.")
    parser.add_argument(
        "--input",
        type=Path,
        default=MONITOR_DIR / "fixtures" / "normal.json",
        help="Path to JSON snapshot containing 30-day baseline and current metric values.",
    )
    parser.add_argument(
        "--bands",
        type=Path,
        default=DEFAULT_BANDS_PATH,
        help="Path to bands.yaml configuration.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path to save latest reading (default: monitor/last.json).",
    )
    args = parser.parse_args()

    bands_config = load_bands_config(args.bands)
    snapshot = json.loads(args.input.read_text(encoding="utf-8"))
    reading = evaluate_snapshot(snapshot, bands_config)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reading, indent=2) + "\n", encoding="utf-8")

    print(
        f"MONITOR RESULT: band={reading['overall_band']} "
        f"action={reading['permitted_action']} saved={args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
