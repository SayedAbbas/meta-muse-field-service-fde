"""Score model predictions against held-out labels; no GPU dependency."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

KEYS = {"asset_id", "signals", "vibration_mm_s", "bearing_temp_c"}
SIGNALS = {"seal_leak", "vibration_reported", "bearing_temperature_reported", "motor_trip"}


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def valid(value: object) -> bool:
    if not isinstance(value, dict) or set(value) != KEYS:
        return False
    if value["asset_id"] is not None and not isinstance(value["asset_id"], str):
        return False
    signals = value["signals"]
    if not isinstance(signals, list) or len(set(map(str, signals))) != len(signals) or not all(isinstance(s, str) and s in SIGNALS for s in signals):
        return False
    for key in ("vibration_mm_s", "bearing_temp_c"):
        if value[key] is not None and (isinstance(value[key], bool) or not isinstance(value[key], (int, float))):
            return False
    if ("vibration_reported" in signals) != (value["vibration_mm_s"] is not None):
        return False
    if ("bearing_temperature_reported" in signals) != (value["bearing_temp_c"] is not None):
        return False
    return True


def score(gold: list[dict], predictions: list[dict]) -> dict:
    expected = {i: json.loads(row["messages"][-1]["content"]) for i, row in enumerate(gold)}
    by_index = {row["index"]: row["raw"] for row in predictions}
    if len(by_index) != len(predictions) or set(by_index) != set(expected):
        raise ValueError("Predictions must contain exactly one result per gold index")
    parsed, exact, signals_correct, unsupported = 0, 0, 0, 0
    for i, target in expected.items():
        try:
            actual = json.loads(by_index[i])
        except (json.JSONDecodeError, TypeError):
            continue
        if not valid(actual):
            continue
        parsed += 1
        exact += int(actual == target or {**actual, "signals": sorted(actual["signals"])} == target)
        signals_correct += int(set(actual["signals"]) == set(target["signals"]))
        unsupported += int((actual["asset_id"] is not None and actual["asset_id"] != target["asset_id"]) or
                           bool(set(actual["signals"]) - set(target["signals"])) or
                           actual["vibration_mm_s"] not in (None, target["vibration_mm_s"]) or
                           actual["bearing_temp_c"] not in (None, target["bearing_temp_c"]))
    n = len(expected)
    return {"n": n, "schema_valid_rate": parsed / n, "exact_match_rate": exact / n,
            "signal_match_rate": signals_correct / n, "unsupported_fact_rate": unsupported / n}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", type=Path, default=Path(__file__).parent / "data" / "test.jsonl")
    parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(score(read_jsonl(args.gold), read_jsonl(args.predictions)), indent=2))
