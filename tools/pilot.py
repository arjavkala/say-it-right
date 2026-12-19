"""Aggregate de-identified, order-level pilot outcomes. Never drop timeouts."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median

FIELDS = (
    "order_id",
    "arm",
    "followups",
    "checkout_correct",
    "later_correction",
    "timeout",
    "wrong_proposal",
    "misaccepted",
    "remake",
    "transfer",
    "abandoned",
    "elapsed_ms",
    "handling_cost",
    "inference_cost",
    "rework_cost",
)
FLAGS = FIELDS[3:11]


def read_orders(source):
    reader = csv.DictReader(source)
    if tuple(reader.fieldnames or ()) != FIELDS:
        raise ValueError("Use the exact order-level columns from --template")
    seen = set()
    for line, row in enumerate(reader, 2):
        try:
            if None in row or any(
                not value or not value.strip() for value in row.values()
            ):
                raise ValueError("Incomplete row")
            key = row["order_id"].strip()
            if key in seen or row["arm"] not in {"text", "audio"}:
                raise ValueError("Duplicate order or unknown arm")
            seen.add(key)
            for flag in FLAGS:
                if flag == "checkout_correct" and row[flag] == "unknown":
                    row[flag] = None
                elif row[flag] in {"0", "1"}:
                    row[flag] = int(row[flag])
                else:
                    raise ValueError(f"Invalid {flag}")
            for key in ("followups", *FIELDS[11:]):
                n = (int if key == "followups" else float)(row[key])
                if not math.isfinite(n) or n < 0:
                    raise ValueError("Negative or nonfinite value")
                row[key] = n
            if (row["misaccepted"] and not row["wrong_proposal"]) or (
                row["abandoned"] and row["checkout_correct"]
            ):
                raise ValueError("Conflicting outcomes")
        except ValueError as exc:
            raise ValueError(f"Line {line} — {exc}") from exc
        yield row


def summarize(orders):
    rows = list(orders)
    result = {}
    for arm in ("text", "audio"):
        group = [r for r in rows if r["arm"] == arm]
        if not group:
            raise ValueError(f"Missing {arm} arm")
        n = len(group)
        resolved = [r for r in group if r["checkout_correct"] == 1]
        one = sum(r["followups"] == 1 and not r["later_correction"] for r in resolved)
        elapsed = sorted(r["elapsed_ms"] for r in group)
        cost = math.fsum(r[key] for key in FIELDS[-3:] for r in group)
        result[arm] = {
            "eligible": n,
            "checkout_correct": len(resolved),
            "unknown_checkout": sum(r["checkout_correct"] is None for r in group),
            "one_followup_correct": one,
            "one_followup_rate": one / n,
            "mean_followups": sum(r["followups"] for r in group) / n,
            "median_ms": median(elapsed),
            "p95_ms": elapsed[math.ceil(0.95 * n) - 1],
            "total_cost": cost,
            "cost_per_correct_checkout": cost / len(resolved) if resolved else None,
            **{key: sum(r[key] for r in group) for key in FLAGS[1:]},
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", action="store_true")
    mode.add_argument("--orders", type=Path)
    args = parser.parse_args()
    if args.template:
        print(",".join(FIELDS))
    else:
        try:
            with args.orders.open(newline="") as source:
                print(json.dumps(summarize(read_orders(source)), indent=2))
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
