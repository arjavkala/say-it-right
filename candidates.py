"""The only parser. Both policies see this exact immutable interpretation."""

import re
from dataclasses import dataclass

PROMPT = "I have two items in your cart. What would you like me to check?"
FIELDS = ("quantity", "size", "product")
VALUES = {
    "one": 1,
    "two": 2,
    "three": 3,
    "1": 1,
    "2": 2,
    "3": 3,
    "small": "small",
    "large": "large",
    "coffee": "coffee",
    "coffees": "coffee",
    "tea": "tea",
    "teas": "tea",
}


def field(word):
    v = VALUES[word]
    return (
        "quantity"
        if isinstance(v, int)
        else "size"
        if v in ("large", "small")
        else "product"
    )


@dataclass(frozen=True)
class Line:
    quantity: int
    size: str
    product: str

    def __str__(self):
        return f"{self.quantity} {self.size} {self.product}{'s' if self.quantity != 1 else ''}"


CARTS = {
    "A": (Line(1, "large", "coffee"), Line(2, "small", "coffee")),
    "B": (Line(2, "large", "coffee"), Line(2, "small", "tea")),
}


@dataclass(frozen=True)
class Edit:
    line: str
    field: str
    old: int | str
    new: int | str

    @property
    def key(self):
        return f"{self.line}.{self.field}.{self.new}"


@dataclass(frozen=True)
class Turn:
    cart: tuple[Line, ...]
    words: tuple[str, ...] = ()
    edits: tuple[Edit, ...] = ()
    exact: tuple[str, ...] = ()
    explicit: bool = False
    reason: str = ""
    issue: str = ""
    named: str = ""
    prior_claim: bool = False

    @property
    def eligible(self):
        return not self.reason


def neutral(text):
    return " ".join(re.findall(r"[a-z0-9']+", text.lower().replace("’", "'")))


def phrase(s):
    question = False
    named = ""
    for prefix in (
        "just to make sure we get the order right i asked for ",
        "when i placed my order a few minutes ago i asked for ",
        "i asked for ",
        "did i order ",
        "is that ",
    ):
        if s.startswith(prefix):
            question = prefix in ("did i order ", "is that ")
            s = s[len(prefix) :]
            break
    else:
        if m := re.fullmatch(r"change line ([ab]) to (.+)", s):
            named, s = m[1].upper(), m[2]
    words = s.split()
    if not words or any(w not in VALUES for w in words):
        return None
    fields = list(map(field, words))
    if fields != [k for k in FIELDS if k in fields]:
        return None
    if (question and len(words) != 3) or (named and len(words) == 2):
        return None
    return words, named, question


def parse(text, cart=(), *, confirmed=True, single=True, listening=False):
    if listening:
        return Turn((), reason="Listening samples have no order.")
    if not text.strip() or not cart or not confirmed:
        return Turn(
            cart, reason="Confirm a transcript and select a cart for an order decision."
        )
    if not single:
        return Turn(cart, reason="Order decisions require a single speaker.")
    normalized = neutral(text)
    requests = [phrase(s) for s in normalized.split(" and ")]
    if not all(requests):
        return Turn(
            cart,
            reason="Unsupported wording or menu item. Try a quantity, size and coffee or tea.",
        )
    words, named, question = requests[0]
    if len(requests) > 1:
        options = tuple(dict.fromkeys(w for r in requests for w in r[0]))[:3]
        return Turn(cart, options, issue="multiple")
    if not named and len(words) < 3:
        return Turn(cart, tuple(words), issue="missing")
    exact, edits = [], []
    for name, line in zip("AB", cart):
        if named and name != named:
            continue
        diffs = [
            Edit(name, field(w), getattr(line, field(w)), VALUES[w])
            for w in words
            if getattr(line, field(w)) != VALUES[w]
        ]
        if not diffs:
            exact.append(name)
        if len(diffs) == 1:
            edits.extend(diffs)
    return Turn(
        cart,
        tuple(words),
        tuple(edits),
        tuple(exact),
        question,
        named=named,
        prior_claim=bool(re.search(r"\bi asked for ", normalized)),
    )
