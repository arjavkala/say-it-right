# Recording the order set

Obtain recording consent and separate permission for public reuse. Keep the originals and consent records outside this repository. The importer prepares files for public reuse. For private review, use the in-app uploader only with permission to process the audio.

Each of two speakers records six separate WAV takes. Give the speaker one script and one intended meaning at a time. Keep the microphone, distance and prior question fixed. Aim for at least five seconds of natural speech without padding. The agent's prior question is “I have two items in your cart. What would you like me to check?” Record only the customer's voice.

**Script A** — Just to make sure we get the order right, I asked for two large coffees.

**Script B** — When I placed my order a few minutes ago, I asked for two large teas.

| WAV filename | Script | Intended delivery |
| --- | --- | --- |
| a-count.wav | A | Stress “two” to add a drink to line A. |
| a-size.wav | A | Stress “large” to resize the drinks on line B. |
| b-drink.wav | B | Stress “teas” to replace the coffees on line A. |
| b-size.wav | B | Stress “large” to resize the teas on line B. |
| question.wav | A | Ask a question with the same words. |
| neutral.wav | A | Make a statement without clear contrast. |

Put each speaker's six files under `speaker1/` and `speaker2/` in the same source directory. Run the following only for recordings approved for public distribution.

```sh
.venv/bin/python -m tools.prepare_orders /path/to/source --public-reuse-authorized
ORDER_SET=recorded .venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

This writes neutral IDs, PCM WAVs and `fixtures/orders.json`. The generated manifest and new audio stay outside version control by default. Verify each take and its publication consent before sharing. The recorded mode replaces all synthetic order turns while keeping the eight listening samples. Leave the default thresholds fixed for both speakers. A reviewer who knows the targets should check the prior-knowledge box. Keep a reviewer blind by showing only the app in Label mode, without this file or the manifest.

## Private listening packs for the next study

Use this separate workflow for the [eight-speaker design](NEXT_TEST.md). It does not change the app or the archived holdout. Record only with permission for the intended review. Voices may identify people even after removing metadata. Keep the source, answer key and completed sheets in restricted storage. The local `private/` directory is ignored by Git.

Create one directory per speaker under `private/quiet/s01` through `s08`. Speakers 01–04 use the two development rows of the protocol. Speakers 05–08 use the two evaluation rows. The first and second scripts refer to those rows in order. Save each take separately. Ask for natural delivery and keep the prior question fixed.

| Filename | Script | Caller objective |
| --- | --- | --- |
| first-a.wav / first-b.wav | First | Correct line A / line B respectively |
| second-a.wav / second-b.wav | Second | Correct line A / line B respectively |
| question.wav | First | Request a readback |
| neutral.wav | First | Restate without committing to a change |
| hesitant.wav | First | Correct B with uncertainty |
| paraphrase.wav | Second | Correct A in the speaker’s own words |

Run once per complete condition. Record a separate noisy set where available. Document incomplete conditions and exclusions in the private log. The tool refuses duplicate audio and incomplete packs.

```sh
.venv/bin/python -m tools.blind_study private/quiet-review --consented-wavs private/quiet
```

Give each independent listener only the WAVs in `listener/` and their own randomized CSV. Keep `answer-key.json` with the study owner. Listeners work in sheet order and return their first judgments before seeing any targets. Enter one of `quantity`, `size`, `product`, `other`, `unclear` under focus. Under action use `A` or `B` to propose a change on that line, or `Clarify`, `Verify`, `Repeat`, `Unclear`. Preserve returned sheets separately before placing completed copies back in the listener directory.

```sh
.venv/bin/python -m tools.blind_study private/quiet-review
```

The output counts agreement on focus and on action including line, plus each listener’s agreement with the scripted objective. An uncertain speaker may warrant clarification even when the script requests a change. Keep disagreements for review. This tool measures listener judgments only. It makes no model calls and cannot verify independence or enforce blinding outside the files.
