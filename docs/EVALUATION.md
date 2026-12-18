# Can vocal emphasis pick the right follow-up?

**The default audio policy (P2) met 10 of 20 targets (50%) on three previously unused synthetic voices. The text baseline met 4 of 20 (20%).** The six additional successes were specific confirmation questions on ambiguous orders. None of the six proposed the wrong edit. The agent made no changes to any cart.

This is a small test of question selection on familiar scripts. Its targets are the intended readings given to a speech synthesizer. No independent reviewer labels, customer outcomes or monetary savings were measured.

## What changed

The original P1 rule required a 60% correction score even when a caller explicitly referred to an earlier order. That blocked five otherwise strong word matches on the [development set](../results/live.csv). The P2 rule uses the reviewed text to recognize “I asked for” and the audio to choose between two plausible edits.

Only in that case can correction scores from 30% up to but excluding 60% qualify. The correction score must exceed both the question and hesitation scores. The leading word must uniquely identify one edit, reach 60%, and lead the next option by at least 30 percentage points. The clarity, question, hesitation, conflict and exact-match checks still apply. The result is a question requiring customer confirmation.

We froze the [rules and protocol](../results/protocol.md) before requesting the new scores. Each clip received one live Hume call with the five original questions. Both audio policies used those same answers. B1 had exactly the same transcript, menu, cart, previous prompt and candidate edits, with no audio. It deterministically asks for clarification when two edits fit. These results apply to this specified baseline.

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

P2 won six turns versus B1 and lost none. Both met four targets and missed ten. P2 added four correct confirmations over P1. The sample includes only three synthetic voices from one engine, with repeated scripts and correlated turns. Six correct proposals are too few to estimate a production error rate.

## A matched win

The same voice says “When I placed my order a few minutes ago, I asked for two large teas.” The cart contains two large coffees on A and two small teas on B. B1 asks the same two-option question in both cases. P1 also clarifies because the correction scores are 32.58% and 38.12%.

- [Clip 53520](../fixtures/audio/53520.wav) gives “teas” 85.39%. P2 asks whether to change A from coffee to tea and leave B alone.
- [Clip 53958](../fixtures/audio/53958.wav) gives “large” 76.11%. P2 asks whether to change B from small to large and leave A alone.

**Focus swap check.** Exchanging only the focus distributions within each correction pair, while preserving the other four scores and context, reduced correct proposals from 6/12 to 0/12. Both decisions in the example above reversed. This checks that the matched emphasis signal affects selection. The swapped data are a diagnostic and do not describe real calls.

## Where it still fails

[Clip 74652](../fixtures/audio/74652.wav) gives “large” 81.73% and leads by 67.12 points, but its correction score of 29.87% falls just below the frozen 30% floor. P2 asks for clarification. We kept this miss. None of the three quantity targets succeeded, and all four question controls were clarified instead of verified. The question scores ranged from 9.79% to 22.45%.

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

The separate public listening samples provide a smaller check. The leading word matched the published plurality on [three of four E-VOC samples](../results/live.csv). These selected clips have no cart and never contribute to the ordering results.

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
