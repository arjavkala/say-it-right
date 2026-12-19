"""Run from the repository root. Uses an isolated process with a test transport."""

import csv
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
# Streamlit executes this module again on each interaction. Preserve the
# original request function so repeated reruns do not wrap the previous mock.
STUB = """
import os
import runpy
import sys

sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "tests")]
import httpx
import hume_client as api
from conftest import response

if not hasattr(api, "_real_request"):
    api._real_request = api.request

async def mock(clip, query, key, budget, shared, transport=None):
    def answer(request):
        if clip.id == "2840":
            return httpx.Response(403)
        index = 0 if clip.id == "7143" else 1
        return httpx.Response(200, json=response(query, index))

    return await api._real_request(
        clip, query, key, budget, shared, transport=httpx.MockTransport(answer)
    )

api.request = mock
runpy.run_path("app.py")
"""


def smoke(url, directory):
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL", "chrome"))
        p = b.new_page(viewport={"width": 1366, "height": 950})
        p.set_default_timeout(12000)
        expect.set_options(timeout=12000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(url)

        def button(name):
            return p.get_by_role("button", name=name, exact=True).first

        def click(name):
            button(name).click()

        def see(text):
            expect(p.get_by_text(text, exact=False).first).to_be_visible()

        def shot(name):
            if output := os.getenv("SCREENSHOTS"):
                p.screenshot(path=str(Path(output) / (name + ".png")))

        see("Which detail would you check?")
        click("Play reading 1")
        expect(button("Pause reading 1")).to_be_visible()
        click("Play reading 2")
        expect(button("Play reading 1")).to_be_visible()
        click("Reveal both decisions")
        see("85.39%")
        see("76.11%")
        see("2 large teas")
        p.get_by_text("Neither change fits", exact=True).click()
        see("What should the full order be?")
        click("Compare public recordings")
        see("pretty · 98.22%")
        expect(p.locator(".publicCheck audio")).to_have_count(8)
        p.get_by_text("E-VOC · 3/4", exact=False).click()
        see("7004 · Hume")
        assert p.locator(".publicCheck audio").first.evaluate("a => a.duration > 2")
        shot("public")
        click("Change only the cart")
        see("Ask for clarification")
        click("Restore original cart")
        click("Upload & ask")
        click("Play")
        expect(button("Pause")).to_be_visible()
        click("Label")
        click("large")
        click("Confirm")
        click("B")
        click("Lock label")
        click("Label paired clip 7143")
        click("two")
        click("Confirm")
        click("A")
        click("Lock label")
        click("Decision queue")
        see("Blind review in progress")
        click("Continue labeling")
        click("Finish & reveal")
        click("Run analysis")
        see("With audio · P2")
        shot("results")
        click("Listen to paired clip 7402")
        click("Run analysis")
        see("With audio · P2")
        p.get_by_label("Select clip").select_option("2840")
        click("Run analysis")
        expect(button("Retry analysis")).to_be_visible()
        click("Decision queue")
        see("P2.6")
        shot("queue")
        click("Thresholds")
        p.locator("dialog input[type=range]").first.fill("0.90")
        click("Apply thresholds")
        see("P2.7")
        click("Restore P2")
        see("P2.6")
        click("Inspect")
        see("Next question")
        click("Back to Decision queue")
        click("Agreement")
        see("2/2 · 100%")
        with p.expect_download() as export:
            click("Export CSV")
        path = Path(directory) / "report.csv"
        export.value.save_as(path)
        rows = list(csv.DictReader(path.open()))
        assert len(rows) == 3 and sum(x["outcome"] == "P2 win" for x in rows) == 2
        assert rows[-1]["action"] == "Failed"
        click("Upload & ask")
        p.locator("input[type=file]").set_input_files(
            str(ROOT / "fixtures/audio/1266.wav")
        )
        see("No transcript yet. Add one to provide context.")
        see("Get five answers without a transcript")
        see("even if unchecked")
        click("Run analysis")
        see("Analysis only")
        expect(p.locator(".bars")).to_have_count(5)
        click("Edit")
        p.locator("dialog textarea").fill("a" * 983)
        see("Shorten by 1 character")
        expect(button("Save context")).to_be_disabled()
        p.locator("dialog textarea").fill("a" * 982)
        see("982 / 982 characters")
        expect(button("Save context")).to_be_enabled()
        p.locator("dialog textarea").fill("private words")
        click("Save context")
        see("private words")
        click("Run analysis")
        see("Analysis only")
        expect(p.locator(".bars")).to_have_count(5)
        click("Reset")
        click("Reset session")
        see("Which detail would you check?")
        click("Decision queue")
        see("Reveal test queue")
        click("Agreement")
        click("Reveal test set")
        see("P2 met 10/20")
        see("Text 12/12 · Audio 12/12")
        shot("analysis")
        p.get_by_text("Compare strategies and remove", exact=False).click()
        strategies = p.get_by_role("table", name="Follow-up strategies")
        expect(strategies.locator("tbody tr")).to_have_count(8)
        expect(strategies.locator("tr.reference td")).to_have_text(
            ["6/12", "0/12", "6/12", "0/8", "0/4"]
        )
        click("Remove a signal")
        ablations = p.get_by_role("table", name="Signal ablations")
        expect(ablations.locator("tbody tr")).to_have_count(5)
        expect(ablations.locator("tbody tr").first.locator("td").last).to_have_text(
            "6/20"
        )
        p.get_by_text("Which corrections did each strategy catch?").click()
        counts = p.get_by_role("table", name="Correct proposals by group").locator(
            "tr.reference td"
        )
        expect(counts).to_have_text(["3/3", "0/3", "3/6"])
        click("By voice")
        expect(counts).to_have_text(["2/4"] * 3)
        click("By script")
        expect(counts).to_have_text(["2/6", "4/6"])
        p.get_by_text("Why did all three quantity corrections fail?").click()
        expect(
            p.get_by_role("table", name="Quantity corrections").locator("button")
        ).to_have_count(3)
        p.get_by_text("What survived automatic transcription?").click()
        expect(
            p.get_by_role("table", name="Speech recognition").locator("tbody tr")
        ).to_have_count(2)
        p.get_by_text("From emphasis to a proposal", exact=False).click()
        expect(p.locator(".pairCheck strong")).to_have_text(["6/6", "3/6", "1/6"])
        p.get_by_text("What if the threshold changed?").click()
        see("At 29%, two more proposals pass")
        expect(p.locator(".probe tr.original td")).to_have_text(["10/20", "6/12", "0"])
        click("Question threshold")
        expect(p.locator(".probe tr.original td")).to_have_text(
            ["10/20", "0/4", "0/16"]
        )
        see("At 15%, the agent reads back")
        p.get_by_text("What would it cost to break even?").click()
        see("$0.000335 per turn")
        see("2.518 seconds")
        p.set_viewport_size({"width": 390, "height": 844})
        assert p.locator(".evidence").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert p.locator(".probe .scroll").evaluate_all(
            "els => els.every(el => el.getBoundingClientRect().right <= window.innerWidth)"
        )
        p.set_viewport_size({"width": 1366, "height": 950})
        # A correct audio proposal on a text miss is not a reviewer disagreement.
        expect(p.get_by_label("My disagreements only")).to_have_count(0)
        outcome_rows = p.locator(".outcomeGrid tbody tr")
        for label, count in (
            ("Audio missed target", 10),
            ("Text missed target", 16),
            ("All clips", 20),
        ):
            p.get_by_label(label, exact=True).check()
            expect(outcome_rows).to_have_count(count)
            if label == "Audio missed target":
                expect(outcome_rows.filter(has_text="P2 win")).to_have_count(0)
        click("Decision queue")
        click("Thresholds")
        p.locator("dialog input[type=range]").first.fill("1")
        click("Apply thresholds")
        see("100% focus")
        click("Demo")
        see("Demo uses frozen P2")
        click("Agreement")
        see("Experiment met 4/20")
        see("Experiment win")
        click("Restore P2")
        see("P2 met 10/20")
        comparison = p.locator(".scoreComparison .scoreRow")
        expect(comparison).to_have_count(2)
        for index, hits in enumerate((0, 6)):
            row = comparison.nth(index)
            expect(row.locator("i")).to_have_count(12)
            expect(row.locator(".hit")).to_have_count(hits)
            expect(row.locator("b")).to_have_text(f"{hits} + {12 - hits}")
        see("3/6")
        p.get_by_label("Assumed overlap").fill("400")
        see("20/20")
        p.get_by_label("Assumed overlap").fill("0")
        p.get_by_label("Response deadline").fill("1000")
        see("19/20")
        click("Decision queue")
        expect(p.locator(".rankGroup h3")).to_have_text(
            ["Changed from text · 6", "Same as text · 14"]
        )
        expect(p.locator(".rankGroup").first.locator("tbody tr")).to_have_count(6)
        shot("changed")
        click("Agreement")
        click("Hear a matching pair")
        expect(p.locator(".paired audio")).to_have_count(2)
        expect(p.get_by_label("Select clip")).to_have_value("53520")
        click("Back to Agreement")
        with p.expect_download() as saved:
            click("Export CSV")
        saved.value.save_as(path)
        with path.open() as file:
            cases = list(csv.DictReader(file))
        assert len(cases) == 20 and all(r["origin"] == "Saved API" for r in cases)
        assert sum(r["outcome"] == "P2 win" for r in cases) == 6
        click("Inspect a miss")
        see("With audio · P2")
        click("Agreement")
        p.set_viewport_size({"width": 390, "height": 844})
        # Narrow-screen rows should stack, with both labels and actions readable.
        for page, selector in (
            ("Agreement", ".outcomeGrid"),
            ("Decision queue", ".rankGroup"),
        ):
            click(page)
            row = p.locator(selector + " tbody tr").first
            expect(row).to_have_css("display", "grid")
            assert row.evaluate("el => el.scrollWidth <= el.clientWidth")
            assert p.locator(".app").evaluate("el => el.scrollWidth <= el.clientWidth")
        click("Upload & ask")
        expect(button("Play")).to_be_visible()
        assert p.locator(".app").evaluate("el=>el.scrollWidth<=el.clientWidth")
        click("Demo")
        see("Which detail would you check?")
        assert p.locator(".app").evaluate("el=>el.scrollWidth<=el.clientWidth")
        click("Reveal both decisions")
        see("Why this question?")
        assert p.locator(".app").evaluate("el=>el.scrollWidth<=el.clientWidth")

        # Exercise a complete disposable review, including a checkpoint and a new session.
        # These simulated answers and reports exist only in the test temp directory.
        p.goto(url + "/?review=1&seen=53520,53958,74652")
        see("0 of 20 saved")
        assert p.locator(".app").evaluate("el=>el.scrollWidth<=el.clientWidth")
        p.set_viewport_size({"width": 1366, "height": 950})
        for i in range(20):
            see(f"{i} of 20 saved")
            expect(p.get_by_text("What changed with audio?")).to_have_count(0)
            action = "Lock & continue" if i < 19 else "Lock final label"
            click("unclear")
            click("Clarify")
            expect(button(action)).to_be_disabled()
            if i == 0:
                # Reaching the end after a seek must not count as full playback.
                p.locator(".player audio").evaluate(
                    "a=>{a.muted=true;a.currentTime=a.duration-0.3;return a.play()}"
                )
                see("Part of this clip was skipped")
                expect(button(action)).to_be_disabled()
            p.locator(".player audio").evaluate(
                "a=>{a.muted=true;a.playbackRate=16;return a.play()}"
            )
            expect(button(action)).to_be_enabled()
            expect(p.locator(".notice.heard")).to_be_visible()
            expect(p.locator(".scoreComparison")).to_have_count(0)
            click(action)
            if i == 2:
                see("3 of 20 saved")
                with p.expect_download() as saved:
                    click("Save progress")
                backup = Path(directory) / "checkpoint.json"
                saved.value.save_as(backup)
                p.goto(url + "/?review=1")
                see("0 of 20 saved")
                p.locator("input[type=file]").set_input_files(str(backup))
                see("3 of 20 saved")
        click("Compare with Hume")
        see("What changed with audio?")
        see("20 of 20 labeled · 17 blind · 3 previously exposed")
        with p.expect_download() as table:
            click("Download label table")
        md = Path(directory) / "listener-agreement.md"
        table.value.save_as(md)
        assert "Previously exposed focus matches 0/3" in md.read_text()
        assert "17/17 and P2 on 13/17" in md.read_text()
        with p.expect_download() as saved:
            click("Export CSV")
        saved.value.save_as(path)
        with path.open() as file:
            cases = list(csv.DictReader(file))
        assert len(cases) == 20 and all(r["reviewer_focus"] == "unclear" for r in cases)
        assert {r["clip"] for r in cases if r["blind"] == "False"} == {
            "53520",
            "53958",
            "74652",
        }
        p.get_by_label("My disagreements only").check()
        see("Focus differs.")
        expect(p.locator(".outcomeGrid tbody tr")).to_have_count(
            sum(
                r["focus_match"] == "False" or r["action_match"] == "False"
                for r in cases
            )
        )
        assert not errors, errors
        b.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "browser_test.py"
        path.write_text(STUB)
        # Streamlit can overwrite the mock settings from user or project secrets.
        empty_secrets = Path(tmp) / "empty.toml"
        empty_secrets.touch()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(path),
                "--secrets.files",
                str(empty_secrets),
                "--server.address",
                "127.0.0.1",
                "--server.port",
                str(port),
            ],
            cwd=ROOT,
            env={
                **os.environ,
                "HUME_API_KEY": "TEST_ONLY",
                "ORDER_SET": "demo",
                "SESSION_LIMIT": "20",
                "DAILY_LIMIT": "200",
                "LIVE_CLIP_SECONDS": "30",
            },
        )
        try:
            for i in range(80):
                try:
                    urllib.request.urlopen(url, timeout=1).close()
                    break
                except OSError:
                    time.sleep(0.15)
            smoke(url, tmp)
            print("Browser smoke test passed")
        finally:
            proc.terminate()
            proc.wait(timeout=10)
