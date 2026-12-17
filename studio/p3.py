"""Development policy. Only the parsed turn and listener scores reach decide()."""

import hashlib
import math
from dataclasses import replace

import hume_client as api
from candidates import field
from policy import P2, confirm, leaders, verify
from policy import decide as previous

VERSION = "Q2"
MIN_CHECK = 0.60
MIN_CONTRAST = 0.50
MIN_LEAD = 0.20


def questions(base, turn):
    """Keep Q1 verbatim, then compare the spoken number and size in context."""
    if not turn.eligible or turn.issue or len(turn.words) != 3:
        raise ValueError("Q2 needs a complete order phrase.")
    number, size, _ = turn.words
    q = {**base, "questions": dict(base["questions"])}
    q["questions"].update(
        contrast={
            "type": "choice",
            "instructions": f"Listen only to “{number} {size}”. Which word carries stronger contrasting emphasis? Ignore the following noun. If both sound ordinary or equally stressed, choose neither.",
            "criteria": [{"name": k} for k in [number, size, "neither"]],
        },
        count={
            "type": "noul",
            "instructions": f"Does the speaker put a distinct pitch accent on the number “{number}” and then soften the following word “{size}”?",
        },
        rise={
            "type": "noul",
            "instructions": "Does the pitch of the voice rise at the very end of the last word?",
        },
        check={
            "type": "noul",
            "instructions": "Ignoring punctuation, does the speaker sound like they are seeking confirmation from the listener?",
        },
    )
    return q


def fingerprint(clip, query):
    return hashlib.sha256(
        clip.sha.encode() + VERSION.encode() + api.encode(query)
    ).hexdigest()


def validate(raw, query):
    scores = api.validate(raw, query)

    def probability(p):
        if type(p) not in (float, int) or not 0 <= p <= 1:
            raise ValueError
        return p

    try:
        answers = raw["answers"]
        options = [c["name"] for c in query["questions"]["contrast"]["criteria"]]
        shares = answers["contrast"]["probabilities"]
        if set(shares) != set(options):
            raise ValueError
        contrast = {k: probability(shares[k]) for k in options}
        if not 0.999 <= math.fsum(contrast.values()) <= 1.001:
            raise ValueError
        return {
            **scores,
            "contrast": contrast,
            **{k: probability(answers[k]["noul"]) for k in ("count", "rise", "check")},
        }
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        raise api.Failure("Invalid Q2 listener scores. No scores were used.") from None


def decide(turn, scores):
    """Reconsider only unresolved prior-order claims. Never apply an edit."""
    old = previous(turn, scores, P2)
    fallback = replace(old, rule=old.rule.replace("P2.", "P3."))
    if (
        old.action != "Clarify"
        or not turn.prior_claim
        or turn.issue
        or turn.named
        or len(turn.edits) != 2
        or scores["hesitate"] >= P2.hesitate
    ):
        return fallback

    # Even a decisive local comparison cannot override strong global focus.
    (_, share), _, gap = leaders(scores["focus"])
    if share >= P2.focus and gap >= P2.lead:
        return fallback

    repair, check = scores["repair"], scores["check"]
    if repair < P2.repair:
        if check >= MIN_CHECK and check > repair:
            return replace(
                verify(turn, "P3.9"),
                reason=f"Seeking confirmation scored {check:.1%} and correction {repair:.1%}. "
                "Read back the current order without suggesting a change.",
            )
        return fallback

    if {e.field for e in turn.edits} != {"quantity", "size"}:
        return fallback
    (word, score), _, lead = leaders(scores["contrast"])
    if word not in turn.words[:2] or score < MIN_CONTRAST or lead < MIN_LEAD:
        return fallback
    edit = next(e for e in turn.edits if e.field == field(word))
    return confirm(
        turn,
        edit,
        "P3.10",
        f"Correction scored {repair:.1%}. Comparing number and size, “{word}” "
        f"leads at {score:.1%} by {100 * lead:.1f} points. Ask about the {edit.field}.",
    )
