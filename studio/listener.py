"""Guided review uses canonical test turns only. Never serialize scores in a checkpoint."""

import random

from policy import P2

VERSION = "orders-q1-p2-v1"


def cohort(session):
    return [cid for cid, m in session.meta.items() if m["split"] == "Holdout"]


def originals(session):
    return {
        c.clip.id: c.labels[0]
        for c in session.cases.values()
        if c.canonical and c.labels and session.meta[c.clip.id]["split"] == "Holdout"
    }


def start(session, checkpoint=None):
    from studio.session import default_input

    ids = cohort(session)
    if (
        not ids
        or session.pending
        or session.development
        or (session.guided and checkpoint is None)
    ):
        raise ValueError("Finish any open pair before starting a listening review.")
    if checkpoint is not None:
        if originals(session):
            raise ValueError(
                "Restore a checkpoint in a fresh session to preserve existing labels."
            )
        restore(session, checkpoint, ids)
    random.SystemRandom().shuffle(ids)
    session.config = P2
    session.guided = ids
    session.mode = "Label"
    done = originals(session)
    first = next((cid for cid in ids if cid not in done), ids[0])
    session.select(first, default_input(session.meta[first]))


def advance(session, event):
    from studio.session import default_input

    if session.case.labels:
        raise ValueError("This recording already has a locked judgment.")
    session.lock(event)
    done = originals(session)
    for cid in session.guided:
        if cid not in done:
            session.select(cid, default_input(session.meta[cid]))
            return


def finish(session, shared):
    if len(originals(session)) != len(session.guided) or session.pending:
        raise ValueError("Finish the listening review before opening the results.")
    session.guided = []
    session.mode = "Explore"
    session.replay_holdout(shared)


def progress(session):
    labels = originals(session)
    return {
        "count": len(labels),
        "total": len(session.guided),
        "checkpoint": {
            "version": VERSION,
            "seen": sorted(
                cid
                for cid in session.guided
                if session.meta[cid]["sha256"] in session.exposed
            ),
            "answers": [
                {
                    "clip": cid,
                    "sha": session.meta[cid]["sha256"],
                    "focus": answer["focus"],
                    "action": answer["action"],
                    "line": answer["line"],
                    "self": not answer["blind"],
                    "notes": answer["notes"],
                }
                for cid, answer in labels.items()
            ],
        },
    }


def restore(session, checkpoint, ids):
    from hume_client import Budget
    from studio.session import Session, default_input

    # Validate the entire file in an isolated session before applying any labels.
    trial = Session(Budget(0))
    seen = set()
    try:
        answers = checkpoint["answers"]
        exposed = checkpoint.get("seen", [])
        if not isinstance(exposed, list) or any(cid not in ids for cid in exposed):
            raise ValueError
        if (
            checkpoint["version"] != VERSION
            or not isinstance(answers, list)
            or len(answers) > len(ids)
        ):
            raise ValueError
        for answer in answers:
            cid = answer["clip"]
            if (
                cid not in ids
                or cid in seen
                or session.meta[cid]["sha256"] != answer["sha"]
                or type(answer["self"]) is not bool
                or not isinstance(answer["notes"], str)
            ):
                raise ValueError
            trial.select(cid)
            trial.lock(answer)
            seen.add(cid)
    except (KeyError, TypeError, ValueError):
        raise ValueError("Use a valid Say It Right listening checkpoint.") from None
    session.exposed.update(session.meta[cid]["sha256"] for cid in exposed)
    for answer in answers:
        cid = answer["clip"]
        session.select(cid, default_input(session.meta[cid]))
        session.lock(answer)
