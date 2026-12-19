# Can vocal emphasis pick the right follow-up?

**Both text and audio included the intended edit on 12/12 scripted corrections.** The audio policy (P2) proposed one correct change on six and offered both on six. The text rule (B1) offered both on all twelve. We have no customer replies to determine which question resolves the order faster.

> Three new synthetic voices read two familiar scripts. Only one of six matched pairs got two correct proposals. Intended readings are the reference. No independent labels, customer outcomes or savings were measured.

## What changed

The original P1 rule required a 60% correction score even when a caller explicitly referred to an earlier order. That blocked five otherwise strong word matches on the [development set](../results/live.csv). The P2 rule uses the reviewed text to recognize “I asked for” and the audio to choose between two plausible edits.

Only in that case can correction scores from 30% up to but excluding 60% qualify. The correction score must exceed both the question and hesitation scores. The leading word must uniquely identify one edit, reach 60%, and lead the next option by at least 30 percentage points. The clarity, question, hesitation, conflict and exact-match checks still apply. The result is a question requiring customer confirmation.

The [original plan](../results/protocol.md) describes the P2 freeze. The [checksums](../results/frozen.sha256) establish file integrity. The original commit history cannot independently establish the timing of the freeze. Each clip received one live Hume call with the five original questions. Both audio policies used those same answers. B1 had exactly the same transcript, menu, cart, previous prompt and candidate edits, with no audio. It deterministically asks for clarification when two edits fit. These results apply to this specified baseline.

The correction rubric requires the exact line, field and value. A two-option clarification can help the caller but earns no correction credit. Both policies can earn credit for clarifying a neutral statement or reading back an order when the caller asks a question.

## New voices

| Measure | B1 text | P1 original audio | P2 revised audio |
| --- | ---: | ---: | ---: |
| All targets met | 4/20 | 6/20 | **10/20** |
| Correct specific proposals on corrections | 0/12 | 2/12 | **6/12** |
| Clarifications on corrections | 12/12 | 10/12 | **6/12** |
| Wrong proposals among specific proposals | N/A | 0/2 | 0/6 |
| Both corrections correct in a matched pair | 0/6 | 0/6 | **1/6** |
| Specific proposals on controls | 0/8 | 0/8 | 0/8 |
| Question controls correctly verified | 0/4 | 0/4 | 0/4 |
| Neutral controls correctly clarified | 4/4 | 4/4 | 4/4 |

The exact-action rubric counts six P2 wins versus B1. Both met four targets and missed ten. A useful two-option question gets zero correction credit under this rubric. P2 added four correct confirmations over P1. The sample includes only three synthetic voices from one engine, with repeated scripts and correlated turns. Six correct proposals are too few to estimate a production error rate.

### What could a fixed transcript rule get right?

Group the [20 turns](../fixtures/holdout.json) by transcript and cart. The previous prompt and menu stay fixed. For the coffee script, three turns each call for quantity, size, clarification and verification. For tea, three each call for product and size, one for clarification and one for verification. Even choosing the most common answer after seeing these targets, a deterministic rule with only those inputs could match at most **3 + 3 = 6 of 20** exact actions. P2 matched ten. This is a retrospective bound on this particular scoring rule. A real agent may have other context, and an open clarification could still resolve the order in one turn.

## A matched win

The same voice says “When I placed my order a few minutes ago, I asked for two large teas.” The cart contains two large coffees on A and two small teas on B. B1 asks the same two-option question in both cases. P1 also clarifies because the correction scores are 32.58% and 38.12%.

- [Clip 53520](../fixtures/audio/53520.wav) gives “teas” 85.39%. P2 asks whether to change A from coffee to tea and leave B alone.
- [Clip 53958](../fixtures/audio/53958.wav) gives “large” 76.11%. P2 asks whether to change B from small to large and leave A alone.

**Focus swap check.** Exchanging only the focus distributions within each correction pair, while preserving the other four scores and context, reduced correct proposals from 6/12 to 0/12. Both decisions in the example above reversed. This checks that the matched emphasis signal affects selection. The swapped data are a diagnostic and do not describe real calls.

## Where it still fails

