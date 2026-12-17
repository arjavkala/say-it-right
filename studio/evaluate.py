"""Build a single selected-row table for both the screen and CSV."""

import csv
import io
import json
from collections import Counter, defaultdict
from dataclasses import asdict

from hume_client import VERSION
from policy import P2, PRIMARY, decide, leaders, rank
from studio import p3


def selected(case):
    return next(
        (r for r in case.runs if r.scores), case.runs[-1] if case.runs else None
    )


def assess(case, meta, config=P2):
    run = selected(case)
    original = case.labels[0] if case.labels else {}
    scores = run.scores if run else None
    b = case.b
    p = decide(case.turn, scores, config) if scores else None
    reference = decide(case.turn, scores, PRIMARY) if scores else None
    version = "P2" if config.contextual else "P1"
    extended = "contrast" in case.query["questions"]
    if extended:
        if config != P2:
            raise ValueError("P3 comparison requires the frozen P2 reference.")
        version, prior = "P3", p
        p = p3.decide(case.turn, scores) if scores else None
    if scores:
        first, second, gap = leaders(scores["focus"])
        top = first[0] if gap else "unclear"
    else:
        first = second = gap = top = None
    # A fixture's private target only applies to its original reviewed inputs.
    canonical = case.canonical
    target = meta.get("target") if canonical and b else None
    votes = meta.get("votes", {}) if canonical else {}
    popular = Counter(votes).most_common()
    plural = popular[0][0] if popular else None
    if len(popular) > 1 and popular[0][1] == popular[1][1]:
        plural = "Tie"

    def result(d):
        if not (p and b and target):
            return None
        return (d.edit.key if d.edit else d.action) == target

    both = (result(b), result(p))
    winner = version if config in (P2, PRIMARY) else "Experiment"
    outcome = {
        (True, True): "Both correct",
        (False, False): "Both missed",
        (False, True): f"{winner} win",
        (True, False): "B1 win",
    }.get(both)
    error = run.error if run else "Not scored"
    agreement_reason = error or (
        "Missing label"
        if not original
        else "Unblinded"
        if not original["blind"]
        else ""
    )
    exclusion = error or (
        "Analysis only" if not b else "Unknown target" if not target else ""
    )
    revision = case.labels[-1] if original else {}
    action_match = (
        (
            p.action == original["action"]
            and (not p.edit or p.edit.line == original["line"])
        )
        if p and original and b
        else None
    )
    policy = (
        version
        if config in (P2, PRIMARY)
        else f"{version} experiment {config.focus}/{config.lead}"
    )
    return {
        "snapshot": case.id,
        "clip": case.clip.id,
        "pair": meta.get("pair", "") if canonical else "",
        "source": meta["source"],
        "split": "Edited"
        if not canonical and meta["split"] == "Holdout"
        else meta["split"],
        "duration": round(case.clip.duration, 3),
        "short": case.clip.duration < 5,
        "run": run.id if run else "",
        "origin": run.origin if run else "",
        "tokens": run.tokens if run else None,
        "latency_ms": run.latency if run else None,
        "question": p3.VERSION if extended else VERSION,
        "policy": policy,
        "baseline_policy": "B1",
        "label_id": original.get("id"),
        "label_revision": revision.get("revision"),
        "blind": original.get("blind"),
        "reviewer_focus": original.get("focus"),
        "reviewer_action": original.get("action"),
        "reviewer_line": original.get("line"),
        "revised_focus": revision.get("focus"),
        "revised_action": revision.get("action"),
        "revised_line": revision.get("line"),
        "target": target,
        "b1": b.action if b else None,
        "b1_edit": b.edit.key if b and b.edit else None,
        "b1_rule": b.rule if b else None,
        "b1_id": f"{case.id}-B1" if b else None,
        "p1_id": f"{case.id}-{run.id}-P1" if p else None,
        "p1_action": reference.action if reference else None,
        "p1_rule": reference.rule if reference else None,
        "p1_edit": reference.edit.key if reference and reference.edit else None,
        **(
            {
                "p2_action": prior.action if prior else None,
                "p2_rule": prior.rule if prior else None,
                "p2_edit": prior.edit.key if prior and prior.edit else None,
                "p2_hit": result(prior),
            }
            if extended
            else {}
        ),
        "audio_id": f"{case.id}-{run.id}-{policy}" if p else None,
        "audio_edit": p.edit.key if p and p.edit else None,
        "action": p.action if p else "Failed" if run else "Unscored",
        "rule": p.rule if p else "",
        "reason": p.reason if p else error,
        "top": top,
        "first": first,
        "second": second,
        "gap": gap,
        "focus_match": top == original["focus"] if original and scores else None,
        "action_match": action_match,
        "action_only_match": p.action == original["action"]
        if p and original and b
        else None,
        "outcome": outcome,
        "b1_hit": both[0],
        "p1_hit": result(reference),
        "audio_hit": both[1],
        "votes": votes,
        "plurality": plural,
        "vote_match": top == plural if top and plural and plural != "Tie" else None,
        "agreement_exclusion": agreement_reason,
        "comparison_exclusion": exclusion,
        "errors": [r.error for r in case.runs if r.error],
        "scores": scores,
        "baseline": asdict(b) if b else None,
        "decision": asdict(p) if p else None,
    }


