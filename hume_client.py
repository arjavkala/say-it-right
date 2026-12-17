"""Server-only Audio Decisions boundary. No sample or label metadata on the wire."""

import asyncio
import hashlib
import json
import math
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from threading import Lock

import httpx

from audio import LIMIT

VERSION = "Q1"
URL = "https://api.cloud.hume.ai/v0/decisions/file"
PROMPTS = {
    "focus": "Which word in the customer’s request stands out most?",
    "repair": "Does the customer sound like they are correcting something?",
    "query": "Does the delivery sound like a question?",
    "hesitate": "Is there audible hesitation around the detail being stated?",
    "clear": "Is the key detail easy to hear?",
}


def questions(text, words):
    options = list(words or ("number", "size", "product")) + ["other", "unclear"]
    q = {
        key: {"type": "noul", "instructions": prompt} for key, prompt in PROMPTS.items()
    }
    q["focus"] = {
        "type": "choice",
        "instructions": PROMPTS["focus"]
        if words
        else "Which type of detail stands out?",
        "criteria": [{"name": o} for o in options],
    }
    result = {"questions": q}
    if text:
        result["context"] = "The customer says " + text
    return result


def options(query):
    return [o["name"] for o in query["questions"]["focus"]["criteria"]]


def encode(query):
    return json.dumps(query, ensure_ascii=False, separators=(",", ":")).encode()


def fingerprint(clip, query):
    return hashlib.sha256(
        clip.sha.encode() + VERSION.encode() + encode(query)
    ).hexdigest()


class Failure(Exception):
    pass


def validate(raw, query):
    def check(p):
        if type(p) not in (float, int) or not 0 <= p <= 1:
            raise ValueError
        return p

    try:
        answers = raw["answers"]
        if not isinstance(raw["run_id"], str) or not raw["run_id"].strip():
            raise ValueError
        tokens = raw["received"]["input_tokens"]
        if type(tokens) is not int or tokens < 0:
            raise ValueError
        for k, q in query["questions"].items():
            if answers[k].get("type", q["type"]) != q["type"]:
                raise ValueError
        probs = answers["focus"]["probabilities"]
        if set(probs) != set(options(query)):
            raise ValueError
        focus = {k: check(probs[k]) for k in options(query)}
        if not 0.999 <= math.fsum(focus.values()) <= 1.001:
            raise ValueError
        return {
            "focus": focus,
            **{k: check(answers[k]["noul"]) for k in PROMPTS if k != "focus"},
        }
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        raise Failure(
            "Incomplete or invalid Decisions response. No scores were used."
        ) from None


@dataclass
class Budget:
    limit: int = 20
    used: int = 0


@dataclass
class Shared:
    daily: int = 200
    minute: int = 600
    used: int = 0
    day: str = ""
    blocked_until: float = 0
    recent: deque = field(default_factory=deque)
    lock: Lock = field(default_factory=Lock)

    def available(self):
        with self.lock:
            return (
                self.daily - self.used
                if self.day == datetime.now(UTC).date().isoformat()
                else self.daily
            )

    def reserve(self, budget):
        with self.lock:
            now = time.monotonic()
            today = datetime.now(UTC).date().isoformat()
            if self.day != today:
                self.used, self.day = 0, today
            while self.recent and self.recent[0] <= now - 60:
                self.recent.popleft()
            if now < self.blocked_until or len(self.recent) >= self.minute:
                raise Failure("Rate limited. Please retry later.")
            if self.used >= self.daily:
                raise Failure("Shared daily request limit reached.")
            if budget.used >= budget.limit:
                raise Failure("Session request limit reached.")
            self.recent.append(now)
            budget.used += 1
            self.used += 1


def retry_delay(header):
    if not header:
        return 0.35
    try:
        try:
            delay = float(header)
        except ValueError:
            delay = parsedate_to_datetime(header).timestamp() - time.time()
        return max(0, delay) if math.isfinite(delay) else 10
    except (TypeError, ValueError, OverflowError):
        return 10


async def request(clip, query, key, budget, shared, *, transport=None, deadline=10):
    if not key:
        raise Failure("Live analysis is unavailable. No server key configured.")
    payload = encode(query)
    if len(payload) + len(clip.data) > LIMIT:
        raise Failure("Audio and questions together exceed 25 MB.")
    parts = [
        ("request", (None, payload, "application/json")),
        (
            "file",
            (
                "clip." + clip.kind,
                clip.data,
                "audio/wav" if clip.kind == "wav" else "audio/mpeg",
            ),
        ),
    ]
    try:
        async with (
            asyncio.timeout(deadline) as timer,
            httpx.AsyncClient(
                transport=transport, timeout=deadline, trust_env=False
            ) as client,
        ):
            for attempt in range(2):
                shared.reserve(budget)
                res = await client.post(
                    URL, headers={"X-Hume-Api-Key": key}, files=parts
                )
                status = res.status_code
                if status == 200:
                    raw = res.json()
                    validate(raw, query)
                    return raw
                if status in (401, 403):
                    raise Failure(
                        "Unavailable. Check the server key and Audio Decisions access."
                    )
                delay = retry_delay(res.headers.get("Retry-After"))
                if status == 429:
                    with shared.lock:
                        shared.blocked_until = max(
                            shared.blocked_until, time.monotonic() + delay
                        )
                if (
                    attempt
                    or (status != 429 and status < 500)
                    or delay + 0.1 >= timer.when() - asyncio.get_running_loop().time()
                ):
                    raise Failure(
                        f"Decisions returned HTTP {status}. Please retry later."
                    )
                await asyncio.sleep(delay)
    except (TimeoutError, httpx.TimeoutException):
        raise Failure("Request timed out. Retry manually.") from None
    except httpx.HTTPError:
        raise Failure(
            "Could not reach Decisions. Check connectivity and retry."
        ) from None
    except (ValueError, UnicodeError):
        raise Failure("Invalid server response. Retry manually.") from None
