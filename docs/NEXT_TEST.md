# Next evaluation protocol · v1

The existing 20 synthetic turns and their outcomes are known. All further comparisons on them are exploratory. The [original checksums](../results/frozen.sha256) verify contents only. The separate tag `human-study-plan-v1` records this prospective design before collecting human data. No human study results are included.

## Offline comparisons

Keep the original P2 policy, prompt and data unchanged. Use the same reviewed transcript and cart for all methods except the ASR check. Count correct and wrong specific proposals on corrections, two-option clarifications, control proposals, and question readbacks separately. Include failures and describe fallbacks. Compare per speaker, script and edited field. No estimates of customer savings.

- Compare B1, always proposing the first candidate, P2 and the existing focus-only rule with a local Qwen2.5-0.5B-Instruct text decision. Give it the previous prompt, cart, menu, transcript and four choices (clarify, verify or propose one of two edits). Greedily decode once per distinct input. Fall back to clarification on invalid output. Never supply clip IDs, targets, pair IDs or speaker information.
- Force-align the reviewed script with PocketSphinx. Compare duration, RMS energy and pitch for each candidate word relative to development references. Only propose when a unique leading word maps to one edit. Retain failures as clarifications.
- Disable each P2 signal separately. Suppress focus by tying options. Set correction and clarity to one, question and hesitation to zero for their respective ablations. Count changed actions or edits. This tests policy dependence on saved scores, not how removing prompts would change model output.
- Explore contextual correction floors of 20%, 25%, 30%, 35%, 40% and 60%. Hold out each development speaker in turn. Prefer fewer wrong proposals including controls, then more correct proposals, then the stricter floor. Refit using both development speakers and report the selected rule separately on the known synthetic test. Keep other thresholds fixed.
- Transcribe the 20 turns with local Whisper tiny.en without a script hint. Repeat with seeded white noise at 10 dB SNR. Regenerate the candidate edits and questions. Use saved scores only for identical audio and requests. Count missing scores explicitly. For changed requests, report the text fallback separately from a full ASR plus Hume measurement.

## Human feasibility study

Start with eight consenting speakers across accents and microphones. Assign four speakers to development and four different speakers to evaluation before recording. This small design checks feasibility. Do not infer a production rate. Follow the [recording guide](RECORDING.md) for consent. Do not commit recordings, identity keys or listener exports.

Each speaker records two matched contrasts, one question, one neutral restatement, one hesitant correction and one spontaneous paraphrase. Capture quiet and noisy versions where possible. Keep related takes in one split. Vary item order and which line needs correction. Give one basket objective at a time without telling the speaker which word to stress.

| Split | Example utterance | Starting lines A / B | Paired intents |
| --- | --- | --- | --- |
| Development | I asked for two large coffees. | 1 large coffee / 2 small coffees | Change A to two / make B large |
| Development | I asked for two large teas. | 2 large coffees / 2 small teas | Switch A to tea / make B large |
| Evaluation | I asked for three small teas. | 3 large teas / 2 small teas | Make A small / change B to three |
| Evaluation | I asked for one small coffee. | 1 small tea / 1 large coffee | Switch A to coffee / make B small |

Use the same prior prompt as the demo. For controls, have the speaker ask whether the order is right or repeat it without requesting a change. For hesitation, give a correction objective with uncertainty. For paraphrases allow natural wording. Store the intended final basket independently of the recorded delivery.

Two listeners independently receive randomized, anonymized audio with the starting cart and prior prompt. Hide targets, model decisions, pair membership and the other listener's answers. Lock the perceived focus, recommended next action and line before reveal. Keep uncertainty, disagreement and unsupported phrasing visible. Compare to each listener separately and to the speaker's intended basket. Report counts by speaker, noise, script and field.

Before evaluating, commit the actual split manifest using anonymous identifiers, hashes, consent scope, exact prompts, chosen thresholds and model revisions. Tag that commit separately. Commit aggregate results afterward. Preserve all takes and exclusions in the private audit log. Reject a proposed policy for trial if it increases wrong proposals or control proposals versus B1 on this sample. Require additional human evidence for quantity. A small zero-error sample cannot establish safety.

## Customer outcomes

Follow the [controlled pilot](PILOT.md) only with permission. Randomize by eligible order and include fallbacks and abandonments. Primary outcome is a correct basket after one follow-up with no further correction through checkout. Compare total follow-ups, wrong suggestions, misacceptances, remakes, transfers, end-to-end latency and total cost per correctly resolved order. Fix acceptable risk and delay with the operator before enrollment.
