"""No live requests. All listener selections below are synthetic test inputs."""

import pytest

from hume_client import Budget, Shared
from studio.session import Session
from studio.showcase import example

ZERO = Shared(0)


def event(s, op, **args):
    s.handle(dict(op=op, snapshot=s.current, **args), "", ZERO)


def new():
    return Session(Budget(0))


def test_example_separates_demo_and_report():
    s = new()
    preview = example(s, False)
    assert not s.exposed and all("scores" not in x for x in preview["takes"])
    event(s, "reveal-demo")
    a, b = s.demo["takes"]
    assert a["carts"]["B"]["basket"] == {
        "items": ["2 large teas", "2 small teas"],
        "total": 4,
    }
    assert b["carts"]["B"]["basket"] == {
        "items": ["2 large coffees", "2 large teas"],
        "total": 4,
    }
    assert a["carts"]["B"]["text"] == b["carts"]["B"]["text"]
    for x in (a, b):
        assert x["carts"]["A"]["basket"] is None
        assert x["carts"]["A"]["decision"]["action"] == "Clarify"
    assert not s.view(False, ZERO)["queue"]
    assert len(s.exposed) == 2
    event(s, "reset")
    assert len(s.exposed) == 2
    assert s.budget.used == 0


def test_review_hides_scores_and_locks_original_judgment():
    s = new()
    event(s, "reveal-demo")
    event(s, "review")
    seen = set()
    for i in range(20):
        d = s.view(False, ZERO)
        assert not set(d).intersection(
            ["demo", "reports", "row", "baseline", "queue", "archive"]
        )
        assert d["guided"]["count"] == i
        assert d["clip"] not in seen
        seen.add(d["clip"])
        event(
            s,
            "review-lock",
            focus="large",
            action="Confirm",
            line="B",
            notes="private opinion",
        )
    with pytest.raises(ValueError):
        event(s, "review-lock", focus="other", action="Verify")
    event(s, "review-finish")
    report = s.view(False, ZERO)["reports"]["New voices"]
    assert {r["clip"] for r in report["rows"] if not r["blind"]} == {"53520", "53958"}
    assert "private opinion" not in report["csv"] + report["markdown"]
    assert "Blind · 18 scored orders" in report["markdown"]
    assert "Previously exposed · 2 scored orders" in report["markdown"]
    assert "same line on 1, the other line on 1" in report["markdown"]
    assert (
        "B1 matched the listener’s action and line on 0/2 and P2 on 1/2"
        in report["markdown"]
    )
    assert "Focus, Action or line" in report["markdown"]
    assert all(
        line.count("|") == 14
        for line in report["markdown"].splitlines()
        if line.startswith("|")
    )
    assert len(report["timing"]["ms"]) == 20
    assert report["timing"]["median"] == 705.5
    assert report["timing"]["p95"] == 986
    assert sum(ms <= 750 for ms in report["timing"]["ms"].values()) == 11
    assert all(r["origin"] == "Saved API" for r in report["rows"])
    assert s.budget.used == 0
    event(s, "experiment", focus=0.9, lead=0.3)
    trial = s.view(False, ZERO)["reports"]["New voices"]
    assert trial["timing"] is None and "markdown" not in trial


@pytest.mark.parametrize(
    "op",
    [
        "run",
        "saved",
        "reveal-demo",
        "holdout",
        "explore",
        "review-finish",
        "development",
        "edit",
    ],
)
def test_no_early_reveal(op):
    s = new()
    event(s, "review")
    with pytest.raises(ValueError):
        event(s, op)
    assert s.mode == "Label" and not s.exposed


def test_checkpoint_restores_only_labels():
    s = new()
    event(s, "review")
    first = s.case.clip.id
    event(s, "review-lock", focus="two", action="Clarify", self=True)
    backup = s.view(False, ZERO)["guided"]["checkpoint"]
    answer = backup["answers"][0]
    assert not set(answer).intersection(["target", "pair", "scores", "audio", "run"])
    assert answer["self"] and answer["clip"] == first
    other = new()
    event(other, "review")
    for bad in [
        None,
        {"answers": []},
        {**backup, "answers": [answer, answer]},
        {**backup, "answers": [dict(answer, sha="bad")]},
    ]:
        with pytest.raises(ValueError):
            event(other, "review", checkpoint=bad)
        assert not other.view(False, ZERO)["guided"]["count"]
    event(other, "review", checkpoint=backup)
    assert other.case.clip.id != first
    assert other.view(False, ZERO)["guided"]["checkpoint"] == backup
    with pytest.raises(ValueError):
        event(other, "review", checkpoint=backup)
    assert not other.budget.used


