"""Reconcile the original demo's browser exports against their saved responses."""

import csv
import json

from hume_client import Budget, Shared
from policy import PRIMARY
from studio.evaluate import assess, metrics
from studio.session import ROOT, Session


def test_full_public_replay_without_api_access(monkeypatch):
    monkeypatch.delenv("ORDER_SET", raising=False)
    session = Session(Budget(0))
    shared = Shared(daily=0)
    with (ROOT / "results/live.csv").open() as file:
        exported = list(csv.DictReader(file))
    original = {k for k, m in session.meta.items() if m["split"] != "Holdout"}
    assert len(exported) == len(original) == 20
    assert {r["clip"] for r in exported} == original
    replay = []
    for expected in exported:
        cid = expected["clip"]
        session.select(cid)
        session.score("", shared, saved=True)
        actual = assess(session.case, session.meta[cid], PRIMARY)
        assert actual["origin"] == "Saved API"
        assert actual["scores"] == json.loads(expected["scores"])
        for name in ("run", "snapshot", "action", "rule", "top", "gap", "tokens"):
            assert str(actual[name]) == expected[name]
        replay.append(actual)
    assert session.budget.used == shared.used == 0
    result = metrics(replay)
    assert result["review"]["Blind focus"] == "N/A"
    assert result["review"]["E-VOC plurality"] == "3/4 · 75%"
    assert result["outcomes"] == {
        "P1 win": 0,
        "B1 win": 0,
        "Both correct": 2,
        "Both missed": 10,
    }