def rate(items):
    items = [v for v in items if v is not None]
    return (
        f"{sum(items)}/{len(items)} · {sum(items) / len(items):.0%}" if items else "N/A"
    )


def metrics(rows, version=None):
    version = version or (rows[0]["policy"].split()[0] if rows else "P2")
    winner = (
        "Experiment" if any(" experiment " in r["policy"] for r in rows) else version
    )
    blind = [r for r in rows if r["blind"]]
    valid = [r for r in rows if r["outcome"]]
    corrections = [r for r in valid if "." in r["target"]]
    controls = [r for r in valid if "." not in r["target"]]
    pairs = defaultdict(list)
    for r in valid:
        if r["pair"]:
            pairs[r["pair"]].append(r)
    m = {
        "Blind focus": rate(r["focus_match"] for r in blind),
        "Blind action": rate(r["action_only_match"] for r in blind),
        "Blind action + line": rate(r["action_match"] for r in blind),
        "Unblinded focus": rate(r["focus_match"] for r in rows if r["blind"] is False),
        "Unblinded action + line": rate(
            r["action_match"] for r in rows if r["blind"] is False
        ),
        "Short clips · blind focus": rate(
            r["focus_match"] for r in blind if r["short"]
        ),
        "E-VOC plurality": rate(r["vote_match"] for r in rows),
        "Voting ties": sum(r["plurality"] == "Tie" for r in rows),
    }
    for source in sorted({r["source"] for r in rows}):
        m[source + " · blind focus"] = rate(
            r["focus_match"] for r in blind if r["source"] == source
        )
    comparisons = {}
    methods = [("b1", "b1", "b1_hit"), ("p1", "p1_action", "p1_hit")]
    if version == "P2":
        methods.append(("p2", "action", "audio_hit"))
    elif version == "P3":
        methods.extend([("p2", "p2_action", "p2_hit"), ("p3", "action", "audio_hit")])
    for prefix, action, key in methods:
        comparisons[prefix] = {
            "All targets met": rate(r[key] for r in valid),
            "Correct proposals / corrections": rate(r[key] for r in corrections),
            "Wrong / specific proposals": rate(
                not r[key] for r in corrections if r[action] == "Confirm"
            ),
            "Clarifications / corrections": rate(
                r[action] == "Clarify" for r in corrections
            ),
            "Proposals / controls": rate(r[action] == "Confirm" for r in controls),
            "Questions verified / question controls": rate(
                r[key] for r in controls if r["target"] == "Verify"
            ),
            "Both corrections / correction pairs": rate(
                all(r[key] for r in pair)
                for pair in pairs.values()
                if len(pair) == 2 and all("." in r["target"] for r in pair)
            ),
            "Both turns correct / complete pairs": rate(
                all(r[key] for r in pair) for pair in pairs.values() if len(pair) == 2
            ),
        }
        if version == "P3":
            for field in ("quantity", "size", "product"):
                comparisons[prefix][field.title() + " corrections"] = rate(
                    r[key] for r in corrections if f".{field}." in r["target"]
                )
            comparisons[prefix]["Neutral controls clarified"] = rate(
                r[key] for r in controls if r["target"] == "Clarify"
            )
    return {
        "review": m,
        "comparison": comparisons,
        "outcomes": {
            o: sum(r["outcome"] == o for r in valid)
            for o in (f"{winner} win", "B1 win", "Both correct", "Both missed")
        },
    }


def csv_report(rows, report):
    out = io.StringIO(newline="")

    def clean(v):
        if v is None:
            return "N/A"
        if isinstance(v, (list, dict, tuple)):
            return json.dumps(v, ensure_ascii=False)
        if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + v
        return v

    for i, row in enumerate(rows):
        item = {
            "report": report,
            **{
                k: clean(v) for k, v in row.items() if k not in ("baseline", "decision")
            },
        }
        if not i:
            writer = csv.DictWriter(out, fieldnames=item)
            writer.writeheader()
        writer.writerow(item)
    return out.getvalue()


def queue(rows):
    return sorted([r for r in rows if r["run"]], key=rank)
