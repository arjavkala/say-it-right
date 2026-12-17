import pytest

from candidates import CARTS, Line, parse
from policy import Config, baseline, decide, leaders

A = parse(
    "Just to make sure we get the order right, I asked for two large coffees.",
    CARTS["A"],
)
B = parse(
    "When I placed my order a few minutes ago, I asked for two large teas.", CARTS["B"]
)


def scores(**kwargs):
    return dict(
        {
            "focus": {
                "two": 0.78,
                "large": 0.12,
                "coffees": 0.05,
                "other": 0.03,
                "unclear": 0.02,
            },
            "clear": 0.94,
            "repair": 0.81,
            "query": 0.08,
            "hesitate": 0.1,
        },
        **kwargs,
    )


@pytest.mark.parametrize(
    "turn,word,expected",
    [
        (A, "two", "A.quantity.2"),
        (A, "large", "B.size.large"),
        (B, "teas", "A.product.tea"),
        (B, "large", "B.size.large"),
    ],
)
def test_same_words(turn, word, expected):
    assert baseline(turn).rule == "B1.3"
    before = repr(turn)
    d = decide(turn, scores(focus={word: 0.8, "other": 0.2}))
    assert d.edit.key == expected and d.rule == "P1.6"
    assert "line A" in d.prompt and "line B" in d.prompt and before == repr(turn)


@pytest.mark.parametrize(
    "top,next_score,expected",
    [
        (0.59, 0.22, "Clarify"),
        (0.5, 0.5, "Clarify"),
        (0.60, 0.36, "Clarify"),
        (0.60, 0.30, "Confirm"),
        (0.649, 0.351, "Clarify"),
        (0.65, 0.35, "Confirm"),
    ],
)
def test_gap(top, next_score, expected):
    assert (
        decide(
            A,
            scores(
                focus={"two": top, "other": next_score, "unclear": 1 - top - next_score}
            ),
        ).action
        == expected
    )


@pytest.mark.parametrize(
    "overrides,action",
    [
        ({"clear": 0.74, "query": 0.60}, "Repeat"),
        ({"query": 0.6, "hesitate": 0.55}, "Verify"),
        ({"hesitate": 0.55}, "Clarify"),
        ({"repair": 0.599}, "Clarify"),
        ({"repair": 0.6, "clear": 0.75}, "Confirm"),
        ({"focus": {"other": 0.8, "two": 0.2}}, "Clarify"),
    ],
)
def test_gate_order(overrides, action):
    assert decide(A, scores(**overrides)).action == action


def test_named_line_before_exact_match():
    t = parse(
        "Change line B to two large coffees.",
        (Line(2, "large", "coffee"), Line(2, "small", "coffee")),
    )
    assert baseline(t).edit.key == "B.size.large"
    assert decide(t, scores()).rule == "P1.4"
    assert decide(t, scores(focus={"unclear": 0.7, "large": 0.3})).rule == "P1.5"


@pytest.mark.parametrize(
    "text,action",
    [
        ("two large coffees and three small teas", "Clarify"),
        ("two large", "Clarify"),
        ("two large mochas", "Analysis only"),
        ("make me a coffee", "Analysis only"),
        ("did I order two large coffees?", "Verify"),
        ("IS THAT 2 LARGE COFFEES", "Verify"),
        ("one large coffee", "Verify"),
        ("change line b to large", "Confirm"),
        ("change line a to two", "Confirm"),
        ("two large coffees?", "Confirm"),
    ],
)
def test_parser(text, action):
    t = parse(text, CARTS["A"])
    assert decide(t, scores()).action == action


def test_zero_threshold_and_experiment():
    assert (
        decide(A, scores(focus={"two": 0.5, "large": 0.5}), Config(0, 0)).action
        == "Clarify"
    )
    assert decide(A, scores(), Config(0.79)).action == "Clarify"
    assert decide(A, scores()).action == "Confirm"
    assert leaders({"other": 0.4, "two": 0.7})[2] == 0.3
