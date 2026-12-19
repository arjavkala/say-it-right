"""Read-only views of the original, archived P2 experiment."""

import csv
from dataclasses import asdict, replace
from statistics import median

from candidates import CARTS, parse
from policy import P2, baseline, decide

PAIR = ("53520", "53958")


def basket(cart, decision):
    """Preview the change without changing either the session or the order."""
    if not decision or not decision.edit:
        return None
    edit = decision.edit
    result = list(cart)
    idx = "AB".index(edit.line)
    result[idx] = replace(result[idx], **{edit.field: edit.new})
    return {"items": list(map(str, result)), "total": sum(x.quantity for x in result)}


def spoken_question(cart, decision):
    """Conversational rendering for the demo. Preserve the archived policy prompt."""
    edit = decision.edit
    if not edit:
        return decision.prompt
    idx = "AB".index(edit.line)
    item, kept = cart[idx], cart[1 - idx]
    if edit.field == "product":
        new_item = replace(item, product=edit.new)
        return (
            f"Switch the {item} to {new_item} and keep the {kept}, or something else?"
        )
    if edit.field == "size":
        return f"Make the {item} {edit.new} and keep the {kept}, or something else?"
    return decision.prompt


def public_examples(session):
    """Compare the same focus question outside the order domain, without cart edits."""
    from hume_client import Budget, Shared
    from studio.evaluate import assess
    from studio.session import Session, b64

    replay = Session(Budget(0))
    rows = []
    for cid, meta in replay.meta.items():
        if meta["source"] not in ("Edinburgh", "E-VOC"):
            continue
        replay.select(cid)
        replay.score("", Shared(0), saved=True)
        case = replay.case
        row = assess(case, meta)
        if not row["scores"]:
            raise ValueError("Could not verify the saved listening examples.")
        rows.append(
            {
                "clip": cid,
                "audio": "data:audio/wav;base64," + b64(case.clip.data),
                "text": meta["text"],
                "source": meta["source"],
                "condition": meta["original"].removesuffix(".wav").split("-")[-1]
                if meta["source"] == "Edinburgh"
                else None,
                "top": row["top"],
                "probability": row["first"][1],
                "plurality": row["plurality"],
                "match": row["vote_match"],
            }
        )
    session.exposed.update(session.meta[r["clip"]]["sha256"] for r in rows)
    return rows


def example(session, revealed):
    """Use a separate zero-budget session. No scores cross the boundary before reveal."""
    from hume_client import Budget, Shared
    from studio.evaluate import selected
    from studio.session import Session, b64

    studio = Session(Budget(0))
    demo = {"takes": [], "revealed": revealed}
    for cid in PAIR:
        studio.select(cid)
        case = studio.case
        audio = case.clip
        take = {
            "audio": "data:audio/wav;base64," + b64(audio.data),
            "duration": audio.duration,
            "peaks": audio.peaks,
            "clip": cid,
        }
        demo["takes"].append(take)
        demo["text"] = case.inputs["text"]
        if not revealed:
            continue
        studio.score("", Shared(0), saved=True)
        run = selected(case)
        if not run or not run.scores:
            raise ValueError("The saved pair could not be verified. Try another clip.")
        take.update(scores=run.scores, run=run.id, carts={})
        for key, cart in CARTS.items():
            turn = parse(demo["text"], cart)
            if turn.words != case.turn.words:
                raise ValueError("The listener questions have changed.")
            decision = decide(turn, run.scores, P2)
            take["carts"][key] = {
                "decision": asdict(decision),
                "basket": basket(cart, decision),
                "spoken": spoken_question(cart, decision),
                "text": baseline(turn).prompt,
            }
    if revealed:
        session.exposed.update(studio.clips[cid].sha for cid in PAIR)
    return demo


def timing(rows, path):
    """Only join the logged live measurements to the exact matching saved runs."""
    if len(rows) != 20 or not path.is_file():
        return None
    with path.open(newline="") as f:
        times = {(r["clip"], r["run"]): int(r["latency_ms"]) for r in csv.DictReader(f)}
    if len(times) != len(rows) or set(times) != {(r["clip"], r["run"]) for r in rows}:
        return None
    if any(r["policy"] != "P2" or not r["outcome"] for r in rows):
        return None
    values = sorted(times.values())
    return {
        "median": median(values),
        "p95": values[18],
        "tokens": sum(r["tokens"] for r in rows),
        "ms": {cid: ms for (cid, _), ms in times.items()},
    }