def test_checkpoint_keeps_exposure_of_remaining_clips():
    s = new()
    event(s, "reveal-demo")
    event(s, "review")
    event(s, "review-lock", focus="other", action="Clarify")
    checkpoint = s.view(False, ZERO)["guided"]["checkpoint"]
    other = new()
    event(other, "review", checkpoint=checkpoint)
    assert other.exposed == s.exposed
    assert len(other.exposed) == 2


def test_threshold_experiment_names_stay_distinct_from_frozen_results():
    import csv
    import io

    s = new()
    event(s, "holdout")
    event(s, "experiment", focus=0.61, lead=0.3)
    report = s.view(False, ZERO)["reports"]["New voices"]
    outcomes = report["metrics"]["outcomes"]
    assert "P2 win" not in outcomes
    assert outcomes["Experiment win"] > 0
    assert report["primary"]["outcomes"]["P2 win"] == 6
    rows = list(csv.DictReader(io.StringIO(report["csv"])))
    assert (
        sum(r["outcome"] == "Experiment win" for r in rows)
        == outcomes["Experiment win"]
    )
    assert all("P2 win" != r["outcome"] for r in rows)
    event(s, "experiment", focus=0.6, lead=0.3)
    restored = s.view(False, ZERO)["reports"]["New voices"]
    assert restored["metrics"]["outcomes"] == report["primary"]["outcomes"]
    assert s.budget.used == 0


def test_published_review_link_never_shown_in_label_mode(tmp_path, monkeypatch):
    from studio import session

    monkeypatch.setattr(session, "ROOT", tmp_path)
    s = new()
    assert not s.view(False, ZERO)["published_review"]
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/REVIEW.md").write_text("test")
    assert s.view(False, ZERO)["published_review"] == "test"
    event(s, "review")
    assert "published_review" not in s.view(False, ZERO)


def test_exploratory_checks_are_reproducible_and_do_not_affect_live_policy():
    import json

    import policy
    from studio.session import ROOT
    from tools.diagnostics import replay

    results = replay()
    assert policy.CLAIM_REPAIR_MIN == 0.30
    assert results["pairs"] == {
        "shifted": 6,
        "both_top": 3,
        "both_confirmed": 1,
        "total": 6,
    }
    assert results["coverage"] == {"text": 12, "audio": 12, "total": 12}
    assert results["word_hits"] == 9 and results["focus_only"]["exact"] == 12
    assert results["correction"][30]["exact"] == 10
    assert results["correction"][29]["exact"] == 12
    assert results["question"][15]["false_readbacks"] == 8
    archived = json.loads((ROOT / "results/diagnostics.json").read_text())
    assert json.loads(json.dumps(results)) == archived
    s = new()
    event(s, "holdout")
    part = s.view(False, ZERO)["reports"]["New voices"]
    assert part["diagnostics"]["pairs"] == results["pairs"]
    event(s, "experiment", focus=0.7, lead=0.3)
    assert "diagnostics" not in s.view(False, ZERO)["reports"]["New voices"]


def test_public_audio_is_opt_in_isolated_and_uses_only_archived_scores():
    s = new()
    event(s, "reveal-demo")
    assert "public" not in s.demo
    event(s, "public-examples")
    rows = s.demo["public"]
    assert len(rows) == 8
    assert len(s.exposed) == 10
    human = {r["clip"]: r for r in rows if r["source"] == "Edinburgh"}
    for normal, accent in (("1266", "3487"), ("1656", "7063")):
        assert human[normal]["condition"] == "normal"
        assert human[accent]["condition"] == "accent"
        assert human[normal]["text"] == human[accent]["text"]
        assert human[normal]["top"] == human[accent]["top"]
        assert human[normal]["probability"] < human[accent]["probability"]
    assert sum(r["match"] is True for r in rows) == 3
    assert not s.view(False, ZERO)["reports"] and s.budget.used == 0
    event(s, "review")
    with pytest.raises(ValueError):
        event(s, "public-examples")
    assert "demo" not in s.view(False, ZERO)
