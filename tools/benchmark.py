"""Recompute both P2 comparisons from verified archives with no API access."""

import csv
import hashlib
import json
import os
from collections import defaultdict

from hume_client import Budget, Shared
from policy import P2, decide
from studio.evaluate import assess, csv_report, metrics
from studio.session import ROOT, Session


def benchmark(split):
    session = Session(Budget(0))
    shared = Shared(0)
    rows = []
    pairs = defaultdict(list)
    for cid, meta in session.meta.items():
        if meta["split"] != split:
            continue
        session.select(cid)
        session.score("", shared, saved=True)
        case = session.case
        row = assess(case, meta, P2)
        if not row["outcome"]:
            raise ValueError(
                f"{cid}: expected a scorable turn, got {row['comparison_exclusion']}"
            )
        rows.append(row)
        pairs[row["pair"]].append((case, row))
    if shared.used or session.budget.used:
        raise RuntimeError("Benchmark must be offline")
    if not rows:
        raise ValueError("Empty evaluation set")
    rows.sort(key=lambda r: (r["pair"], r["target"]))
    swaps = []
    for name, pair in sorted(pairs.items()):
        if len(pair) != 2:
            raise ValueError("Incomplete pair")
        (left, a), (right, b) = pair
        if (
            left.query != right.query
            or left.inputs != right.inputs
            or left.b != right.b
            or left.clip.sha == right.clip.sha
        ):
            raise ValueError("Mismatched pair")
        if "." not in a["target"]:
            continue
        for case, x, y in [(left, a, b), (right, b, a)]:
            # Counterfactual only. Four other audio answers stay with the original clip.
            decision = decide(
                case.turn, {**x["scores"], "focus": y["scores"]["focus"]}, P2
            )
            edit = decision.edit.key if decision.edit else None
            swaps.append(
                {
                    "pair": name,
                    "clip": x["clip"],
                    "target": x["target"],
                    "actual": x["audio_edit"] or x["action"],
                    "donor": y["clip"],
                    "swapped": edit or decision.action,
                    "swapped_hit": edit == x["target"],
                }
            )
    return rows, swaps


def write_reports(folder):
    if os.getenv("ORDER_SET") == "recorded":
        raise ValueError("Run the synthetic benchmark with ORDER_SET=demo.")
    folder.mkdir(parents=True, exist_ok=True)
    for split in ["Demo", "Holdout"]:
        rows, swaps = benchmark(split)
        prefix = "p2-" + split.lower()
        # Local file-read times aren't inference latencies.
        for r in rows:
            r["latency_ms"] = None
        digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[
            :12
        ]
        (folder / (prefix + ".csv")).write_bytes(
            csv_report(rows, prefix + "-" + digest).encode()
        )
        # Publish the diagnostic for the held-out comparison only.
        if split == "Holdout":
            with (folder / (prefix + "-swap.csv")).open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=swaps[0])
                w.writeheader()
                w.writerows(swaps)
        print(
            split,
            metrics(rows)["outcomes"],
            "Correct after focus swap",
            sum(x["swapped_hit"] for x in swaps),
            "/",
            len(swaps),
        )
        print("Input tokens", sum(r["tokens"] for r in rows))


if __name__ == "__main__":
    write_reports(ROOT / "results")
