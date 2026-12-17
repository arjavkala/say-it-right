"""Offline comparison and signal checks on the original synthetic orders only."""

import csv
import hashlib
import json

from hume_client import Shared
from studio import p3
from studio.evaluate import assess, csv_report
from studio.session import ROOT, Session


def benchmark():
    studio = Session.original_orders(Shared(0))
    rows = []
    for case in studio.cases.values():
        row = assess(case, studio.meta[case.clip.id])
        if row["split"] != "Demo" or not row["outcome"]:
            raise ValueError("Expected a labeled original order.")
        row["latency_ms"] = None
        rows.append(row)
    rows.sort(key=lambda r: (r["pair"], r["target"]))
    if len(rows) != 12 or len({r["run"] for r in rows}) != 12:
        raise ValueError("Expected 12 distinct runs.")
    by_clip = {r["clip"]: r for r in rows}
    checks = []
    for r in rows:
        case = studio.cases[r["snapshot"]]
        peer = by_clip[studio.partner(case)]
        other = studio.cases[peer["snapshot"]]
        if (
            case.inputs != other.inputs
            or case.query != other.query
            or case.b != other.b
            or case.clip.sha == other.clip.sha
        ):
            raise ValueError("Unmatched comparison.")

        def test(scores):
            d = p3.decide(case.turn, scores)
            return d.edit.key if d.edit else d.action

        # Change only the specified evidence. Keep transcript and cart fixed.
        scores = r["scores"]
        checks.append(
            {
                "clip": r["clip"],
                "pair": r["pair"],
                "target": r["target"],
                "peer": peer["clip"],
                "p2": r["p2_edit"] or r["p2_action"],
                "p3": test(scores),
                "no_contrast": test(
                    {**scores, "contrast": dict.fromkeys(scores["contrast"], 1 / 3)}
                ),
                "no_check": test({**scores, "check": 0}),
                "swap_contrast": test(
                    {**scores, "contrast": peer["scores"]["contrast"]}
                ),
                "swap_check": test({**scores, "check": peer["scores"]["check"]}),
                "swap_all": test(peer["scores"]),
            }
        )
    return rows, checks


if __name__ == "__main__":
    rows, checks = benchmark()
    folder = ROOT / "results"
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:12]
    (folder / "p3-demo.csv").write_bytes(csv_report(rows, "p3-demo-" + digest).encode())
    with (folder / "p3-signals.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=checks[0])
        writer.writeheader()
        writer.writerows(checks)
    print("B1", sum(r["b1_hit"] for r in rows), "/", len(rows))
    for name in list(checks[0])[4:]:
        print(name, sum(r[name] == r["target"] for r in checks), "/", len(rows))
    print("Input tokens", sum(r["tokens"] for r in rows))
