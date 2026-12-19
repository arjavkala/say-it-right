"""Session-owned snapshots. Only the process-wide quota and public files are shared."""

import asyncio
import base64
import binascii
import csv
import hashlib
import io
import json
import os
import re
import time
import uuid
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path

import hume_client as api
from audio import LIMIT, AudioClip, decode
from candidates import CARTS, PROMPT, Turn, parse
from policy import P2, Decision, baseline, decide
from studio import listener, p3
from studio.evaluate import assess, csv_report, metrics, queue, selected
from studio.showcase import basket, example, public_examples, timing

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures"
CONTEXT_LIMIT = 1000
# Leave room for the frozen question builder's prefix without changing its inputs.
TRANSCRIPT_LIMIT = CONTEXT_LIMIT - (len(api.questions("x", [])["context"]) - 1)


def uid():
    return uuid.uuid4().hex[:12]


def b64(data):
    return base64.b64encode(data).decode()


def samples(*, development=False):
    data = json.loads((FIX / "manifest.json").read_text())
    orders = FIX / "orders.json"
    if development:
        data = [m for m in data if m.get("script") and m["source"] == "Order demo"]
    elif os.getenv("ORDER_SET") == "recorded":
        data = [m for m in data if not m.get("script")] + json.loads(orders.read_text())
        data.sort(key=lambda m: not m.get("script"))
    elif (FIX / "holdout.json").exists():
        data.extend(json.loads((FIX / "holdout.json").read_text()))
    return {
        m["id"]: dict(
            m, split=m.get("split", "Demo" if m.get("script") else "Listening")
        )
        for m in data
    }


@dataclass(frozen=True)
class Run:
    id: str
    snapshot: str
    signature: str
    origin: str
    latency: int
    raw: dict | None = None
    scores: dict | None = None
    error: str = ""

    @property
    def tokens(self):
        return self.raw["received"]["input_tokens"] if self.raw else None


@dataclass
class Case:
    id: str
    clip: AudioClip
    inputs: dict
    turn: Turn
    query: dict
    b: Decision | None
    canonical: bool
    runs: list = field(default_factory=list)
    labels: list = field(default_factory=list)

    @property
    def signature(self):
        client = p3 if "contrast" in self.query["questions"] else api
        return client.fingerprint(self.clip, self.query)


def default_input(meta):
    return {
        "text": meta.get("text", ""),
        "cart": meta.get("script", ""),
        "words": meta.get("words", []),
        "confirmed": bool(meta.get("script")),
        "single": bool(meta.get("script")),
    }


def normalize(data):
    text = " ".join(str(data.get("text", "")).split())
    if len(text) > TRANSCRIPT_LIMIT:
        raise ValueError(
            f"Shorten the transcript to {TRANSCRIPT_LIMIT} characters or fewer."
        )
    # Strip stress annotations and capitalization before generating API context.
    text = re.sub(r"[*_~\[\]{}<>]", "", text)
    text = re.sub(r"\b[A-Z]{2,}\b", lambda m: m[0].lower(), text)
    words = [
        s.strip().lower()
        for s in data.get("words", [])
        if isinstance(s, str) and s.strip()
    ]
    if (
        len(words) > 3
        or len(set(words)) != len(words)
        or any(
            not re.fullmatch("[a-z0-9']{1,36}", s) or s in ("other", "unclear")
            for s in words
        )
    ):
        raise ValueError(
            "Provide up to three distinct words. Other and unclear are included automatically."
        )
    cart = data.get("cart", "")
    if cart not in ("", "A", "B"):
        raise ValueError("Select a valid cart.")
    return {
        "text": text,
        "cart": cart,
        "words": words,
        "confirmed": data.get("confirmed") is True,
        "single": data.get("single") is True,
    }