[Clip 74652](../fixtures/audio/74652.wav) gives “large” 81.73% and leads by 67.12 points, but its correction score of 29.87% falls just below the frozen 30% floor. P2 asks for clarification. We kept this miss. None of the three quantity targets succeeded, and all four question controls were clarified instead of verified. The question scores ranged from 9.79% to 22.45%.

### Why quantities failed

| Clip | “two” | “large” | “coffees” |
| --- | ---: | ---: | ---: |
| [54652](../fixtures/audio/54652.wav) | 12.03% | 30.74% | 54.78% |
| [83399](../fixtures/audio/83399.wav) | 14.99% | 26.82% | 55.63% |
| [17480](../fixtures/audio/17480.wav) | 19.48% | 30.02% | 48.07% |

The cart already contains coffee on both lines. “Coffees” leads each time but identifies no edit. Even restricting the choice to the two editable fields leaves “large” ahead of “two” in every take. Relaxing the correction floor alone cannot recover these cases. The [next study](NEXT_TEST.md) changes the number, beverage and target line and asks independent listeners what they heard.

The development recordings separately yielded 5/8 correct specific proposals for P2 versus 0/8 for both earlier methods. Those clips informed the change and are excluded from the new-voice result. The next test should use independently labeled, authorized human audio with new wording, difficult quantity contrasts, neutral restatements and actual questions.

## What the five questions contribute

| Hume question | Choices | Why use this format? |
| --- | --- | --- |
| Which word stands out? | Candidate words, other, unclear | One choice compares competing words. Other and unclear let a listener avoid a forced edit. |
| Is this a correction? | Yes or no | A separate judgment distinguishes correcting a detail from simply emphasizing it. |
| Is the caller asking a question? | Yes or no | A readback may be appropriate even when one word stands out. |
| Does the caller sound hesitant? | Yes or no | Hesitation can coexist with strong word focus and make a leading suggestion risky. |
| Is the recording clear? | Yes or no | Clarity is a prerequisite for acting on any other judgment. Poor clarity triggers a repeat. |

The [request builder](../hume_client.py) sends all five questions together. The [parser](../candidates.py) enumerates edits. The [policy](../policy.py) applies a 75% clarity floor, a 60% question threshold and a 55% hesitation threshold alongside the focus and correction checks. Explicit line references and conflicts constrain which edits can be proposed. All decisions are read-only.

## What the word scores caught

The following checks revisit the saved results **after** the primary comparison. The original policy and test result stay fixed.

**Did the question include the intended change?** Give credit when a question either proposes the correct edit or explicitly offers it alongside the other plausible change. Text and P2 both covered **12/12** corrections. Text always named both alternatives. P2 narrowed six to a single correct proposal. Neither rubric can tell us whether a caller actually resolved the order in one reply.

| Check across six matched correction pairs | Both readings passed |
| --- | ---: |
| Each intended word scored higher in its own reading than in its partner | 6/6 |
| Each intended word ranked first among all options in its own recording | 3/6 |
| The full policy proposed the intended edit in both recordings | 1/6 |

The first comparison requires two recordings. A live caller usually supplies only one. Across individual corrections the intended word ranked first on 9/12 turns, including all six size and three product targets. The model favored the product word on all three quantity targets. The policy made two correct proposals out of four corrections per voice. The six pairs share only three synthetic voices and two scripts, limiting what we can infer about new speakers.

## Public audio check

Does the same word stand out more when a person accents it? In **Demo**, reveal the paired decisions, then choose **Compare public recordings**. The app verifies and replays the original responses for this separate exercise. The two human pairs come from the University of Edinburgh. The source filenames specify each recording condition.

| Word | Normal reading | Accented reading | Increase |
| --- | ---: | ---: | ---: |
| pretty | [43.53%](../fixtures/audio/1266.wav) | [98.22%](../fixtures/audio/3487.wav) | 54.69 points |
| cheap | [62.50%](../fixtures/audio/1656.wav) | [99.44%](../fixtures/audio/7063.wav) | 36.94 points |

In both pairs the probability rose, but the same word also led in the normal take. A leading word alone tells a conversation designer little about whether a caller intends a correction. These examples compare two deliveries of the same sentence. They cannot establish which line to edit on an order.

