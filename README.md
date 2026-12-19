# Say It Right

**Can a voice agent ask a more specific question without suggesting the wrong change?**

The cart has two large coffees and two small teas. The caller says, “I asked for two large teas.” Should the agent replace the coffees or resize the teas? Both changes fit the transcript. Each leaves a different pair of drinks in the cart.

A **Director of Conversational AI** at a restaurant ordering platform has to balance remakes against longer calls. Say It Right gives their conversation designer a way to review when a voice agent should propose one change and when it should offer both options. Hume Audio Decisions scores the recording. The app checks each proposal against the current order. **Every suggestion requires customer confirmation.** The demo never writes to a cart.

**[1. Try the demo](#try-it-in-one-minute) → [2. Inspect the evidence](#what-changed-with-audio) → [3. Plan a pilot](docs/PILOT.md)**

[Watch the 59-second preview](docs/preview.mp4) · [Run locally](#run-locally) · [Read the full evaluation](docs/EVALUATION.md)

> Planning to label the clips yourself? Start with the [listening review](docs/LISTENING.md) before watching the preview or reading the results.

![The same order and transcript with two recordings to compare](docs/demo.png)

## Try it in one minute

1. **Demo** — Play both readings, then select **Reveal both decisions**. Look at the line each proposed basket keeps. If the customer wants only two drinks in total, neither proposal is sufficient.
2. **Change only the cart** — Keep the audio, transcript and probabilities fixed. When neither line works with one edit, the agent asks for clarification.
3. **Neither change fits** — Walk through a caller rejecting both proposals. Ask for the whole order and read it back before confirmation.
4. **Compare public recordings** — Hear the same words with and without emphasis in human speech. Check where the model disagrees with published listener votes on a separate synthetic set.
5. **Reveal all 20 results** — Compare strategies, hear the quantity misses and try a response deadline. Open **Decision queue** to inspect the six questions that changed first.

For a fresh recording, open **Upload & ask**. New probabilities require live scoring on the server. With a checked transcript and one of two carts, the app can also suggest a follow-up for supported coffee and tea requests.

All 40 clips have saved responses. **Agreement** contains the results and any personal listening judgments. **Decision queue** is for inspecting individual cases. Neither needs a key.

## What changed with audio?

**Both approaches included the intended edit on all 12 scripted corrections.** Text offered both choices every time. Audio narrowed six to a single correct proposal. Either question could resolve the order in one reply.

| On the same 12 corrections | Text only (B1) | Hume audio (P2) |
| --- | ---: | ---: |
| Correct single edit proposed | 0 | 6 |
| Wrong single edit proposed | 0 | 0 |
| Both options offered | 12 | 6 |

> **Limits** · Three synthetic voices, two familiar scripts and reviewed text. Only **1/6** pairs received both correct proposals. P2 missed **3/3** quantity corrections and **4/4** question readbacks. The targets describe intended delivery. No independent listener labels, customer replies, checkout outcomes or savings were measured.

**When should the agent hold back?** The local Qwen text model offered both choices on both scripts. Always choosing the first edit gets six right and six wrong. A simple rule using duration, loudness and pitch gets **11/12** right but also suggests edits on **6/8** controls. The Hume focus-only rule gets **8/12** right with no wrong or control proposals here. The [exploratory comparison](docs/EVALUATION.md#alternative-strategies) includes a text model and tests each of the five signals separately.

**What happens with automatic transcription?** [Whisper tiny.en](docs/EVALUATION.md#automatic-transcription) preserved both edits on **18/20** original recordings and **9/20** with added white noise. No noisy recordings were sent to Hume.

**What would make this worth using?** At a simulated 750 ms deadline, three of the six proposals arrived in time. The [pilot](docs/PILOT.md) compares correct resolution after one follow-up through checkout, including late responses and errors. Use the [study protocol](docs/NEXT_TEST.md) and [blind listening packs](docs/RECORDING.md#private-listening-packs-for-the-next-study) to collect human evidence first.

## How a suggestion is made

```mermaid
flowchart LR
  T[Reviewed transcript + cart] --> C[Allowed single-field edits]
  A[Recording + reviewed words] --> H[Hume · five scores]
  C --> P{Read-only policy}
  H --> P
  P --> Q[Repeat, clarify or read back]
  P --> S[Propose one edit for confirmation]
```

All 32 restaurant clips are synthetic. The [listening library](docs/ENGINEERING.md#audio-and-attribution) also includes four public human recordings from Edinburgh and four synthetic E-VOC clips with listener votes. In both human pairs the same word led in both readings, even though its probability rose sharply with emphasis. The top word matched the listener plurality on 3/4 E-VOC clips. [These eight clips](docs/EVALUATION.md#public-audio-check) stay outside the ordering benchmark.

## Run locally

Use Python 3.11. The browser bundle, font, recordings and saved responses are included.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open [Say It Right](http://127.0.0.1:8501/) or the [guided listening review](http://127.0.0.1:8501/?review=1). Save a checkpoint before closing a review. After all 20 labels are locked, select **Compare with Hume** and download the label table.

**Upload & ask** accepts WAV or MP3 audio. With live scoring enabled, the five questions work without a transcript or cart. For order suggestions, add a checked transcript, select a cart and confirm a single speaker. New inference requires a server-side Hume key. The interactive app uses reviewed text. A separate [offline speech recognition check](docs/EVALUATION.md#automatic-transcription) uses saved local model outputs. See [setup, privacy and deployment](docs/ENGINEERING.md).

## Reproduce the test

From the repository root, use the saved responses and a zero-request budget.

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m tools.benchmark
.venv/bin/python -m tools.diagnostics
.venv/bin/python -m pytest -q
```

The [engineering guide](docs/ENGINEERING.md) covers the browser test, frontend build and audio attribution. The [development replay](docs/DEVELOPMENT.md) explores a second set of questions on the original 12 clips. Those clips informed tuning and stay separate from the 20-turn result above.
