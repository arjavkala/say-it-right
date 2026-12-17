"""Run with pytest tests/test_p3.py. Only the original order demos are permitted."""

import csv
import io
import json
from pathlib import Path

import pytest

import hume_client as api
from candidates import CARTS, parse
from studio import p3
from studio.session import FIX, ROOT, Session

ORIGINAL = set("7143 7402 8740 1004 1553 1253 4985 6488 1542 2840 2439 8096".split())


@pytest.fixture(autouse=True)
def originals_only(monkeypatch):
    monkeypatch.delenv("ORDER_SET", raising=False)
    read = Path.read_bytes

    def guarded(path):
        if path.suffix in (".wav", ".mp3"):
            assert path.parent == FIX / "audio" and path.stem in ORIGINAL
        return read(path)

    monkeypatch.setattr(Path, "read_bytes", guarded)
    monkeypatch.setattr(api, "request", lambda *a, **kw: pytest.fail("Live call"))


def test_original_comparison_and_isolation():
    shared = api.Shared(0)
    s = Session(api.Budget(0))
    s.score("", shared, saved=True)
    before = s.view(False, shared)
    s.mode = "Label"
    with pytest.raises(ValueError):
        s.replay_development(shared)
    s.mode = "Explore"
    s.handle({"op": "development", "snapshot": s.current}, "", shared)
    data = s.view(True, shared)
    assert data["development"] and not data["live"] and not data["has_holdout"]
    assert set(s.preview.clips) == set(s.preview.meta) == ORIGINAL
    assert data["snapshot"] != before["snapshot"]
    assert len(data["queue"]) == len({r["run"] for r in data["rows"]}) == 12
    with (ROOT / "results/p2-demo.csv").open() as f:
        old = {r["clip"]: r for r in csv.DictReader(f)}
    rows = {r["clip"]: r for r in data["rows"]}
    for cid, r in rows.items():
        prev = old[cid]
        assert r["question"] == "Q2" and r["policy"] == "P3"
        assert r["origin"] == "Saved API" and r["run"] != prev["run"]
        assert all(r["scores"][k] == v for k, v in json.loads(prev["scores"]).items())
        assert r["p2_rule"] == prev["rule"] and r["p2_action"] == prev["action"]
        assert (r["p2_edit"] or "N/A") == prev["audio_edit"]
        assert r["target"] == prev["target"]
        assert not r["audio_edit"] or r["audio_hit"]
        assert not r["p2_hit"] or r["audio_hit"]
    assert [
        sum(r[k] for r in rows.values()) for k in ("b1_hit", "p2_hit", "audio_hit")
    ] == [2, 7, 11]
    assert rows["7143"]["action"] == "Clarify"
    assert rows["8740"]["audio_edit"] == "A.quantity.2"
    assert rows["7402"]["audio_edit"] == "B.size.large"
    assert {cid for cid, r in rows.items() if r["action"] == "Verify"} == {
        "2840",
        "8096",
    }
    assert all(rows[cid]["action"] == "Clarify" for cid in ("1542", "2439"))
    assert data["metrics"]["comparison"]["p3"]["Quantity corrections"].startswith("1/2")
    assert len(list(csv.DictReader(io.StringIO(data["csv"])))) == 12
    for op in ("run", "upload", "holdout", "experiment", "label", "edit"):
        with pytest.raises(ValueError, match="read-only"):
            s.handle({"op": op, "snapshot": data["snapshot"]}, "", shared)
    s.handle({"op": "close-development", "snapshot": data["snapshot"]}, "", shared)
    assert before["csv"] == s.view(False, shared)["csv"]
    assert s.case.clip.sha in s.exposed
    assert s.budget.used == shared.used == 0


