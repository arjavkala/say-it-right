"""Pure first-match decision rules. Decisions contain no write operations."""

from dataclasses import dataclass, replace
from decimal import Decimal

from candidates import Edit, field


@dataclass(frozen=True)
class Config:
    focus: float = 0.60
    lead: float = 0.30
    clear: float = 0.75
    query: float = 0.60
    hesitate: float = 0.55
    repair: float = 0.60
    contextual: bool = False


PRIMARY = Config()  # Original P1, retained as the specification reference.
P2 = Config(contextual=True)
CLAIM_REPAIR_MIN = 0.30
ORDER = ("Repeat", "Clarify", "Verify", "Confirm", "Analysis only", "Failed")


@dataclass(frozen=True)
class Decision:
    action: str
    rule: str
    reason: str
    prompt: str = ""
    edit: Edit | None = None


def verify(t, rule):
    lines = [
        f"line {name} has {item}"
        for name, item in zip("AB", t.cart)
        if not t.named or t.named == name
    ]
    readback = ", and ".join(lines)
    return Decision(
        "Verify",
        rule,
        "The customer asked for a check or the order already matches.",
        f"On this order, {readback}. Is that right?",
    )


def describe(t, e):
    before = t.cart["AB".index(e.line)]
    after = replace(before, **{e.field: e.new})
    return f"change line {e.line} from {before} to {after}"


def confirm(t, e, rule, why):
    other = "B" if e.line == "A" else "A"
    return Decision(
        "Confirm",
        rule,
        why,
        f"Should I {describe(t, e)} and keep line {other} as {t.cart['AB'.index(other)]}?",
        e,
    )


def clarify(t, rule, why):
    if t.issue == "multiple":
        q = "Which change should we make first?"
    elif t.issue == "missing":
        q = "Which line do you mean, and what quantity, size and drink would you like?"
    elif len(t.edits) > 1:
        q = "Should I " + " or ".join(describe(t, e) for e in t.edits) + "?"
    else:
        q = "Which detail of your order would you like me to check?"
    return Decision("Clarify", rule, why, q)


def baseline(t):
    if not t.eligible:
        return None
    if t.explicit or t.exact:
        return verify(t, "B1.1")
    if len(t.edits) == 1:
        return confirm(
            t, t.edits[0], "B1.2", "Only one single-field edit fits the words."
        )
    return clarify(
        t,
        "B1.3",
        "Two changes fit the same words."
        if t.edits
        else "The words do not identify one valid change.",
    )


def leaders(shares):
    a, b = sorted(shares.items(), key=lambda x: -x[1])[:2]
    # Preserve exact threshold boundaries such as 0.70 minus 0.40.
    gap = float(Decimal(str(a[1])) - Decimal(str(b[1])))
    return a, b, gap


def decide(t, s, c=PRIMARY):
    """P2 only relaxes the repair veto for a specific, evidenced ambiguity."""
    if not c.contextual:
        return _p1(t, s, c)
    original = _p1(t, s, c)
    unchanged = replace(original, rule=original.rule.replace("P1.", "P2."))
    if not (
        original.action == "Clarify"
        and t.prior_claim
        and len(t.edits) == 2
        and not t.named
        and CLAIM_REPAIR_MIN <= s["repair"] < c.repair
        and s["repair"] > max(s["query"], s["hesitate"])
    ):
        return unchanged

    # Reuse every original gate, including unique, non-conflicting field focus.
    candidate = _p1(t, s, replace(c, repair=CLAIM_REPAIR_MIN))
    if candidate.rule != "P1.6":
        return unchanged
    (word, share), _, gap = leaders(s["focus"])
    return replace(
        candidate,
        rule="P2.8",
        reason=(
            f"“I asked for” references a prior order. “{word}” leads at {share:.1%} "
            f"with a {gap * 100:.1f}-point gap. Correction ({s['repair']:.1%}) "
            f"exceeds both question and hesitation. Confirm the {candidate.edit.field} "
            "before changing anything."
        ),
    )


def _p1(t, s, c):
    if not t.eligible:
        return Decision("Analysis only", "P1.1", t.reason)
    if s["clear"] < c.clear:
        return Decision(
            "Repeat",
            "P1.2",
            "The detail was hard to hear.",
            "Could you repeat that detail a little more clearly?",
        )
    if t.explicit or s["query"] >= c.query or t.exact:
        if s["query"] >= c.query:
            return Decision(
                "Verify",
                "P1.3",
                "The delivery sounds like a question.",
                verify(t, "P1.3").prompt,
            )
        return verify(t, "P1.3")
    (word, score), _, gap = leaders(s["focus"])
    strong = gap > 0 and gap >= c.lead and score >= c.focus and word in t.words
    matched = [e for e in t.edits if strong and e.field == field(word)]
    for condition, why in (
        (t.issue == "multiple", "More than one change was requested."),
        (t.issue == "missing", "The order description is incomplete."),
        (not t.edits, "No single-field edit fits."),
        (
            strong and not matched,
            "The emphasized word conflicts with the possible change.",
        ),
        (s["hesitate"] >= c.hesitate, "The customer sounds hesitant."),
        (s["repair"] < c.repair, "There is too little evidence of a correction."),
    ):
        if condition:
            return clarify(t, "P1.4", why)
    if len(t.edits) == 1:
        return confirm(
            t, t.edits[0], "P1.5", "One valid edit passes the speech checks."
        )
    if len(matched) == 1:
        return confirm(
            t,
            matched[0],
            "P1.6",
            f"Emphasis on “{word}” identifies one {matched[0].field} change.",
        )
    return clarify(t, "P1.7", "No single edit has a clear enough lead.")


def rank(row):
    return (
        ORDER.index(row["action"]),
        row["gap"] if row["gap"] is not None else 1,
        row["clip"],
        row["snapshot"],
    )
