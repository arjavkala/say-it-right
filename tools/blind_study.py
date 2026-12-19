"""Create two private, randomized listener packs from consented role-play WAVs."""

import argparse
import csv
import io
import json
import secrets
import tempfile
from pathlib import Path

import soundfile as sf

from audio import LIMIT, decode
from candidates import CARTS, PROMPT, Line

CARTS_BY_SCRIPT = {
    **CARTS,
    "C": (Line(3, "large", "tea"), Line(2, "small", "tea")),
    "D": (Line(1, "small", "tea"), Line(1, "large", "coffee")),
}
TASKS = (
    "first-a",
    "first-b",
    "second-a",
    "second-b",
    "question",
    "neutral",
    "hesitant",
    "paraphrase",
)
FIELDS = ("clip", "prior_prompt", "line_a", "line_b", "focus", "action")
ACTIONS = {"A", "B", "Clarify", "Verify", "Repeat", "Unclear"}
FOCUS = {"quantity", "size", "product", "other", "unclear"}


def design():
    for speaker in range(1, 9):
        split, scripts = ("development", "AB") if speaker <= 4 else ("evaluation", "CD")
        for i, task in enumerate(TASKS):
            script = scripts[1 if i in (2, 3, 7) else 0]
            yield {
                "speaker": f"s{speaker:02}",
                "split": split,
                "script": script,
                "task": task,
                "intended": ("A", "B", "A", "B", "Verify", "Clarify", "B", "A")[i],
            }


def strip_metadata(path):
    if path.stat().st_size > LIMIT:
        raise ValueError("WAV exceeds 25 MB")
    data = path.read_bytes()
    if decode("", data).kind != "wav":
        raise ValueError("Expected a WAV file")
    samples, rate = sf.read(io.BytesIO(data), dtype="float32")
    out = io.BytesIO()
    sf.write(out, samples, rate, format="WAV", subtype="PCM_16")
    return decode("", out.getvalue())


def prepare(source, destination):
    if destination.exists():
        raise ValueError("Choose a new pack directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        root = Path(tmp)
        pack = root / "listener"
        pack.mkdir()
        cases = {}
        seen = set()
        rows = []
        for item in design():
            path = source / item["speaker"] / (item["task"] + ".wav")
            clip = strip_metadata(path)
            if clip.sha in seen:
                raise ValueError(f"Duplicate recording at {path.name}")
            seen.add(clip.sha)
            cid = secrets.token_hex(8)
            cases[cid] = {**item, "sha256": clip.sha}
            (pack / f"{cid}.wav").write_bytes(clip.data)
            a, b = CARTS_BY_SCRIPT[item["script"]]
            rows.append([cid, PROMPT, str(a), str(b), "", ""])
        for num in (1, 2):
            secrets.SystemRandom().shuffle(rows)
            with (pack / f"listener-{num}.csv").open("x", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(FIELDS)
                writer.writerows(rows)
        (root / "answer-key.json").write_text(json.dumps(cases, indent=2) + "\n")
        root.rename(destination)


def read_labels(path, cases):
    labels = {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Use the provided listener sheet")
        for row in reader:
            cid = row["clip"]
            if cid not in cases or cid in labels or None in row:
                raise ValueError("Unknown or duplicate clip")
            a, b = CARTS_BY_SCRIPT[cases[cid]["script"]]
            if (row["prior_prompt"], row["line_a"], row["line_b"]) != (
                PROMPT,
                str(a),
                str(b),
            ):
                raise ValueError("Review context changed")
            if row["focus"] not in FOCUS or row["action"] not in ACTIONS:
                raise ValueError("Missing or unsupported listener answer")
            labels[cid] = (row["focus"], row["action"])
    if labels.keys() != cases.keys():
        raise ValueError("Incomplete review")
    return labels


def compare(folder):
    cases = json.loads((folder / "answer-key.json").read_text())
    first, second = [
        read_labels(folder / "listener" / f"listener-{i}.csv", cases) for i in (1, 2)
    ]
    report = {}
    for split in ("development", "evaluation"):
        ids = [cid for cid, item in cases.items() if item["split"] == split]
        report[split] = {
            "turns": len(ids),
            "same_focus": sum(first[k][0] == second[k][0] for k in ids),
            "same_action_and_line": sum(first[k][1] == second[k][1] for k in ids),
            "intended_action_and_line_matches": [
                sum(listener[k][1] == cases[k]["intended"] for k in ids)
                for listener in (first, second)
            ],
        }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--consented-wavs", type=Path)
    args = parser.parse_args()
    try:
        if args.consented_wavs:
            prepare(args.consented_wavs, args.folder)
        else:
            print(json.dumps(compare(args.folder), indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
