import asyncio
import io
from concurrent.futures import ThreadPoolExecutor

import httpx
import numpy as np
import pytest
import soundfile as sf
from conftest import response

import hume_client as api
from audio import decode
from studio.session import Session


@pytest.mark.parametrize("kind", ["MP3", "WAV"])
def test_signal(kind):
    buf = io.BytesIO()
    sf.write(buf, np.sin(np.arange(44100) * 0.1), 22050, format=kind)
    a = decode("test", buf.getvalue())
    assert a.kind == kind.lower() and 1.9 < a.duration < 2.1


@pytest.mark.parametrize("seconds,signal", [(0.2, 0.8), (301, 0.5), (2, 0)])
def test_reject(seconds, signal):
    buf = io.BytesIO()
    sf.write(
        buf, signal * np.sin(np.arange(int(8000 * seconds)) * 0.1), 8000, format="WAV"
    )
    with pytest.raises(ValueError):
        decode("test", buf.getvalue())
    with pytest.raises(ValueError):
        decode("test", b"broken")


@pytest.mark.parametrize(
    "field,value",
    [
        ("clear", float("nan")),
        ("clear", 1.1),
        ("query", True),
        ("repair", "yes"),
        ("focus", {"other": 1}),
        ("focus", {"two": 0.8, "large": 0.3, "coffees": 0, "other": 0, "unclear": 0}),
    ],
)
def test_malformed(field, value):
    q = Session(api.Budget()).case.query
    raw = response(q)
    raw["answers"][field]["probabilities" if field == "focus" else "noul"] = value
    with pytest.raises(api.Failure):
        api.validate(raw, q)


@pytest.mark.parametrize(
    "code,attempts", [(403, 1), (401, 1), (429, 2), (500, 2), (422, 1)]
)
def test_multipart_and_retry(code, attempts):
    s = Session(api.Budget())

    def handler(req):
        assert req.headers["X-Hume-Api-Key"] == "TEST"
        assert req.content.index(b'name="request"') < req.content.index(b'name="file"')
        assert b'filename="clip.wav"' in req.content
        assert b"B.size.large" not in req.content
        return httpx.Response(code, headers={"Retry-After": "0"})

    s.score("TEST", api.Shared(), transport=httpx.MockTransport(handler))
    assert s.budget.used == attempts
    assert s.case.runs[-1].error and not s.case.runs[-1].scores


def test_cooldown_and_deadline():
    s = Session(api.Budget())
    shared = api.Shared()

    async def slow(_):
        await asyncio.sleep(0.25)

    with pytest.raises(api.Failure, match="timed out"):
        asyncio.run(
            api.request(
                s.case.clip,
                s.case.query,
                "T",
                s.budget,
                shared,
                transport=httpx.MockTransport(slow),
                deadline=0.05,
            )
        )
    assert s.budget.used == 1
    limited = httpx.MockTransport(
        lambda req: httpx.Response(429, headers={"Retry-After": "20"})
    )
    s.score("T", shared, transport=limited)
    s.score("T", shared, transport=limited)
    assert s.budget.used == 2
    assert "Rate limited" in s.case.runs[-1].error


def test_quota_atomic():
    shared = api.Shared(daily=5)

    def run(_):
        try:
            shared.reserve(api.Budget())
        except api.Failure:
            return False
        return True

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(run, range(40))) == 5
    with pytest.raises(api.Failure):
        api.Shared().reserve(api.Budget(0))


def test_no_key_no_transport():
    s = Session(api.Budget())
    s.score(
        "",
        api.Shared(),
        transport=httpx.MockTransport(lambda req: pytest.fail("unexpected request")),
    )
    assert s.budget.used == 0 and s.case.runs[-1].error
