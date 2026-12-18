"""Replay the frozen test in a separate process. Never tune the live policy here."""

import json
from collections import defaultdict
from dataclasses import replace
from unittest.mock import patch

import policy
from hume_client import Budget, Shared
from studio.session import ROOT, Session


def outcome(turn, scores, config=policy.P2):
    decision = policy.decide(turn, scores, config)
    return decision.edit.key if decision.edit else decision.action


def focus_only(turn, scores):
    (word, share), _, gap = policy.leaders(scores["focus"])
    if share >= policy.P2.focus and gap >= policy.P2.lead and word in turn.words:
        matches = [e.key for e in turn.edits if e.field == policy.field(word)]
        if len(matches) == 1:
            return matches[0]
    return "Clarify"


def summarize(rows, choose):
    choices = [(choose(t, s), target) for t, s, target in rows]
    return {
        "exact": sum(a == y for a, y in choices),
        "correct_proposals": sum("." in a and a == y for a, y in choices),
        "wrong_proposals": sum("." in a and a != y for a, y in choices),
        "readbacks": sum(a == y == "Verify" for a, y in choices),
        "false_readbacks": sum(a == "Verify" and y != a for a, y in choices),
    }


def covered(turn, decision, target):
    # Only the two-edit clarification explicitly names both candidates.
    if decision.action == "Clarify" and len(turn.edits) == 2:
        return target in {e.key for e in turn.edits}
    return bool(decision.edit and decision.edit.key == target)


def cue(row):
    turn, _, target = row
    field = target.split(".")[1]
    return next(w for w in turn.words if policy.field(w) == field)


def leads(row):
    focus = row[1]["focus"]
    return all(focus[cue(row)] > v for word, v in focus.items() if word != cue(row))


def replay():
    session, shared = Session(Budget(0)), Shared(0)
    rows, pairs, runs = [], defaultdict(list), {}
    for cid, meta in session.meta.items():
        if meta["split"] != "Holdout":
            continue
        session.select(cid)
        session.score("", shared, saved=True)
        case = session.case
        run = case.runs[0]
        if not run.scores or len(case.turn.edits) != 2:
            raise ValueError(f"Expected two edits and archived scores for {cid}")
        runs[cid] = run.id
        row = case.turn, run.scores, meta["target"]
        rows.append(row)
        if "." in meta["target"]:
            pairs[meta["pair"]].append(row)
    if len(rows) != 20 or len(pairs) != 6 or shared.used or session.budget.used:
        raise ValueError("Expected the full saved 20-turn comparison")
    corrections = [r for pair in pairs.values() for r in pair]
    shifted = both_top = both_confirmed = 0
    for a, b in pairs.values():
        if a[0] != b[0] or cue(a) == cue(b):
            raise ValueError("Expected identical order context with different targets")
        shifted += all(
            x[1]["focus"][cue(x)] > y[1]["focus"][cue(x)] for x, y in ((a, b), (b, a))
        )
        both_top += leads(a) and leads(b)
        both_confirmed += all(outcome(t, s) == y for t, s, y in (a, b))

    # Run only in this offline CLI, never in the serving process. Restore the
    # module constant after each comparison, including on error.
    floors = {}
    for percent in (25, 29, 30, 35, 40, 60):
        with patch.object(policy, "CLAIM_REPAIR_MIN", percent / 100):
            floors[percent] = summarize(rows, outcome)
    questions = {}
    for percent in (60, 20, 15, 10):
        config = replace(policy.P2, query=percent / 100)
        questions[percent] = summarize(rows, lambda t, s, c=config: outcome(t, s, c))

    return {
        "runs": runs,
        "coverage": {
            "text": sum(covered(t, policy.baseline(t), y) for t, _, y in corrections),
            "audio": sum(
                covered(t, policy.decide(t, s, policy.P2), y) for t, s, y in corrections
            ),
            "total": len(corrections),
        },
        "pairs": {
            "shifted": shifted,
            "both_top": both_top,
            "both_confirmed": both_confirmed,
            "total": len(pairs),
        },
        "word_hits": sum(map(leads, corrections)),
        "focus_only": summarize(rows, focus_only),
        "correction": floors,
        "question": questions,
    }


if __name__ == "__main__":
    path = ROOT / "results/diagnostics.json"
    path.write_text(json.dumps(replay(), indent=2) + "\n")
    print(f"Wrote {path.name} using saved responses only.")
