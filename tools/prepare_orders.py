"""Package two authorized speaker sets following docs/RECORDING.md. Never run on private uploads."""

import argparse
import io
import json
import secrets
from pathlib import Path

import soundfile as sf

from audio import LIMIT, decode
from studio.session import FIX

TARGETS = {
    "a-count": ("A", "A.quantity.2"),
    "a-size": ("A", "B.size.large"),
    "b-drink": ("B", "A.product.tea"),
    "b-size": ("B", "B.size.large"),
    "question": ("C", "Verify"),
    "neutral": ("C", "Clarify"),
}


def prepare(folder, destination=FIX):
    manifest = destination / "orders.json"
    if manifest.exists():
        raise ValueError(
            "An order set already exists. Archive it before preparing another."
        )
    demo = json.loads((destination / "manifest.json").read_text())
    texts = {m["script"]: m["text"] for m in demo if m.get("script")}
    files = {}
    seen = set()
    meta = []
    for speaker in (1, 2):
        for name, (group, target) in TARGETS.items():
            path = folder / f"speaker{speaker}" / (name + ".wav")
            if path.stat().st_size > LIMIT:
                raise ValueError(f"{path.name} exceeds 25 MB.")
            source = path.read_bytes()
            cid = secrets.token_hex(5)
            if decode(cid, source).kind != "wav":
                raise ValueError("Only WAV is supported for public orders.")
            # Re-encode samples without container metadata or original paths.
            frames, rate = sf.read(io.BytesIO(source), dtype="float32")
            stream = io.BytesIO()
            sf.write(stream, frames, rate, format="WAV", subtype="PCM_16")
            clip = decode(cid, stream.getvalue())
            if clip.sha in seen:
                raise ValueError("Record a separate take for every target.")
            seen.add(clip.sha)
            script = "A" if group == "C" else group
            meta.append(
                {
                    "id": cid,
                    "source": "Role-play",
                    "split": "Evaluation",
                    "script": script,
                    "pair": f"{group}{speaker}",
                    "text": texts[script],
                    "words": [],
                    "sha256": clip.sha,
                    "duration": clip.duration,
                    "target": target,
                    "creator": f"Speaker {speaker}",
                    "original": path.name,
                    "edits": "PCM16, metadata removed",
                    "rights": "Public reuse authorized by contributor",
                }
            )
            files[cid] = clip.data
    secrets.SystemRandom().shuffle(meta)
    for cid, data in files.items():
        with (destination / "audio" / (cid + ".wav")).open("xb") as out:
            out.write(data)
    with manifest.open("x") as out:
        json.dump(meta, out, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--public-reuse-authorized", action="store_true", required=True)
    args = parser.parse_args()
    try:
        prepare(args.folder)
    except (ValueError, OSError) as e:
        parser.error(str(e))
    print("Prepared 12 authorized public recordings. Restart with ORDER_SET=recorded.")