def decision(text="I asked for two large coffees", cart="A", **kwargs):
    return p3.decide(
        parse(text, CARTS[cart]),
        {
            "clear": 0.75,
            "repair": 0.60,
            "query": 0.2,
            "hesitate": 0.1,
            "check": 0.3,
            "focus": {"two": 0.20, "large": 0.35, "coffees": 0.45},
            "contrast": {"two": 0.50, "large": 0.30, "neither": 0.20},
            **kwargs,
        },
    )


@pytest.mark.parametrize(
    ("values", "action"),
    [
        ({"check": 0.6, "repair": 0.599}, "Verify"),
        ({"check": 0.599, "repair": 0.59}, "Clarify"),
        ({"check": 0.98, "repair": 0.58, "hesitate": 0.55}, "Clarify"),
        ({"query": 0.6}, "Verify"),
        ({"clear": 0.749, "check": 0.8}, "Repeat"),
        ({"focus": {"coffees": 0.60, "two": 0.30, "large": 0.10}}, "Clarify"),
        (
            {"focus": {"unclear": 0.75, "two": 0.25}, "repair": 0.5, "check": 0.8},
            "Clarify",
        ),
        ({"contrast": {"two": 0.50, "large": 0.301, "neither": 0.199}}, "Clarify"),
        ({"contrast": {"two": 0.49, "large": 0.26, "neither": 0.25}}, "Clarify"),
        ({"contrast": {"two": 0.2, "large": 0.1, "neither": 0.7}}, "Clarify"),
        ({"text": "I asked for two large teas", "cart": "B"}, "Clarify"),
        ({"text": "two large coffees"}, "Clarify"),
        ({"text": "I asked for two large coffees and three small teas"}, "Clarify"),
        ({"text": "Did I order two large coffees?"}, "Verify"),
        ({"text": "one large coffee"}, "Verify"),
        ({"text": "I asked for two large sodas"}, "Analysis only"),
    ],
)
def test_gates(values, action):
    d = decision(**values)
    assert d.action == action and d.edit is None


def test_same_text_different_delivery():
    assert decision().edit.key == "A.quantity.2"
    assert (
        decision(contrast={"two": 0.2, "large": 0.50, "neither": 0.30}).edit.key
        == "B.size.large"
    )
    assert decision(focus={"large": 0.81, "two": 0.19}).edit.key == "B.size.large"


@pytest.mark.parametrize(
    "name,invalid",
    [
        ("count", {"noul": True}),
        ("check", {"noul": float("nan")}),
        ("rise", {"noul": 1.2}),
        ("contrast", {"probabilities": {"two": 0.95, "large": 0.05}}),
        ("contrast", {"probabilities": {"two": 0.7, "large": 0.5, "neither": 0.1}}),
        ("contrast", {"probabilities": {"two": True, "large": 0, "neither": 0}}),
    ],
)
def test_bad_extended_response(name, invalid):
    c = Session(api.Budget(0), development=True).case
    raw = json.loads((FIX / "responses" / (c.signature + ".json")).read_text())[
        "response"
    ]
    raw["answers"][name] = invalid
    with pytest.raises(api.Failure):
        p3.validate(raw, c.query)


def test_signal_checks_and_sensitivity(monkeypatch):
    from tools.benchmark_p3 import benchmark

    rows, checks = benchmark()
    assert {r["clip"] for r in rows} == ORIGINAL
    assert all(r["b1"] == "Clarify" for r in rows)
    assert [
        sum(r[k] == r["target"] for r in checks)
        for k in (
            "p3",
            "no_contrast",
            "no_check",
            "swap_contrast",
            "swap_check",
            "swap_all",
        )
    ] == [11, 9, 9, 9, 10, 0]
    with monkeypatch.context() as m:
        m.setattr(p3, "MIN_CHECK", 0.65)
        assert sum(r["audio_hit"] for r in benchmark()[0]) == 9
    with monkeypatch.context() as m:
        m.setattr(p3, "MIN_CONTRAST", 0.60)
        assert sum(r["audio_hit"] for r in benchmark()[0]) == 10
