# Say It Right

**Which drinks should stay in the order?**

The cart has two large coffees and two small teas. The caller says, “I asked for two large teas.” Should the agent replace the coffees or resize the teas? Both changes fit the transcript. Each leaves a different pair of drinks in the cart.

Say It Right helps a conversation designer at a restaurant ordering platform decide when a voice agent should propose one change and when it should offer both options. Hume Audio Decisions scores the recording. The app checks each proposal against the current order. **Every suggestion requires customer confirmation.** The demo never writes to a cart.

[Watch the 59-second preview](docs/preview.mp4) · [Run locally](#run-locally) · [Inspect the evidence](docs/EVALUATION.md) · [Plan a pilot](docs/PILOT.md)

> Planning to label the clips yourself? Start with the [listening review](docs/LISTENING.md) before watching the preview or reading the results.

![The same order and transcript with two recordings to compare](docs/demo.png)

## Try it in one minute

1. **Demo** — Play both readings, then select **Reveal both decisions**. Look at the line each proposed basket keeps. If the customer wants only two drinks in total, neither proposal is sufficient.
2. **Change only the cart** — Keep the audio, transcript and probabilities fixed. When neither line works with one edit, the agent asks for clarification.
3. **Reveal all 20 results** — Compare the two policies, select **Listen to the miss**, and inspect the five answer distributions under **Upload & ask**. Try the deadline slider to see which results would arrive in time.

**Decision queue** ranks close calls for a conversation designer to review. **Agreement** separates scripted targets from a listener’s own judgments. Expand the matched pairs, thresholds and cost sections to see what changes the decision. All 40 bundled clips have saved responses. The demo, review and benchmarks work without a key.

## What changed with audio?

The comparison used three previously unused synthetic voices, two familiar scripts, 12 corrections and eight controls. Both policies saw the same reviewed text and order context.

| Outcome | Text only | With Hume audio |
| --- | ---: | ---: |
| Exact scripted follow-up | 4/20 | 10/20 |
| Intended edit included in the question, alone or alongside another option | 12/12 | 12/12 |
| Correct specific proposal on a correction | 0/12 | 6/12 |
| Both corrections in a matched pair correct | 0/6 | 1/6 |
| Question controls correctly read back | 0/4 | 0/4 |

**Both approaches named the right option on every correction.** Audio narrowed six to a single correct proposal. The exact-action rubric gives no correction credit for listing both choices, even though either question could resolve the order in one reply. All three quantity corrections were missed.

Across [six matched pairs](docs/EVALUATION.md#what-the-word-scores-caught), both intended words scored higher in their own reading in **6/6** pairs. Both ranked first in **3/6**. The policy proposed the correct change for both readings in **1/6**. See the [five questions](docs/EVALUATION.md#what-the-five-questions-contribute) and [threshold checks](docs/EVALUATION.md#how-sensitive-are-the-decisions).

At a simulated **750 ms** deadline, only three of six proposals arrived in time. The estimated model cost was **$0.000335 per scored turn** at the [published rate](https://dev.hume.ai/audio-decisions/docs/billing). The [customer pilot](docs/PILOT.md) shows how a Director of Conversational AI could measure correct resolution through checkout, response time and remakes. Those outcomes remain unmeasured.

The [listening library](docs/ENGINEERING.md#audio-and-attribution) includes four public human recordings from Edinburgh and four synthetic E-VOC clips with listener votes. All 32 restaurant recordings are synthetic. For a personal comparison, [export the listener table](docs/LISTENING.md#sharing-a-completed-comparison) after labeling. The scripted results above contain no personal judgments.

## Run locally

Use Python 3.11. The browser bundle, font, recordings and saved responses are included.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open [Say It Right](http://127.0.0.1:8501/) or the [guided listening review](http://127.0.0.1:8501/?review=1). Save a checkpoint before closing a review. After all 20 labels are locked, select **Compare with Hume** and download the label table.

**Upload & ask** accepts WAV or MP3 audio. With live scoring enabled, the five questions work without a transcript or cart. For order suggestions, add a checked transcript, select a cart and confirm a single speaker. New inference requires a server-side Hume key. The app does not transcribe audio. See [setup, privacy and deployment](docs/ENGINEERING.md).

## Reproduce the test

From the repository root, use the saved responses and a zero-request budget.

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m tools.benchmark
.venv/bin/python -m tools.diagnostics
.venv/bin/python -m pytest -q
```

The [engineering guide](docs/ENGINEERING.md) covers the browser test, frontend build and audio attribution. The [development replay](docs/DEVELOPMENT.md) explores a second set of questions on the original 12 clips. Those clips informed tuning and stay separate from the 20-turn result above.