class Session:
    def __init__(self, budget, *, development=False, live_seconds=300):
        self.budget = budget
        self.live_seconds = max(0, min(300, live_seconds))
        self.development = development
        self.preview = None
        self.guided = []
        self.demo = None
        self.sid = uid()
        self.meta = samples(development=development)
        self.cases = {}
        self.clips = {}
        self.latest = {}
        self.exposed = set()
        self.mode = "Explore"
        self.pending = set()
        self.config = P2
        self.report = uid()
        self.current = ""
        self.select(next(iter(self.meta)))

    @property
    def case(self):
        return self.cases[self.current]

    def select(self, cid, inputs=None):
        meta = self.meta[cid]
        if cid not in self.clips:
            clip = decode(cid, (FIX / "audio" / f"{cid}.wav").read_bytes())
            if clip.sha != meta["sha256"]:
                raise ValueError("Sample checksum mismatch.")
            self.clips[cid] = clip
        clip = self.clips[cid]
        if inputs is None and cid in self.latest:
            self.current = self.latest[cid]
            return
        inputs = normalize(inputs if inputs is not None else default_input(meta))
        listening = meta["source"] in ("Edinburgh", "E-VOC")
        if listening and inputs != default_input(meta):
            raise ValueError("Listening samples use a fixed transcript and word list.")
        turn = parse(
            inputs["text"],
            CARTS.get(inputs["cart"], ()),
            confirmed=inputs["confirmed"],
            single=inputs["single"],
            listening=listening,
        )
        query = api.questions(inputs["text"], turn.words or inputs["words"])
        if self.development:
            query = p3.questions(query, turn)
        if len(query.get("context", "")) > CONTEXT_LIMIT:
            raise ValueError(
                "The request context exceeds 1,000 characters. Shorten the transcript."
            )
        if len(clip.data) + len(api.encode(query)) > LIMIT:
            raise ValueError("Combined audio and questions exceed 25 MB.")
        sid = hashlib.sha256(
            json.dumps(
                [
                    cid,
                    clip.sha,
                    inputs,
                    "menu1",
                    "cart7",
                    p3.VERSION if self.development else api.VERSION,
                ],
                sort_keys=True,
            ).encode()
        ).hexdigest()[:16]
        if sid not in self.cases:
            if len(self.cases) >= 150:
                raise ValueError(
                    "Snapshot limit reached. Export your results and reset."
                )
            case = Case(
                sid,
                clip,
                inputs,
                turn,
                query,
                baseline(turn),
                inputs == default_input(meta),
            )
            for old in self.cases.values():
                hit = selected(old)
                if (
                    hit
                    and hit.scores
                    and old.clip.id == cid
                    and case.signature == hit.signature
                ):
                    case.runs.append(
                        Run(
                            hit.id,
                            sid,
                            case.signature,
                            "Reused · " + hit.origin.split(" · ")[-1],
                            hit.latency,
                            hit.raw,
                            hit.scores,
                        )
                    )
                    self.report = uid()
                    break
            self.cases[sid] = case
        self.current = self.latest[cid] = sid

    def upload(self, event):
        data = event["data"]
        if len(data) > 4 * ((LIMIT + 2) // 3):
            raise ValueError("Maximum file size is 25 MB.")
        try:
            raw = base64.b64decode(data, validate=True)
        except binascii.Error:
            raise ValueError("Could not read the upload.") from None
        if (
            sum(len(c.data) for c in self.clips.values() if c.owner) + len(raw)
            > 80_000_000
        ):
            raise ValueError("Session audio limit reached. Export and reset first.")
        cid = uid()[:8]
        clip = decode(cid, raw, self.sid)
        self.clips[cid] = clip
        self.meta[cid] = {
            "id": cid,
            "source": "Upload",
            "split": "Private",
            "rights": "Session only",
        }
        self.select(cid)

    def partner(self, case):
        pair = self.meta[case.clip.id].get("pair")
        return next(
            (
                m["id"]
                for m in self.meta.values()
                if pair
                and case.canonical
                and m.get("pair") == pair
                and m["id"] != case.clip.id
            ),
            None,
        )

    def lock(self, event):
        c = self.case
        focus = event.get("focus")
        action = event.get("action", "") if c.b else ""
        line = event.get("line", "") if action == "Confirm" else ""
        if (
            focus not in api.options(c.query)
            or (c.b and action not in ("Repeat", "Clarify", "Verify", "Confirm"))
            or (action == "Confirm" and line not in ("A", "B"))
        ):
            raise ValueError(
                "Choose a focus, and for orders an action and any proposed line."
            )
        blind = not (c.labels or c.clip.sha in self.exposed or event.get("self"))
        c.labels.append(
            {
                "id": uid(),
                "reviewer": self.sid,
                "revision": len(c.labels) + 1,
                "focus": focus,
                "action": action,
                "line": line,
                "notes": str(event.get("notes", ""))[:500],
                "blind": blind,
                "time": datetime.now(UTC).isoformat(),
            }
        )
        if peer := self.partner(c):
            self.pending.add(peer)
        if c.canonical:
            self.pending.discard(c.clip.id)
        for label_case in self.cases.values():
            if label_case.canonical and label_case.labels:
                self.pending.discard(label_case.clip.id)
        self.report = uid()

    def score(self, key, shared, saved=False, transport=None):
        c = self.case
        if self.development and not saved:
            raise ValueError("Development replay uses saved responses only.")
        if self.mode == "Label":
            raise ValueError("Finish blind review before scoring.")
        if selected(c) and selected(c).scores:
            return
        if not saved and c.clip.duration > self.live_seconds:
            raise ValueError(f"Live clip limit exceeded ({self.live_seconds} s).")
        if len(c.runs) >= 30:
            raise ValueError("Too many failures for this input. Export and reset.")
        start = time.monotonic()
        origin = "Saved API" if saved else "Live API"
        try:
            if saved:
                if c.clip.owner or not c.canonical:
                    raise api.Failure("Only original public clips support replay.")
                record = json.loads(
                    (FIX / "responses" / (c.signature + ".json")).read_text()
                )
                if (
                    c.clip.owner
                    or record["signature"] != c.signature
                    or record["query"] != c.query
                ):
                    raise api.Failure(
                        "This saved run does not match the selected inputs."
                    )
                raw = record["response"]
            else:
                raw = asyncio.run(
                    api.request(
                        c.clip, c.query, key, self.budget, shared, transport=transport
                    )
                )
            scores = (p3 if self.development else api).validate(raw, c.query)
            run = Run(
                raw["run_id"],
                c.id,
                c.signature,
                origin,
                round((time.monotonic() - start) * 1000),
                raw,
                scores,
            )
        except (api.Failure, OSError, ValueError, KeyError, TypeError) as exc:
            message = (
                "Could not read the saved response."
                if saved
                else "Could not complete the live request."
            )
            run = Run(
                uid(),
                c.id,
                c.signature,
                origin,
                round((time.monotonic() - start) * 1000),
                error=str(exc) if isinstance(exc, api.Failure) else message,
            )
        c.runs.append(run)
        self.report = uid()

    def replay_holdout(self, shared):
        """Explicit reveal only. Never fall back to a paid request."""
        if self.mode != "Explore" or self.pending:
            raise ValueError("Finish blind review before revealing the test set.")
        ids = [cid for cid, m in self.meta.items() if m["split"] == "Holdout"]
        if not ids:
            raise ValueError("This session has no synthetic test set.")
        before = self.current
        latest = self.latest.copy()
        try:
            for cid in ids:
                self.select(cid, default_input(self.meta[cid]))
                if not (selected(self.case) and selected(self.case).scores):
                    self.score("", shared, saved=True)
        finally:
            self.current = before
            self.latest.update(latest)
        self.report = uid()

    def replay_development(self, shared):
        """Open an isolated, read-only comparison without loading test recordings."""
        if self.development or self.mode != "Explore" or self.pending:
            raise ValueError("Finish blind review before opening the P3 comparison.")
        preview = self.original_orders(shared)
        self.exposed.update(c.clip.sha for c in preview.cases.values())
        self.preview = preview

    @classmethod
    def original_orders(cls, shared):
        preview = cls(api.Budget(0), development=True)
        first = preview.current
        for cid in preview.meta:
            preview.select(cid)
            preview.score("", shared, saved=True)
            if not selected(preview.case).scores:
                raise ValueError(f"Unable to verify the saved P3 response for {cid}.")
        preview.current = first
        return preview

    def handle(self, e, key, shared):
        if self.preview:
            if e["snapshot"] != self.preview.current:
                raise ValueError("That view is out of date. Try again.")
            if e["op"] == "close-development":
                self.preview = None
            elif e["op"] == "reset":
                self.preview = None
                self.handle({"snapshot": self.current, "op": "reset"}, key, shared)
            else:
                self.preview.handle(e, "", shared)
            return
        if e["snapshot"] != self.current:
            raise ValueError("That view is out of date. Try again.")
        op = e["op"]
        if self.guided and op != "reset":
            if op == "review" and e.get("checkpoint") is not None:
                listener.start(self, e["checkpoint"])
            elif op == "review-lock":
                listener.advance(self, e)
            elif op == "review-finish":
                listener.finish(self, shared)
            else:
                raise ValueError("Save or finish the listening review first.")
            return
        if self.development and op not in ("select", "open"):
            raise ValueError("This comparison is read-only.")
        if op == "reset":
            exposed = self.exposed.copy()
            self.__init__(self.budget, live_seconds=self.live_seconds)
            self.exposed = {
                m["sha256"] for m in self.meta.values() if m["sha256"] in exposed
            }
        elif op == "review" and self.mode == "Explore":
            listener.start(self, e.get("checkpoint"))
        elif op == "reveal-demo" and self.mode == "Explore" and listener.cohort(self):
            self.demo = example(self, True)
        elif (
            op == "public-examples"
            and self.mode == "Explore"
            and self.demo
            and self.demo["revealed"]
        ):
            self.demo["public"] = public_examples(self)
        elif op == "development":
            self.replay_development(shared)
        elif op == "holdout":
            self.replay_holdout(shared)
        elif op == "select":
            self.select(
                e["id"],
                default_input(self.meta[e["id"]]) if e["id"] in self.pending else None,
            )
        elif op == "restore":
            self.select(self.case.clip.id, default_input(self.meta[self.case.clip.id]))
        elif op == "open":
            self.current = self.cases[e["id"]].id
            self.latest[self.case.clip.id] = self.current
        elif op == "upload":
            self.upload(e)
        elif op == "edit":
            self.select(self.case.clip.id, e["inputs"])
        elif op == "label":
            self.mode = "Label"
        elif op == "explore":
            if self.pending:
                raise ValueError("Lock the other recording in the pair before reveal.")
            self.mode = "Explore"
        elif op == "lock" and self.mode == "Label":
            self.lock(e)
        elif op in ("run", "saved"):
            self.score(key, shared, op == "saved")
        elif op == "preview" and self.mode == "Explore":
            self.exposed.add(self.case.clip.sha)
        elif op == "experiment" and self.mode == "Explore":
            focus, lead = map(float, (e["focus"], e["lead"]))
            if not (0 <= focus <= 1 and 0 <= lead <= 1):
                raise ValueError("Invalid thresholds.")
            self.config = replace(P2, focus=round(focus, 2), lead=round(lead, 2))
            self.report = uid()
        else:
            raise ValueError("Unavailable in this mode.")

    def view(self, live, shared):
        if self.preview:
            return self.preview.view(False, shared)
        c = self.case
        clip = c.clip
        meta = self.meta[clip.id]
        label = self.mode == "Label"
        reason = c.turn.reason
        if c.turn.cart and not c.inputs["confirmed"]:
            # Explain the blocking condition without promoting unreviewed inputs.
            if not c.inputs["text"]:
                reason = "Add a transcript and check it in Edit."
            else:
                wording = parse(
                    c.inputs["text"], c.turn.cart, single=c.inputs["single"]
                )
                reason = wording.reason or (
                    "Check the transcript in Edit to enable order decisions."
                )
        data = {
            "development": self.development,
            "session": self.sid,
            "snapshot": c.id,
            "clip": clip.id,
            "mode": self.mode,
            "pending": sorted(self.pending),
            "peer": self.partner(c),
            "source": meta["source"],
            "rights": meta["rights"],
            "creator": meta.get("creator"),
            "url": meta.get("url"),
            "samples": [
                {
                    "id": k,
                    "source": m["source"],
                    "script": m.get("script"),
                    "locked": any(
                        x.labels and x.clip.id == k for x in self.cases.values()
                    ),
                }
                for k, m in self.meta.items()
            ],
            "inputs": c.inputs,
            "eligible": c.turn.eligible,
            "reason": reason,
            "prior": PROMPT if c.turn.cart else "",
            "carts": {k: list(map(str, lines)) for k, lines in CARTS.items()},
            "duration": clip.duration,
            "peaks": clip.peaks,
            "audio": "data:audio/"
            + ("wav" if clip.kind == "wav" else "mpeg")
            + ";base64,"
            + b64(clip.data),
            "options": api.options(c.query),
            "questions": c.query["questions"],
            "labels": c.labels,
            "unblinded": clip.sha in self.exposed,
            "canonical": c.canonical,
            "live": live,
            "live_seconds": self.live_seconds,
            "transcript_limit": TRANSCRIPT_LIMIT,
            "remaining": max(
                0, min(self.budget.limit - self.budget.used, shared.available())
            ),
            "saved": c.canonical
            and not clip.owner
            and (FIX / "responses" / (c.signature + ".json")).is_file(),
        }
        if label:
            if self.guided:
                data["guided"] = listener.progress(self)
            return data
        data["synthetic"] = any(m["source"] == "Order demo" for m in self.meta.values())
        rows = []
        for case in self.cases.values():
            if case.runs or case.labels:
                self.exposed.add(case.clip.sha)
                rows.append(assess(case, self.meta[case.clip.id], self.config))
        row = next((r for r in rows if r["snapshot"] == c.id), None)
        run = selected(c)
        if run and run.scores and not clip.owner and c.canonical:
            data["archive"] = {
                "signature": c.signature,
                "query": c.query,
                "response": run.raw,
            }
        data.update(
            proposed=basket(c.turn.cart, decide(c.turn, run.scores, self.config))
            if run and run.scores and not self.development
            else None,
            row=row,
            queue=queue(rows),
            config=asdict(self.config),
            experiment=self.config != P2,
            edits=[asdict(e) for e in c.turn.edits],
            baseline=asdict(c.b) if c.b and clip.sha in self.exposed else None,
            history=[
                {"id": r.id, "error": r.error, "origin": r.origin, "latency": r.latency}
                for r in c.runs
            ],
        )
        peer_id = self.partner(c)
        peer_case = next(
            (v for v in self.cases.values() if v.clip.id == peer_id and v.canonical),
            None,
        )
        if (
            row
            and row["scores"]
            and peer_case
            and (hit := selected(peer_case))
            and hit.scores
        ):
            peer_row = next(r for r in rows if r["snapshot"] == peer_case.id)
            data["paired"] = {
                "clip": peer_id,
                "audio": "data:audio/wav;base64," + b64(peer_case.clip.data),
                "row": peer_row,
            }
        data["has_holdout"] = any(m["split"] == "Holdout" for m in self.meta.values())
        review_file = ROOT / "docs/REVIEW.md"
        data["published_review"] = (
            review_file.read_text(encoding="utf-8")
            if data["has_holdout"] and review_file.is_file()
            else None
        )
        data["reports"] = {}
        # A fresh-voice test is never pooled with the development set.
        for group, label in [(True, "New voices"), (False, "Other reviews")]:
            subset = [r for r in rows if (r["split"] == "Holdout") == group]
            if not subset:
                continue
            report = self.report + ("-test" if group else "-other")
            part = {
                "report": report,
                "rows": subset,
                "metrics": metrics(subset),
                "csv": csv_report(subset, report),
            }
            if self.config != P2:
                part["primary"] = metrics(
                    [
                        assess(self.cases[r["snapshot"]], self.meta[r["clip"]])
                        for r in subset
                    ]
                )
            if group:
                part["timing"] = timing(subset, ROOT / "results/p2-requests.csv")
                if part["timing"]:
                    diagnostics = json.loads(
                        (ROOT / "results/diagnostics.json").read_text()
                    )
                    if diagnostics.pop("runs") == {r["clip"]: r["run"] for r in subset}:
                        part["diagnostics"] = diagnostics
                if self.config == P2 and any(r["label_id"] for r in subset):
                    from studio.report import table

                    part["markdown"] = "\n".join(
                        table(list(csv.DictReader(io.StringIO(part["csv"]))))
                    )
            data["reports"][label] = part
        default = next(iter(data["reports"].values()), None)
        data.update(
            default
            or {"rows": [], "metrics": metrics([]), "report": self.report, "csv": ""}
        )
        return data
