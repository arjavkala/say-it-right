import csv
import json

import pytest

from audio import AudioClip
from tools import blind_study as study


def mock_recording(path):
    token = (path.parent.name + path.name).encode()
    return AudioClip("", token, token.hex(), 5, "wav", [])


def test_private_listener_workflow(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "strip_metadata", mock_recording)
    dest = tmp_path / "review"
    study.prepare(tmp_path, dest)
    key = json.loads((dest / "answer-key.json").read_text())
    assert len(key) == 64
    assert {x["script"] for x in key.values() if x["split"] == "evaluation"} == {
        "C",
        "D",
    }
    with pytest.raises(ValueError, match="new pack"):
        study.prepare(tmp_path, dest)
    with pytest.raises(ValueError, match="listener answer"):
        study.compare(dest)
    for i in (1, 2):
        path = dest / "listener" / f"listener-{i}.csv"
        with path.open() as f:
            rows = list(csv.DictReader(f))
        assert {r["clip"] for r in rows} == set(key)
        assert set(rows[0]) == {
            "clip",
            "prior_prompt",
            "line_a",
            "line_b",
            "focus",
            "action",
        }
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=study.FIELDS)
            writer.writeheader()
            for r in rows:
                writer.writerow(
                    dict(r, focus="unclear", action="Clarify" if i == 1 else "Verify")
                )
    for result in study.compare(dest).values():
        assert result == {
            "turns": 32,
            "same_focus": 32,
            "same_action_and_line": 0,
            "intended_action_and_line_matches": [4, 4],
        }


def test_duplicate_blocks_release(tmp_path, monkeypatch):
    dest = tmp_path / "review"
    monkeypatch.setattr(study, "strip_metadata", lambda _: mock_recording(tmp_path))
    with pytest.raises(ValueError, match="Duplicate"):
        study.prepare(tmp_path, dest)
    assert not dest.exists()
