"""Decode bounded blocks in memory. Never trust the extension or header alone."""

import hashlib
import io
from dataclasses import dataclass

import numpy as np
import soundfile as sf

LIMIT = 25_000_000


@dataclass(frozen=True)
class AudioClip:
    id: str
    data: bytes
    sha: str
    duration: float
    kind: str
    peaks: list
    owner: str = ""


def decode(cid, data, owner=""):
    if len(data) > LIMIT:
        raise ValueError("Audio exceeds 25 MB.")
    try:
        with sf.SoundFile(io.BytesIO(data)) as f:
            kind = {"WAV": "wav", "WAVEX": "wav", "MP3": "mp3"}.get(f.format)
            if (
                not kind
                or f.channels not in (1, 2)
                or not 8000 <= f.samplerate <= 192000
            ):
                raise ValueError("Choose a mono or stereo WAV or MP3 at 8–192 kHz.")
            if not f.samplerate <= f.frames <= 300 * f.samplerate:
                raise ValueError("Use a clip between 1 second and 5 minutes.")
            count = 0
            peaks = []
            for block in f.blocks(blocksize=max(1, f.frames // 150), dtype="float32"):
                count += len(block)
                if count > 300 * f.samplerate or not np.isfinite(block).all():
                    raise ValueError("Invalid audio signal or duration.")
                peaks.append(float(np.max(np.abs(block))))
            if count != f.frames:
                raise ValueError("Incomplete audio. Export the clip again.")
            if max(peaks) < 0.0001:
                raise ValueError(
                    "This file sounds silent. Choose a recording with audible speech."
                )
            return AudioClip(
                cid,
                data,
                hashlib.sha256(data).hexdigest(),
                count / f.samplerate,
                kind,
                [round((v / max(peaks)) ** 0.7, 3) for v in peaks],
                owner,
            )
    except (sf.LibsndfileError, RuntimeError, OverflowError) as e:
        raise ValueError("Could not decode audio. Use a valid WAV or MP3.") from e
