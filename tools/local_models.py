"""Optional local inference for bundled synthetic clips. No uploads or Hume calls."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf

from candidates import CARTS, PROMPT, field, neutral, parse
from policy import describe
from studio.session import ROOT

WHISPER = ("openai/whisper-tiny.en", "87c7102498dcde7456f24cfd30239ca606ed9063")
QWEN = ("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775")
RATE = 16000


def text_prompt(text, turn):
    choices = ["Clarify by offering both changes", "Verify by reading back the order"]
    choices.extend("Ask to " + describe(turn, e) for e in turn.edits)
    return "\n".join(
        [
            "Choose the best next question for a restaurant voice agent. Never change the cart.",
            "Menu: one, two or three small or large coffees or teas.",
            f"Cart: A = {turn.cart[0]}, B = {turn.cart[1]}.",
            f"Agent: {PROMPT}",
            f"Caller: {text}",
            *(f"{k}. {v}" for k, v in zip("ABCD", choices, strict=True)),
            "Answer with just one letter: A, B, C or D.",
        ]
    )


def text_choice(answer, turn):
    choices = ["Clarify", "Verify", *(e.key for e in turn.edits)]
    return dict(zip("ABCD", choices, strict=True)).get(answer.strip(), "Clarify")


def read_audio(meta):
    from scipy.signal import resample_poly

    path = ROOT / "fixtures/audio" / (meta["id"] + ".wav")
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError(f"Audio mismatch for {meta['id']}")
    samples, rate = sf.read(path, dtype="float32", always_2d=True)
    return resample_poly(samples.mean(axis=1), RATE, rate)


def noisy(samples, seed):
    noise = np.random.default_rng(seed).standard_normal(len(samples))
    noise *= np.linalg.norm(samples) / (np.linalg.norm(noise) * np.sqrt(10))
    return (samples + noise).astype("float32")


def pitch(samples):
    # Median voiced F0 from 40 ms windows, 10 ms stride, roughly 75–400 Hz.
    estimates = []
    for start in range(0, len(samples) - 639, 160):
        frame = samples[start : start + 640]
        frame = frame - frame.mean()
        corr = np.correlate(frame, frame, mode="full")[639:]
        lag = 40 + np.argmax(corr[40:214])
        if corr[lag] > 0.35 * corr[0]:
            estimates.append(RATE / lag)
    return float(np.median(estimates)) if estimates else 0


def aligned_features(samples, text, words):
    from pocketsphinx import Decoder

    decoder = Decoder(lm=None, samprate=RATE, loglevel="ERROR")
    script = neutral(text)
    decoder.set_align_text(script)
    decoder.start_utt()
    decoder.process_raw(
        (samples.clip(-1, 1) * 32767).astype("<i2").tobytes(), False, True
    )
    decoder.end_utt()
    segments = [
        (s.word.split("(")[0], s.start_frame, s.end_frame + 1)
        for s in decoder.seg() or []
        if s.word[0].isalpha()
    ]
    if [w for w, _, _ in segments] != script.split() or tuple(
        script.split()[-3:]
    ) != words:
        raise ValueError("Incomplete alignment")
    base_pitch = pitch(samples)
    base_rms = np.sqrt(np.mean(samples**2))
    features = {}
    for word, start, end in segments[-3:]:
        part = samples[start * 160 : end * 160]
        f0 = pitch(part)
        if not base_pitch or not f0 or not len(part):
            raise ValueError("Unvoiced candidate")
        features[word] = [
            round(float(x), 5)
            for x in (
                len(part) / len(samples),
                np.sqrt(np.mean(part**2)) / base_rms,
                f0 / base_pitch,
            )
        ]
    return features


def prosody_candidate(features, turn, references):
    if not features or not all(references.get(w) for w in turn.words):
        return "Clarify", 0.0
    # Equal weights on log ratios to the same word in development recordings.
    scores = {
        w: float(np.mean(np.log(features[w] / np.median(references[w], axis=0))))
        for w in turn.words
    }
    best = max(scores, key=scores.get)
    matches = [e.key for e in turn.edits if e.field == field(best)]
    if len(matches) == 1 and list(scores.values()).count(scores[best]) == 1:
        margin = scores[best] - sorted(scores.values())[-2]
        return matches[0], margin
    return "Clarify", 0.0


def prosody_choice(features, turn, references, floor=0.0):
    edit, margin = prosody_candidate(features, turn, references)
    return edit if margin > floor else "Clarify"


def acoustic_floor(development, records, refs):
    # Exploratory conservative rule. Reject margins at or below any erroneous
    # proposal on development turns, including proposals on controls.
    floor = 0.0
    for cid, turn, target in development:
        edit, margin = prosody_candidate(records[cid]["features"], turn, refs)
        if edit != "Clarify" and edit != target:
            floor = max(margin, floor)
    return floor


def transcriber(path):
    from transformers import WhisperForConditionalGeneration, WhisperProcessor

    processor = WhisperProcessor.from_pretrained(path, local_files_only=True)
    model = WhisperForConditionalGeneration.from_pretrained(
        path, local_files_only=True
    ).eval()

    def transcribe(samples):
        inputs = processor(
            samples, sampling_rate=RATE, return_tensors="pt", return_attention_mask=True
        )
        ids = model.generate(**inputs, do_sample=False, num_beams=1, max_new_tokens=64)
        return processor.batch_decode(ids, skip_special_tokens=True)[0].strip()

    return transcribe


def language_model(path):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True).eval()

    def answer(prompt):
        chat = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            add_generation_prompt=True,
            tokenize=False,
        )
        inputs = tokenizer(chat, return_tensors="pt")
        ids = model.generate(**inputs, do_sample=False, max_new_tokens=4)
        return tokenizer.decode(
            ids[0, inputs.input_ids.shape[1] :], skip_special_tokens=True
        ).strip()

    return answer


def collect(folder, *, speech=True, text=True):
    import torch

    torch.set_num_threads(4)
    torch.manual_seed(0)
    fixtures = ROOT / "fixtures"
    development = [
        m
        for m in json.loads((fixtures / "manifest.json").read_text())
        if m.get("script")
    ]
    test = json.loads((fixtures / "holdout.json").read_text())
    dataset = [*development, *test]
    if speech:
        transcribe = transcriber(folder / WHISPER[0].split("/")[1])
        records = {}
        for m in dataset:
            cid = m["id"]
            samples = read_audio(m)
            turn = parse(m["text"], CARTS[m["script"]])
            record = records[cid] = {"sha256": m["sha256"]}
            try:
                record["features"] = aligned_features(samples, m["text"], turn.words)
            except (RuntimeError, ValueError) as exc:
                record.update(features={}, failure=str(exc))
            if m.get("split") == "Holdout":
                record["clean"] = transcribe(samples)
                record["noisy"] = transcribe(noisy(samples, int(cid)))
        save("speech", {"model": WHISPER, "recordings": records})
    if text:
        answer = language_model(folder / QWEN[0].split("/")[1])
        prompts = sorted(
            {text_prompt(m["text"], parse(m["text"], CARTS[m["script"]])) for m in test}
        )
        save("text", {"model": QWEN, "answers": {p: answer(p) for p in prompts}})


def save(name, data):
    (ROOT / "results" / f"local-{name}.json").write_text(
        json.dumps(data, indent=2) + "\n"
    )


def references(meta, records):
    refs = defaultdict(list)
    for m in meta:
        if m["split"] == "Demo" and m.get("script"):
            for word, features in records[m["id"]]["features"].items():
                refs[word].append(features)
    return refs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=ROOT / "private")
    parser.add_argument("--only", choices=["speech", "text"])
    args = parser.parse_args()
    collect(args.models, speech=args.only != "text", text=args.only != "speech")
