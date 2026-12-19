"""Score exploratory methods against the same synthetic turns, entirely offline."""

import json
from collections import defaultdict
from unittest.mock import patch

import policy
from candidates import CARTS, neutral, parse
from hume_client import questions
from studio.session import ROOT
from tools.benchmark import benchmark
from tools.local_models import (
    QWEN,
    WHISPER,
    acoustic_floor,
    prosody_choice,
    references,
    text_choice,
    text_prompt,
)

FLOORS = (20, 25, 30, 35, 40, 60)
SIGNALS = ("focus", "repair", "query", "hesitate", "clear")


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


def count(predictions, targets):
    pairs = list(zip(predictions, targets, strict=True))
    return {
        "right": sum("." in y and a == y for a, y in pairs),
        "wrong": sum("." in y and "." in a and a != y for a, y in pairs),
        "both": sum("." in y and a == "Clarify" for a, y in pairs),
        "controls": sum("." not in y and "." in a for a, y in pairs),
        "readbacks": sum(a == y == "Verify" for a, y in pairs),
        "false_readbacks": sum(a == "Verify" and a != y for a, y in pairs),
    }


def without(scores, key):
    off = {"repair": 1, "clear": 1, "query": 0, "hesitate": 0}
    if key == "focus":
        options = scores["focus"]
        return {**scores, key: dict.fromkeys(options, 1 / len(options))}
    return {**scores, key: off[key]}


def at_floor(rows, floor):
    # Offline process only. Never patch the policy in a running web app.
    with patch.object(policy, "CLAIM_REPAIR_MIN", floor / 100):
        return [outcome(t, s) for t, s, _ in rows]


def select_floor(training):
    def rank(floor):
        counts = count(at_floor(training, floor), [y for _, _, y in training])
        return counts["wrong"] + counts["controls"], -counts["right"], -floor

    return min(FLOORS, key=rank)


def calibrate(development):
    if len(development) < 2:
        raise ValueError("Need at least two development speakers")
    folds = {}
    all_rows = [row for group in development.values() for row in group]
    for speaker, test in development.items():
        train = [
            row
            for name, group in development.items()
            if name != speaker
            for row in group
        ]
        floor = select_floor(train)
        folds[speaker] = {
            "floor": floor,
            **count(at_floor(test, floor), [y for _, _, y in test]),
        }
    return {"folds": folds, "refit": select_floor(all_rows)}


def asr_check(turn, reviewed, transcript, clean, scores):
    parsed = parse(transcript, turn.cart)
    same_request = clean and questions(transcript, parsed.words) == questions(
        reviewed, turn.words
    )
    fallback = policy.baseline(parsed)
    choice = (
        (fallback.edit.key if fallback.edit else fallback.action)
        if fallback
        else "Analysis only"
    )
    return {
        "same_words": neutral(transcript) == neutral(reviewed),
        "supported": parsed.eligible,
        "same_edits": parsed.edits == turn.edits,
        "replayable": same_request,
        "text": choice,
        "action": outcome(parsed, scores) if same_request else choice,
    }


def row(meta, source):
    case = meta[source["clip"]]
    return (
        parse(case["text"], CARTS[case["script"]]),
        source["scores"],
        source["target"],
    )


def compare(meta, holdout):
    dev = defaultdict(list)
    acoustic_dev = []
    for source in benchmark("Demo")[0]:
        turn, scores, target = row(meta, source)
        dev[meta[source["clip"]]["creator"]].append((turn, scores, target))
        acoustic_dev.append((source["clip"], turn, target))
    calibration = calibrate(dev)
    rows = list(holdout.values())
    if len(rows) != 20 or any(len(t.edits) != 2 for t, _, _ in rows):
        raise ValueError("Expected 20 two-option cases")
    fitted = at_floor(rows, calibration["refit"])
    speech = json.loads((ROOT / "results/local-speech.json").read_text())
    text = json.loads((ROOT / "results/local-text.json").read_text())
    if tuple(speech["model"]) != WHISPER or tuple(text["model"]) != QWEN:
        raise ValueError("Unexpected local model")
    records = speech["recordings"]
    for cid, m in meta.items():
        if m.get("script") and records[cid]["sha256"] != m["sha256"]:
            raise ValueError("Speech archive does not match fixture")
    refs = references(meta.values(), records)
    margin = acoustic_floor(acoustic_dev, records, refs)
    calibration["acoustic_margin"] = margin
    predictions = {}
    for cid, (turn, scores, target), fit in zip(holdout, rows, fitted, strict=True):
        m = meta[cid]
        speech_row = records[cid]
        if m["creator"] in dev:
            raise ValueError("Speaker overlap")
        answer = text["answers"][text_prompt(m["text"], turn)]
        predictions[cid] = {
            "target": target,
            "speaker": m["creator"],
            "script": m["script"],
            "methods": {
                "Text · B1": policy.baseline(turn).action,
                "Text · first edit": turn.edits[0].key,
                "Text · Qwen": text_choice(answer, turn),
                "Acoustic features": prosody_choice(speech_row["features"], turn, refs),
                "Acoustic · margin": prosody_choice(
                    speech_row["features"], turn, refs, margin
                ),
                "Hume · focus only": focus_only(turn, scores),
                "Hume · P2": outcome(turn, scores),
                "Hume · refit": fit,
            },
            "ablations": {key: outcome(turn, without(scores, key)) for key in SIGNALS},
            "asr": {
                mode: asr_check(
                    turn, m["text"], speech_row[mode], mode == "clean", scores
                )
                for mode in ("clean", "noisy")
            },
        }
    return summarize(predictions, calibration, records, text["answers"])


def summarize(predictions, calibration, records, answers):
    items = list(predictions.values())
    targets = [item["target"] for item in items]

    def aggregate(group):
        result = {}
        for name in items[0][group]:
            choices = [r[group][name] for r in items]
            result[name] = count(choices, targets)
            if group == "ablations":
                result[name]["changed"] = sum(
                    c != r["methods"]["Hume · P2"] for c, r in zip(choices, items)
                )
        return result

    asr = {}
    for mode in ("clean", "noisy"):
        checks = [item["asr"][mode] for item in items]
        asr[mode] = {
            key: sum(c[key] for c in checks)
            for key in ("same_words", "supported", "same_edits", "replayable")
        }
        asr[mode]["analysis_only"] = sum(c["action"] == "Analysis only" for c in checks)
        asr[mode]["fallback_replay"] = count([c["action"] for c in checks], targets)
    return {
        "methods": aggregate("methods"),
        "ablations": aggregate("ablations"),
        "asr": asr,
        "calibration": calibration,
        "alignment_failures": sum(not records[cid]["features"] for cid in predictions),
        "invalid_llm_answers": sum(
            a.strip() not in {"A", "B", "C", "D"} for a in answers.values()
        ),
        "predictions": predictions,
    }
