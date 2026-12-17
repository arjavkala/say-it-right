# Development replay on the original 12 orders

**P3 matched 11 of 12 intended follow-ups on the original synthetic orders.** Text alone matched 2 and the prior audio policy matched 7. The four gains over P2 were one quantity confirmation, one size confirmation and two order readbacks. All seven specific proposals identified the intended line, field and value. Neither the text baseline nor any audio policy writes to the cart.

These 12 clips informed the prompts and thresholds. The results describe development performance. The 20 newer recordings were excluded from P3 development and testing. Targets describe intended synthetic delivery. There are no independent listener labels or measured customer outcomes here.

| Intended follow-up | Text B1 | Audio P2 | Audio P3 |
| --- | ---: | ---: | ---: |
| Confirm quantity | 0/2 | 0/2 | **1/2** |
| Confirm size | 0/4 | 3/4 | **4/4** |
| Confirm product | 0/2 | 2/2 | 2/2 |
| Verify the order on a question | 0/2 | 0/2 | **2/2** |
| Clarify a neutral reading | 2/2 | 2/2 | 2/2 |
| All turns | 2/12 | 7/12 | **11/12** |
| Both turns correct in a pair | 0/6 | 2/6 | **5/6** |

## Hear the difference

Open **Agreement → Replay P3 → Hear a matching pair**. The same speaker says “Just to make sure we get the order right, I asked for two large coffees.” Line A has one large coffee. Line B has two small coffees. Text alone supports either change.

- On [8740](../fixtures/audio/8740.wav), “coffees” leads the broad focus question at 47.06%. Comparing just the number and size gives “two” 56.47%, “large” 19.12% and “neither” 24.41%. Correction scores 61.67%. P3 asks whether to change line A from one to two.
- On [1004](../fixtures/audio/1004.wav), “large” gets 77.66% of broad focus, supporting a size check on line B under both P2 and P3. The separate comparison also favors “large” at 89.58%.
- On [7143](../fixtures/audio/7143.wav), the missed quantity correction, “coffees” gets 76.06% of broad focus. “Two” leads “neither” by only 3.63 points in the comparison. P3 asks which detail to change. Select **Inspect a miss** to hear it.

## How the new decisions work

[The policy](../studio/p3.py) keeps P2 decisions unless P2 would clarify a clear, complete “I asked for” request with two plausible edits, no named line, no strong overall emphasis and hesitation below 55%. Low clarity, explicit questions, existing matches and strong conflicting emphasis retain their earlier handling.

**Readback.** With correction below 60% and confirmation seeking at least 60%, P3 reads back the current cart and asks whether it is right. The original broad question scores were only 13.23% and 13.32% on the two question controls, lower than on either neutral reading. The new rule tests whether a readback would be useful. It does not establish that the speaker used a particular intonation.

| Clip | Intended delivery | Seeking confirmation | Correction | P3 |
| --- | --- | ---: | ---: | --- |
| [2840](../fixtures/audio/2840.wav) | Question | 60.57% | 57.21% | Verify |
| [1542](../fixtures/audio/1542.wav) | Neutral | 58.08% | 67.34% | Clarify |
| [8096](../fixtures/audio/8096.wav) | Question | 62.28% | 58.73% | Verify |
| [2439](../fixtures/audio/2439.wav) | Neutral | 61.68% | 63.88% | Clarify |

**Specific confirmation.** With correction at least 60% and quantity and size as the two possible edits, a focused comparison must select one spoken word with at least 50% and a lead of at least 20 percentage points over the runner-up, including “neither.” No other result authorizes a proposal. [7402](../fixtures/audio/7402.wav) gained a size confirmation this way.

## How much does the audio matter?

All policies saw the same reviewed transcript, cart and valid edits. The listener questions excluded targets, pair IDs and order metadata. B1 always clarified these two-way ambiguities. P1 and P2 used the original five listener scores, which exactly matched their saved values on all 12 clips. Q2 added the direct comparison, confirmation seeking and two diagnostic questions about number accent and final pitch. Those last two scores do not drive decisions.

[Offline checks](../results/p3-signals.csv) changed one input at a time with the policy fixed. Replacing the direct comparison with a tie reduced the score to 9/12. Setting confirmation seeking to zero also reduced it to 9/12. Swapping only the comparison between matched clips changed 8740 from quantity to size. Swapping only confirmation seeking reduced the total to 10/12. These checks show how the rules use the signals. They cannot establish whether each additional question improves performance on unseen orders.

The thresholds are sensitive. Raising the confirmation threshold from 60% to 65% loses both readbacks. Raising the direct comparison threshold from 50% to 60% loses the quantity win. For a future evaluation, keep the prompts, gates, targets and baseline fixed before collecting any additional evidence.

## Reproduce offline

Run these commands from the project root. They use only the original orders and their saved responses.

```sh
.venv/bin/python -m pytest -q tests/test_p3.py
.venv/bin/python -m tools.benchmark_p3
```

The [full comparison](../results/p3-demo.csv) includes all run IDs, scores, outcomes and reasons. Q2 used 10,762 reported input tokens across 12 successful Hume calls versus 8,127 for Q1. One connection failure was retried. Replays use zero requests. P3 is available as a separate read-only comparison. Exit replay to return to P2 and the original session.
