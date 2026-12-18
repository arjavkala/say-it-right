import base64
import csv
import io
import json

import httpx
import pytest
from conftest import response

import hume_client as api
from studio.evaluate import selected
from studio.session import Session


def fresh():
    return Session(api.Budget())


def run(s, index=1):
    s.score(
        "TEST",
        api.Shared(),
        transport=httpx.MockTransport(
            lambda r: httpx.Response(200, json=response(s.case.query, index))
        ),
    )
    return selected(s.case)


def event(s, op, **kw):
    s.handle(dict(op=op, snapshot=s.current, **kw), "", api.Shared())


def view(s):
    return s.view(False, api.Shared())


def test_all_clips():
    s = fresh()
    assert len(s.meta) >= 20
    for cid in s.meta:
        s.select(cid)
        c = s.case
        assert len(c.query["questions"]) == 5 and c.clip.duration >= 1
        s.select(s.partner(c))
        assert s.case.query == c.query and c.clip.sha != s.case.clip.sha
        assert c.turn.eligible == bool(s.meta[cid].get("script"))


def test_blind_pair_and_revision():
    s = fresh()
    event(s, "label")
    for key in ("queue", "rows", "metrics", "csv", "row", "baseline", "edits"):
        assert key not in view(s)
    event(s, "lock", focus="large", action="Confirm", line="B")
    with pytest.raises(ValueError):
        event(s, "explore")
    event(s, "select", id="7143")
    event(s, "lock", focus="two", action="Confirm", line="A")
    event(s, "explore")
    run(s, 0)
    event(s, "label")
    event(s, "lock", focus="other", action="Verify")
    event(s, "explore")
    assert s.case.labels[0]["blind"] and not s.case.labels[1]["blind"]
    assert view(s)["metrics"]["review"]["Blind focus"] == "1/1 · 100%"
    s.select("3992")
    run(s)
    assert view(s)["row"]["plurality"] == "order"
    event(s, "label")
    assert "votes" not in view(s)
    event(s, "lock", focus="order")
    assert not s.case.labels[0]["blind"]


def test_report_queue_reset_and_privacy():
    s = fresh()
    r = run(s)
    assert run(s) == r and s.budget.used == 1
    s.select("7143")
    run(s, 0)
    s.select("2840")
    run(s)
    s.select("1266")
    run(s)
    s.select("1809")
    s.score("", api.Shared())
    x = view(s)
    assert [r["clip"] for r in x["queue"]] == ["2840", "7143", "7402", "1266", "1809"]
    assert (
        x["metrics"]["comparison"]["p1"]["Both turns correct / complete pairs"]
        == "1/1 · 100%"
    )
    assert x["metrics"]["outcomes"]["P2 win"] == 2
    assert x["metrics"]["review"]["Blind focus"] == "N/A"
    assert x["queue"][-1]["action"] == "Failed"
    run(s)
    assert view(s)["row"]["errors"] and len(s.case.runs) == 2
    event(s, "upload", data=base64.b64encode(s.case.clip.data).decode())
    assert not s.case.inputs["text"] and not s.case.turn.cart
    event(s, "edit", inputs={"text": "private utterance", "words": ["private"]})
    run(s)
    x = view(s)
    assert x["row"]["action"] == "Analysis only"
    assert "private utterance" not in x["csv"] and "archive" not in x
    assert len(list(csv.DictReader(io.StringIO(x["csv"])))) == len(x["rows"])
    other = fresh()
    assert not view(other)["rows"] and s.case.clip.id not in other.clips
    used = s.budget.used
    event(s, "reset")
    assert (
        not view(s)["rows"]
        and s.budget.used == used
        and not any(c.owner for c in s.clips.values())
    )


def test_snapshots_and_thresholds():
    s = fresh()
    r = run(s)
    sid = s.current
    event(s, "experiment", focus=0.79, lead=0.3)
    assert view(s)["row"]["action"] == "Clarify"
    event(s, "experiment", focus=0.6, lead=0.3)
    assert view(s)["row"]["action"] == "Confirm"
    event(s, "edit", inputs=dict(s.case.inputs, cart="B"))
    assert sid != s.current and selected(s.case).id == r.id
    assert view(s)["row"]["action"] == "Verify" and view(s)["row"]["target"] is None
    event(s, "edit", inputs=dict(s.case.inputs, text="two LARGE teas"))
    assert not s.case.runs and "LARGE" not in str(s.case.query)
    with pytest.raises(ValueError):
        s.handle({"op": "run", "snapshot": sid}, "", api.Shared())
    event(s, "open", id=sid)
    assert selected(s.case) == r and s.budget.used == 1


def test_edit_cannot_replace_pair_member():
    s = fresh()
    event(s, "label")
    event(s, "lock", focus="large", action="Confirm", line="B")
    event(s, "select", id="7143")
    event(s, "edit", inputs=dict(s.case.inputs, cart="B"))
    event(s, "lock", focus="two", action="Verify")
    with pytest.raises(ValueError):
        event(s, "explore")
    event(s, "restore")
    event(s, "lock", focus="two", action="Confirm", line="A")
    event(s, "explore")
    assert not s.pending


