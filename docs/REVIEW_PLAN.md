# Say It Right · Review response plan

**Decision to make** — When two changes fit the words, is it worth asking the caller to confirm just one? Keep the two-option question as the fallback. Every proposal still needs confirmation and the demo stays read-only.

## 1. Lead with the trade-off

The [README](../README.md) and demo now lead with this finding.

> Both approaches included the intended change on all 12 scripted corrections. Audio narrowed six to one correct proposal and left six as two-option questions. Either type of question could resolve the order in one reply. We have no customer replies to measure that yet.

Three synthetic voices read two familiar scripts. The targets describe intended delivery. Only one of six pairs got both proposals right. The policy missed all three quantity corrections and all four question readbacks. The [methods section](EVALUATION.md#new-voices) explains the frozen 10/20 versus 4/20 result and why a useful two-option question gets zero correction credit.

| Strategy | Right proposal on 12 corrections | Wrong proposal on 12 corrections | Asked both on 12 corrections | Proposed an edit on 8 controls |
| --- | ---: | ---: | ---: | ---: |
| Text, ask both (B1) | 0 | 0 | 12 | 0 |
| Text, always propose the first candidate | 6 | 6 | 0 | 8 |
| Audio, frozen P2 | 6 | 0 | 6 | 0 |
| Audio, focus only | 8 | 0 | 4 | 0 |

The first-candidate row is a derived check. Each of the [six correction pairs](../fixtures/holdout.json) has identical text and cart within the pair, with opposite targets. Always picking the same candidate gets one right and one wrong per pair. It also proposes on every control. The useful distinction is **when to abstain**. A text model can use context to decide whether to propose, but it gets no clue about which member of an identical pair it heard.

The [focus-only replay](../tools/comparisons.py) requires a compatible word at 60% with a 30-point lead. Its two extra correct proposals are the strongest reason to test a simpler rule on fresh data. This exploratory result came after the [frozen comparison](EVALUATION.md). Keep P2 unchanged for the next comparison.

## 2. Test the failures before tuning

- **Quantity** — In [clips 54652, 83399 and 17480](../results/p2-holdout.csv), “two” scored 12.03%, 14.99% and 19.48%. “Coffees” led each time, even though both lines already contained coffee. Lowering the correction floor cannot make “two” win. Ask blind listeners which word stood out and which line they would change. Vary the number, its position and the competing product in fresh recordings.
- **Questions** — Include genuine readback requests, neutral restatements and hesitant corrections. Count unwanted readbacks alongside recovered questions. The [15% replay](EVALUATION.md#how-sensitive-are-the-decisions) recovered three questions at the cost of eight unwanted readbacks.
- **Comparators** — The [exploratory replay](EVALUATION.md#alternative-strategies) now compares text, acoustic features and Hume on the same clips. The [signal checks](EVALUATION.md#what-changed-when-each-signal-was-removed) disable one signal at a time. Repeat the comparison on new speech before picking a replacement for P2.

## 3. Freeze a fresh human test

The [prospective design](NEXT_TEST.md) and [private pack generator](../tools/blind_study.py) are ready. No speakers have been recruited through this project update. Use consented speakers with varied accents and recording conditions. Start from the [recording guide](RECORDING.md), add new wording and include both matched readings and spontaneous replies. Keep the speaker’s intended basket separate from at least two independent listeners’ blind judgments. Retain disagreements, unclear takes and unsupported wording.

Use speaker-grouped development folds for any threshold selection. Reserve new speakers and scripts for a final test. Commit and tag the protocol, splits, prompts, rules, exclusions and error limits before scoring. Commit results separately. The current checksums verify file contents but cannot establish the original timeline.

**Decision gate** — Compare correct proposals at a common limit on wrong proposals and track control errors separately. Show counts by speaker, script and field. If the extra gates prevent no errors on a sufficiently varied sample, prefer the simpler policy for further testing. Keep quantity on clarification until it has independent support.

## 4. Measure the whole turn before claiming impact

The [offline check](EVALUATION.md#automatic-transcription) ran local speech recognition on clean and noisy clips. Next, test actual caller audio with reviewed text and automatic transcripts. Regenerate candidates and word prompts for each transcript. Log menu and number substitutions, unsupported inputs, timeouts and fallbacks. The existing prompt needs the words, so test partial-transcript overlap separately and discard stale scores. All 20 archived turns are ambiguous. Estimating the savings from calling Hume only on ambiguous turns requires a consecutive sample of ordinary orders.

Use the [order-level reporting tool](../tools/pilot.py) in an authorized [pilot](PILOT.md) and randomize by eligible order against a concise two-option question. Lead with **correct basket after one follow-up, sustained through checkout**. Count unresolved orders, mistaken acceptances, remakes, follow-up turns and end-to-end delay. Estimate cost per correctly resolved order using observed handling time, inference and rework. Keep the two-option approach if targeting adds cost without a measurable customer benefit.
