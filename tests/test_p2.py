"""The candidate policy changes one ambiguity gate. No target reaches the policy."""

import pytest

from candidates import CARTS, parse
from policy import P2, PRIMARY, baseline, decide


def decision(text="I asked for two large coffees", **kwargs):
    t = parse(text, CARTS["A"])
    s = {
        "clear": 0.9,
        "repair": 0.4,
        "query": 0.15,
        "hesitate": 0.12,
        "focus": {"large": 0.7, "two": 0.2, "coffees": 0.1},
        **kwargs,
    }
    return decide(t, s, P2)


def test_prior_claim():
    t = parse("I asked for two large coffees", CARTS["A"])
    assert baseline(t).action == "Clarify"
    s = {
        "clear": 0.9,
        "repair": 0.3,
        "query": 0.15,
        "hesitate": 0.12,
        "focus": {"large": 0.6, "two": 0.3, "coffees": 0.1},
    }
    assert decide(t, s, PRIMARY).action == "Clarify"
    assert decide(t, s, P2).edit.key == "B.size.large"
    s["focus"] = {"two": 0.6, "large": 0.3, "coffees": 0.1}
    assert decide(t, s, P2).edit.key == "A.quantity.2"
    assert decide(t, s, P2).rule == "P2.8"


@pytest.mark.parametrize(
    "values,action",
    [
        ({"repair": 0.299}, "Clarify"),
        ({"query": 0.4}, "Clarify"),
        ({"hesitate": 0.4}, "Clarify"),
        ({"clear": 0.74}, "Repeat"),
        ({"query": 0.6}, "Verify"),
        ({"hesitate": 0.55}, "Clarify"),
        ({"focus": {"coffees": 0.95, "large": 0.05}}, "Clarify"),
        ({"focus": {"large": 0.6, "other": 0.31, "two": 0.09}}, "Clarify"),
        ({"focus": {"large": 0.5, "two": 0.5}}, "Clarify"),
        ({"focus": {"unclear": 0.7, "large": 0.3}}, "Clarify"),
        ({"focus": {"two": 0.59, "unclear": 0.21, "large": 0.2}}, "Clarify"),
    ],
)
def test_gates(values, action):
    d = decision(**values)
    assert d.action == action and d.edit is None


@pytest.mark.parametrize(
    "text,action",
    [
        ("two large coffees", "Clarify"),
        ("change line B to large", "Clarify"),
        ("I asked for three large coffees", "Clarify"),
        ("I asked for one large coffee", "Verify"),
        ("Did I order two large coffees?", "Verify"),
        ("I asked for two large coffees and one tea", "Clarify"),
        ("I asked for two large lattes", "Analysis only"),
    ],
)
def test_specific_scope(text, action):
    assert decision(text).action == action


def test_frozen_replay(monkeypatch):
    from studio.evaluate import metrics
    from tools.benchmark import benchmark

    monkeypatch.delenv("ORDER_SET", raising=False)
    rows, swapped = benchmark("Holdout")
    assert len(rows) == 20 and len({r["run"] for r in rows}) == 20
    assert metrics(rows)["outcomes"] == {
        "P2 win": 6,
        "B1 win": 0,
        "Both correct": 4,
        "Both missed": 10,
    }
    corrections = [r for r in rows if "." in r["target"]]
    assert len(corrections) == 12
    assert [
        sum(r[k] for r in corrections) for k in ("b1_hit", "p1_hit", "audio_hit")
    ] == [0, 2, 6]
    assert all(r["audio_hit"] for r in rows if r["audio_edit"])
    assert len(swapped) == 12 and not any(r["swapped_hit"] for r in swapped)
    assert sum(r["audio_hit"] for r in benchmark("Demo")[0]) == 7


def test_blind_and_split_isolation(monkeypatch):
    from hume_client import Budget, Shared
    from studio.session import Session

    monkeypatch.delenv("ORDER_SET", raising=False)
    s = Session(Budget(0))
    shared = Shared(0)
    s.score("", shared, True)
    s.mode = "Label"
    with pytest.raises(ValueError):
        s.replay_holdout(shared)
    assert "reports" not in s.view(False, shared)
    s.mode = "Explore"
    current = s.current
    s.replay_holdout(shared)
    s.replay_holdout(shared)
    assert s.current == current and shared.used == 0
    s.select("53520")
    s.select("53520", dict(s.case.inputs, cart="A"))
    d = s.view(False, shared)
    assert d["row"]["split"] == "Edited" and not d["row"]["target"]
    assert len(d["reports"]["New voices"]["rows"]) == 20
    assert len(d["reports"]["Other reviews"]["rows"]) == 2
    assert all(len(c.runs) == 1 for c in s.cases.values())
    s.mode = "Label"
    assert s.view(False, shared)["unblinded"]