def test_preview_unblinds_later_label():
    s = fresh()
    assert view(s)["baseline"] is None
    event(s, "preview")
    assert view(s)["baseline"]["action"] == "Clarify"
    event(s, "label")
    event(s, "lock", focus="other", action="Verify")
    assert not s.case.labels[0]["blind"]


def test_verified_replay(tmp_path, monkeypatch):
    from studio import session

    s = fresh()
    base = s.case
    raw = response(base.query)
    (tmp_path / "responses").mkdir()
    monkeypatch.setattr(session, "FIX", tmp_path)
    f = tmp_path / "responses" / (base.signature + ".json")
    record = {"query": base.query, "response": raw, "signature": "stale"}
    f.write_text(json.dumps(record))
    event(s, "saved")
    assert selected(base).error
    record["signature"] = base.signature
    f.write_text(json.dumps(record))
    event(s, "saved")
    assert selected(base).origin == "Saved API" and selected(base).scores
    assert s.budget.used == 0 and len(base.runs) == 2


def test_order_import(tmp_path, monkeypatch):
    import shutil

    from studio import session
    from tools import prepare_orders

    out = tmp_path / "fixtures"
    (out / "audio").mkdir(parents=True)
    shutil.copy(session.FIX / "manifest.json", out)
    library = iter(m for m in session.samples().values() if m.get("script"))
    for i in (1, 2):
        folder = tmp_path / f"speaker{i}"
        folder.mkdir()
        for name in prepare_orders.TARGETS:
            shutil.copy(
                session.FIX / "audio" / (next(library)["id"] + ".wav"),
                folder / (name + ".wav"),
            )
    prepare_orders.prepare(tmp_path, out)
    monkeypatch.setenv("ORDER_SET", "recorded")
    monkeypatch.setattr(session, "FIX", out)
    s = fresh()
    assert len(s.meta) == 20
    assert s.meta[s.case.clip.id]["source"] == "Role-play"
    assert s.partner(s.case)
    with pytest.raises(ValueError):
        prepare_orders.prepare(tmp_path, out)


def test_shareable_table_omits_private(tmp_path):
    from studio.report import render

    s = fresh()
    run(s)
    public = s.case.clip.id
    event(s, "upload", data=base64.b64encode(s.case.clip.data).decode())
    private = s.case.clip.id
    run(s)
    export = tmp_path / "report.csv"
    export.write_text(view(s)["csv"])
    table = "\n".join(render(export))
    assert public in table and private not in table
    event(s, "experiment", focus=0.95, lead=0.3)
    export.write_text(view(s)["csv"])
    with pytest.raises(ValueError):
        list(render(export))


def test_edit_explains_ineligible_wording_without_assuming_confirmation():
    s = fresh()
    run(s)
    for text, explanation in [
        ("I did not ask for two large coffees", "Unsupported wording"),
        ("I asked for two small teas", "Check the transcript in Edit"),
        ("", "Add a transcript"),
    ]:
        event(s, "edit", inputs=dict(s.case.inputs, text=text, confirmed=False))
        data = view(s)
        assert not data["eligible"] and data["row"] is None
        assert data["baseline"] is None and data["proposed"] is None
        assert explanation in data["reason"]


def test_upload_without_context_and_transcript_boundaries():
    s = fresh()
    event(s, "upload", data=base64.b64encode(s.case.clip.data).decode())
    assert "context" not in s.case.query and len(s.case.query["questions"]) == 5
    assert run(s).scores and view(s)["row"]["action"] == "Analysis only"
    limit = view(s)["transcript_limit"]
    assert limit == 982
    event(s, "edit", inputs={"text": "a" * limit})
    assert len(s.case.query["context"]) == 1000
    before = s.current
    with pytest.raises(ValueError, match="982 characters"):
        event(s, "edit", inputs={"text": "a" * (limit + 1)})
    assert s.current == before and s.budget.used == 1


def test_context_limit_is_checked_after_formatting(monkeypatch):
    s = fresh()
    build = api.questions
    monkeypatch.setattr(
        api, "questions", lambda *args: dict(build(*args), context="x" * 1001)
    )
    with pytest.raises(ValueError, match="context exceeds"):
        event(s, "edit", inputs={"text": "hello"})


def test_live_duration_cap_survives_reset_and_does_not_limit_replay():
    s = Session(api.Budget(0), live_seconds=1)
    event(s, "reset")
    assert view(s)["live_seconds"] == 1
    with pytest.raises(ValueError, match="Live clip limit exceeded"):
        event(s, "run")
    assert not s.budget.used and not s.case.runs
    event(s, "saved")
    assert selected(s.case).scores and not s.budget.used
