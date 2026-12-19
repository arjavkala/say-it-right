import json

import numpy as np
import pytest

import policy
from candidates import CARTS, parse
from studio.session import ROOT, samples
from tools.comparisons import SIGNALS, asr_check, calibrate, count, without
from tools.local_models import (
    acoustic_floor,
    noisy,
    pitch,
    prosody_choice,
    references,
    text_choice,
    text_prompt,
)

TEXT = "I asked for two large coffees."
TURN = parse(TEXT, CARTS["A"])
SCORES = {
    "focus": {"two": 0.8, "large": 0.15, "coffees": 0.05},
    "repair": 0.35,
    "clear": 0.9,
    "query": 0.1,
    "hesitate": 0.1,
}


def test_local_text_prompt_is_blind_and_deduplicated():
    archive = json.loads((ROOT / "results/local-text.json").read_text())
    prompts = set()
    for cid, m in samples().items():
        if m["split"] != "Holdout":
            continue
        turn = parse(m["text"], CARTS[m["script"]])
        prompt = text_prompt(m["text"], turn)
        assert (
            cid not in prompt and m["pair"] not in prompt and m["creator"] not in prompt
        )
        assert m["text"] in prompt and all(str(line) in prompt for line in turn.cart)
        prompts.add(prompt)
    assert len(prompts) == 2 and prompts == archive["answers"].keys()


@pytest.mark.parametrize(
    "letter,result",
    [
        ("A", "Clarify"),
        ("B", "Verify"),
        ("C", "A.quantity.2"),
        ("D", "B.size.large"),
        ("C or D", "Clarify"),
        ("", "Clarify"),
    ],
)
def test_model_output_is_constrained(letter, result):
    assert text_choice(letter, TURN) == result


def test_ablation_changes_one_signal_and_leaves_input_untouched():
    original = json.dumps(SCORES)
    for signal in SIGNALS:
        changed = without(SCORES, signal)
        assert [k for k in changed if changed[k] != SCORES[k]] == [signal]
    assert json.dumps(SCORES) == original


def test_calibration_is_speaker_disjoint_and_penalizes_unsafe_controls():
    good = (TURN, SCORES, "A.quantity.2")
    bad = (TURN, SCORES, "Verify")
    cv = calibrate({"a": [good], "b": [bad]})
    assert cv["folds"]["a"]["floor"] == 60
    assert cv["folds"]["b"]["floor"] == 35
    assert cv["refit"] == 60 and policy.CLAIM_REPAIR_MIN == 0.30
    with pytest.raises(ValueError):
        calibrate({"a": [good]})


def test_noise_and_evidence_reuse():
    signal = np.sin(2 * np.pi * 200 * np.arange(16000) / 16000).astype("float32")
    assert pitch(signal) == pytest.approx(200, abs=3)
    noise = noisy(signal, 42) - signal
    assert np.mean(signal**2) / np.mean(noise**2) == pytest.approx(10)
    assert asr_check(TURN, TEXT, TEXT, True, SCORES)["action"] == "A.quantity.2"
    for transcript, clean in ((TEXT, False), (TEXT.lower(), True), (TEXT[:-1], True)):
        check = asr_check(TURN, TEXT, transcript, clean, SCORES)
        assert check["same_edits"] and check["same_words"] and not check["replayable"]
        assert check["action"] == "Clarify"
    changed = asr_check(TURN, TEXT, "two large lattes", True, SCORES)
    assert not changed["supported"] and changed["action"] == "Analysis only"


def test_prosody_uses_only_development_words_and_abstains_on_ties():
    feat = dict.fromkeys(TURN.words, [1.0, 1.0, 1.0])
    records = {"1": {"features": feat}}
    meta = [
        {"id": "1", "split": "Demo", "script": "A"},
        {"id": "2", "split": "Holdout", "script": "A"},
    ]
    refs = references(meta, records)
    assert prosody_choice({}, TURN, refs) == "Clarify"
    assert prosody_choice(feat, TURN, refs) == "Clarify"
    assert prosody_choice(dict(feat, two=[2, 1, 1]), TURN, refs) == "A.quantity.2"
    assert prosody_choice(dict(feat, coffees=[3, 2, 2]), TURN, refs) == "Clarify"


def test_acoustic_margin_rejects_an_equal_control_lead():
    feat = dict.fromkeys(TURN.words, [1.0, 1.0, 1.0])
    refs = {word: [v] for word, v in feat.items()}
    proposed = dict(feat, two=[2, 1, 1])
    records = {"a": {"features": proposed}}
    floor = acoustic_floor([("a", TURN, "Verify")], records, refs)
    assert floor > 0 and prosody_choice(proposed, TURN, refs, floor) == "Clarify"
    assert (
        prosody_choice(dict(feat, two=[3, 1, 1]), TURN, refs, floor) == "A.quantity.2"
    )


def test_all_strategies_reconcile_to_clips():
    study = json.loads((ROOT / "results/diagnostics.json").read_text())["study"]
    items = list(study["predictions"].values())
    assert len(items) == 20
    for name, summary in study["methods"].items():
        assert summary == count(
            [item["methods"][name] for item in items], [i["target"] for i in items]
        )
        assert summary["right"] + summary["wrong"] + summary["both"] <= 12
    first = study["methods"]["Text · first edit"]
    assert (first["right"], first["wrong"], first["controls"]) == (6, 6, 8)
    assert study["methods"]["Hume · P2"]["right"] == 6
    assert study["methods"]["Hume · focus only"]["right"] == 8
    assert study["ablations"]["focus"]["changed"] == 6
    assert study["ablations"]["repair"]["changed"] == 2
    acoustic = study["methods"]["Acoustic features"]
    assert acoustic["right"] == 11 and acoustic["controls"] == 6
    assert study["asr"]["clean"]["same_edits"] == 18
    assert study["asr"]["clean"]["fallback_replay"]["right"] == 6
    assert study["asr"]["noisy"]["same_edits"] == 9
    assert study["asr"]["noisy"]["replayable"] == 0
