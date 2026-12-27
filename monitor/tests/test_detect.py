from __future__ import annotations

import json
import sys
from pathlib import Path

MONITOR_DIR = Path(__file__).resolve().parent.parent
if str(MONITOR_DIR) not in sys.path:
    sys.path.insert(0, str(MONITOR_DIR))

from detect import evaluate_snapshot, load_bands_config  # noqa: E402


def test_normal_fixture_stays_ok() -> None:
    bands = load_bands_config(MONITOR_DIR / "bands.yaml")
    snapshot = json.loads((MONITOR_DIR / "fixtures" / "normal.json").read_text(encoding="utf-8"))
    result = evaluate_snapshot(snapshot, bands)
    assert result["overall_band"] == "ok"
    assert result["permitted_action"] == "ok"
    assert result["baseline_window_days"] == 30


def test_spike_fixture_triggers_3sigma_incident() -> None:
    bands = load_bands_config(MONITOR_DIR / "bands.yaml")
    snapshot = json.loads((MONITOR_DIR / "fixtures" / "spike.json").read_text(encoding="utf-8"))
    result = evaluate_snapshot(snapshot, bands)
    assert result["overall_band"] == "incident"
    assert result["permitted_action"] == "rollback_and_draft_intent"
    assert result["metrics"]["error_rate"]["sigma"] > 3.0
    assert result["metrics"]["latency_ms"]["sigma"] > 3.0
    assert result["metrics"]["availability"]["sigma"] > 3.0


def test_minor_blip_logs_only() -> None:
    bands = load_bands_config(MONITOR_DIR / "bands.yaml")
    snapshot = {
        "source": "unit-minor",
        "baseline": {
            "error_rate": [0.01, 0.02, 0.01, 0.02, 0.01, 0.02] * 5,
            "latency_ms": [100] * 30,
            "availability": [0.999] * 30,
        },
        "current": {
            "error_rate": 0.022,  # +1.4 sigma
            "latency_ms": 100,
            "availability": 0.999,
        },
    }
    result = evaluate_snapshot(snapshot, bands)
    assert result["overall_band"] == "minor_blip"
    assert result["permitted_action"] == "log_only"


def test_two_sigma_triggers_read_only_diagnosis() -> None:
    bands = load_bands_config(MONITOR_DIR / "bands.yaml")
    snapshot = {
        "source": "unit-2sigma",
        "baseline": {
            "error_rate": [0.01, 0.02, 0.01, 0.02, 0.01, 0.02] * 5,
            "latency_ms": [100] * 30,
            "availability": [0.999] * 30,
        },
        "current": {
            "error_rate": 0.027,  # +2.4 sigma
            "latency_ms": 100,
            "availability": 0.999,
        },
    }
    result = evaluate_snapshot(snapshot, bands)
    assert result["overall_band"] == "drift_warning"
    assert result["permitted_action"] == "read_only_diagnosis"