On four separate **synthetic E-VOC** clips the model’s leading word matched the [published listener plurality](../fixtures/manifest.json) on [three of four](../results/live.csv). On [7004](../fixtures/audio/7004.wav), four of seven votes went to “always” while the model gave “breakfast” 94.52%. Both examples of “Your order is ready for pickup” matched the plurality, once for “order” and once for “pickup.” These selected clips have no cart. All eight stay outside the ordering experiment and personal review. See [audio credits and licenses](ENGINEERING.md#audio-and-attribution).

## How sensitive are the decisions?

Only one threshold changes in each replay. Lowering the contextual correction floor permits more proposals. A mistaken proposal can steer a caller toward the wrong basket, while a missed proposal leaves the two-option clarification available. These examples contain too few mistakes to estimate that trade-off in production.

| Correction floor | Exact targets | Correct proposals | Wrong proposals |
| --- | ---: | ---: | ---: |
| 25% | 12/20 | 8/12 | 0 |
| 29% | 12/20 | 8/12 | 0 |
| **30% as tested** | **10/20** | **6/12** | **0** |
| 35% | 9/20 | 5/12 | 0 |
| 40% | 7/20 | 3/12 | 0 |
| 60% | 6/20 | 2/12 | 0 |

Removing every other audio gate and requiring only a compatible leading word at 60% with a 30-point margin also matched 12/20. This sample gives no evidence that the extra correction gate prevented a wrong proposal. Test the simpler rule on fresh cases with misleading emphasis, hesitation and neutral restatements before choosing a new cutoff.

| Question threshold | Correct readbacks | Unwanted readbacks | Exact targets |
| --- | ---: | ---: | ---: |
| **60% as tested** | **0/4** | **0/16** | **10/20** |
| 20% | 1/4 | 5/16 | 8/20 |
| 15% | 3/4 | 8/16 | 9/20 |
| 10% | 3/4 | 13/16 | 4/20 |

Question and non-question scores overlap. At 15%, eight other turns receive unwanted readbacks. The [P3 development replay](DEVELOPMENT.md) tested whether the speaker seeks confirmation and changed the rule. It caught both question controls on familiar recordings. A fresh test with independently labeled human deliveries would help distinguish a wording problem from an ambiguous recording.

## Alternative strategies

These are **exploratory** comparisons on already seen data. The first three numeric columns count outcomes on 12 corrections. The last two cover eight controls, including four questions. Readbacks can also occur on corrections, so the first three columns need not sum to twelve.

| Strategy | Right edit | Wrong edit | Asked both | Control edits | Questions read back |
| --- | ---: | ---: | ---: | ---: | ---: |
| Text · B1 | 0 | 0 | 12 | 0 | 0/4 |
| Text · first edit | 6 | 6 | 0 | 8 | 0/4 |
| Text · Qwen | 0 | 0 | 12 | 0 | 0/4 |
| Acoustic features | 11 | 0 | 1 | 6 | 0/4 |
| Acoustic · margin | 1 | 0 | 11 | 2 | 0/4 |
| Hume · focus only | 8 | 0 | 4 | 0 | 0/4 |
| Hume · P2 | 6 | 0 | 6 | 0 | 0/4 |
| Hume · refit | 6 | 0 | 6 | 0 | 0/4 |

- **Always choose the first edit** illustrates the balanced pairs. Identical text and cart imply the same deterministic choice for both readings. If a method always proposes, one proposal per pair must be wrong.
- **Qwen2.5-0.5B-Instruct** gets the reviewed text, prior prompt, menu, cart and four choices. It decoded greedily once per unique input and chose clarification both times. See the [two prompts and raw answers](../results/local-text.json). Invalid output falls back to clarification. Two prompts from one small model say little about other models or less constrained conversations.
- **Acoustic features** use PocketSphinx to align the reviewed words. Divide duration, RMS amplitude and median voiced pitch by their utterance references. For each word, take the mean log ratio of those three features to that word’s development medians. Propose only when the top word uniquely selects one edit. An alignment failure, tie or incompatible word yields clarification. This heuristic has no separate correction detector. It gets all three quantity cases right but proposes edits on six controls. All 32 alignments completed. Completion alone cannot verify word boundaries.
- **Acoustic margin** is an additional post-hoc check motivated by those control errors. Require a lead strictly above the largest margin of any incorrect development proposal (0.227 in mean log units, rounded). This rejects every development proposal. On the new voices it retains only one correct edit and still proposes on two controls. The small development set offers little guidance for a reliable cutoff.
- **Focus only** keeps just the 60% word share and 30-point margin checks with one compatible edit. It recovered two extra proposals here. This result warrants a fresh comparison with misleading emphasis, noise and hesitation.
- **Refit** searches only the contextual correction floor. Within the 12 development turns, leaving one speaker out selected 35% for the af_heart test fold and 30% for am_michael. Together those folds yielded 4/8 correct proposals. Fitting on both development voices selected 30%, identical to P2. The [selection rule](NEXT_TEST.md) prioritizes avoiding wrong and control proposals. Two folds are too few to establish stability.

### What changed when each signal was removed?

| Signal disabled | Decisions changed out of 20 | Correct proposals out of 12 | Wrong or control proposals |
| --- | ---: | ---: | ---: |
| Word focus | 6 | 0 | 0 |
| Correction | 2 | 8 | 0 |
| Question | 0 | 6 | 0 |
| Hesitation | 0 | 6 | 0 |
| Clarity | 0 | 6 | 0 |

The [ablation code](../tools/comparisons.py) ties the focus options, forces correction or clarity to one, or sets question or hesitation to zero, one at a time. This measures policy dependence on saved scores. Removing a prompt from a live request could change the other answers. A zero here does not establish that a check is unnecessary.

## Automatic transcription

Whisper tiny.en transcribed each clip locally with no script hint, then repeated the task with seeded Gaussian white noise at 10 dB SNR. We passed the results through the same parser and regenerated the model questions.

| Input | Same words | Parser accepts | Same two edits | Saved Hume request matches |
| --- | ---: | ---: | ---: | ---: |
| Original recording | 18/20 | 18/20 | 18/20 | 18/20 |
| Added white noise | 9/20 | 9/20 | 9/20 | 0/20 |

On clean audio, the two unsupported transcripts added an opening “And” or rendered “teas” as “T’s”. On the 18 exact matches the replay kept all six correct proposals and asked both options twelve times. Unsupported transcripts stayed analysis-only. This tests automatic transcription through the saved policy on matched requests.

With added noise, “asked” became “ask” on six clips, “teas” became “teams” twice and “coffees” became “coffins” twice. The parser rejected all eleven changed word sequences. The other nine produced the text clarification. Word matching ignores case and punctuation, while replay requires identical recording bytes and question context. **No noisy input could reuse a Hume response.** Measuring noisy audio decisions requires new inference. Synthetic white noise also leaves out overlap, accents and restaurant background speech.

[Per-turn transcripts and acoustic features](../results/local-speech.json) · [Per-turn decisions, folds and ablations](../results/diagnostics.json) · [Local model setup](ENGINEERING.md#optional-local-models)

## Reproduce the comparison

Open **Agreement → Reveal test set → Hear a matching pair**. Use **Inspect a miss** to examine a failure. Revealing scores makes later labels unblinded. All 20 test clips can be replayed without credentials. The comparison below uses the same 20 turns as the exported CSV.

![Agreement and response deadline replay](analysis.png)

The live test used 20 successful requests and 14,260 reported input tokens. Median server request time was 705.5 ms. Nearest-rank p95 was 986 ms. Replay time is excluded.

- [New-voice decisions and model scores](../results/p2-holdout.csv)
- [Original development decisions](../results/p2-demo.csv)
- [Focus swap check](../results/p2-holdout-swap.csv)
- [Exploratory comparisons and underlying run IDs](../results/diagnostics.json) · [Offline replay code](../tools/diagnostics.py)
- [Live request IDs, tokens and timing](../results/p2-requests.csv)
- [New recordings and intended targets](../fixtures/holdout.json)
- [First 20 live responses, including the 12 development orders](../results/live.csv)

Run the following in the repository root with dependencies installed. The benchmark requires no network or API budget.

```sh
shasum -a 256 -c results/frozen.sha256
.venv/bin/python -m tools.benchmark
.venv/bin/python -m tools.diagnostics
.venv/bin/python -m pytest -q
.venv/bin/python tests/browser_smoke.py
```
