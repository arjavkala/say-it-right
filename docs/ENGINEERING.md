# Running and inspecting Say It Right

Start with the [local setup](../README.md#run-locally). The Streamlit entry point is [app.py](../app.py). Run commands from the repository root with Python 3.11.

## How a turn becomes a question

| Step | Implementation | Behavior |
| --- | --- | --- |
| Validate audio | [audio.py](../audio.py) | Decode a WAV or MP3, reject invalid or silent audio and build the waveform. |
| Identify plausible edits | [candidates.py](../candidates.py) | Use the reviewed words and current cart to enumerate single-field changes. |
| Ask Hume | [hume_client.py](../hume_client.py) | Send one choice and four binary questions together, or validate a saved response against its input signature. |
| Choose the follow-up | [policy.py](../policy.py) | Compare the text baseline with the audio-assisted policy. The [evaluation](EVALUATION.md) explains each threshold. |
| Inspect the result | [studio](../studio/) and [web](../web/) | Keep sessions separate, rank possible actions, compare labels and export results. |

The queue groups Repeat, Clarify, Verify and Confirm in that order. Within each group, smaller gaps between the two highest word scores come first. General audio and failed requests appear separately. Each snapshot preserves the first valid result and its request history. The threshold experiment reuses scores. Restore P2 to return to the original comparison.

## Live analysis and privacy

The default checkout works with saved responses. To enable live requests, copy the settings from [secrets.example.toml](../.streamlit/secrets.example.toml) to a local `.streamlit/secrets.toml` and enter a Decisions-enabled key. You can also set `HUME_API_KEY` in the server environment. Configure each setting in one place. Streamlit can overwrite environment variables with top-level values from user or project secrets files, even a blank key or a zero request limit. Restart the app after changes. Keep credentials off the client and out of Git.

**Run analysis** sends the original audio file, the questions with their answer options and any saved transcript text to Hume. This includes text saved with **I have checked the transcript** unchecked. That checkbox controls whether the app can suggest an order change. Clear any private text before saving and only use recordings you have permission to process. The request excludes reviewer labels, votes, targets and cart state.

**Replay saved API response** uses the bundled data. Changing the transcript requires new scores. Changing just the cart can reuse scores if the audio, context and ordered questions remain identical.

- **Audio** — WAV or MP3, mono or stereo, 8–192 kHz, 1–300 seconds. Audio and question JSON together must fit within 25,000,000 bytes.
- **Order context** — Check the transcript, select a cart and confirm one speaker. The parser supports one to three small or large coffees or teas. Wording outside the supported grammar remains available for audio analysis.
- **Session data** — Uploads, notes and judgments live in memory. Reloading can lose work. Save your [listening checkpoint](LISTENING.md) before leaving. Checkpoints include private notes. CSVs can contain candidate words and labels. Review exports before sharing.
- **Limits** — The default limits are 20 HTTP attempts per session and 200 per process per UTC day. Change `SESSION_LIMIT` and `DAILY_LIMIT` on the server. Retries count toward both. Multiple replicas would require a shared limiter.

For a hosted demo, point Streamlit at `app.py` and select Python 3.11. Leave the key unset for saved-only access. For live access, configure secrets on the server, restrict access and set an appropriate request budget. See [Hume's API contract](https://dev.hume.ai/audio-decisions/docs/for-coding-agents) and [Streamlit deployment settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).

## Verify the release

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
shasum -a 256 -c results/frozen.sha256
.venv/bin/ruff check .
.venv/bin/python -m pytest -q
.venv/bin/python tests/browser_smoke.py
```

The browser test uses Chrome, an empty temporary secrets file and a mock HTTP transport. It exercises the paired demo, uploads, error handling, queue, threshold changes, mobile views, all 20 review steps, checkpoint restoration and exports. The tests and both benchmark commands require no Hume key.

| Command | Output |
| --- | --- |
| `.venv/bin/python -m tools.benchmark` | Original and held-out P2 decisions, plus the held-out focus swap in [results](../results/) |
| `.venv/bin/python -m tools.benchmark_p3` | Separate P3 [development replay](DEVELOPMENT.md) and signal checks |
| `.venv/bin/python -m studio.report path/to/report.csv` | Markdown label table from one default-policy Agreement export, omitting private uploads |

To rebuild the browser component after editing JSX, run `cd web && npm ci && npm run build`. Include the updated bundle and notices. The app loads the compiled component, stylesheet and Inter font locally.

## Audio and attribution

The [manifest](../fixtures/manifest.json) contains original names, provenance, words, pair IDs, targets, published votes, durations and file digests. Keep it away from a blind reviewer until labels are locked.

* Four unmodified WAVs from Chris Cummins and Hannah Rohde, [University of Edinburgh](https://doi.org/10.7488/ds/315), from the [implicature archive](https://datashare.ed.ac.uk/bitstreams/feb39f5b-254c-4e3d-8b64-bbe398842859/download). Two neutral and focused pairs cover the hotel view and software sentences. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
* Four unmodified synthetic WAVs from [E-VOC Task 3](https://huggingface.co/datasets/wizzzzzzzzz/E-VOC), by Yi-Cheng Lin, Huang-Cheng Chou, Tzu-Chieh Wei, Kuan-Yu Chen and Hung-yi Lee. [Published annotations](https://huggingface.co/datasets/wizzzzzzzzz/E-VOC/blob/main/labels/Task3_Emphasis.csv) were grouped by audio path and counted without reviewer IDs. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
* Twelve **synthetic order demos** generated locally with [Kokoro v1.0](https://huggingface.co/hexgrad/Kokoro-82M) via [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx). Two voices, eight correction turns and four controls. Phoneme stress, vowel length and punctuation varied while the reviewed text remained fixed. Prompted stress is an intended target. The sound may differ. These clips cannot establish performance on human calls. No human role-play turns were supplied.

The [separate synthetic evaluation set](../fixtures/holdout.json) contains 20 fresh takes using three additional Kokoro voices (af_bella, am_eric and af_kore). We used the same scripts and emphasis procedure with speech rates of 0.72, 0.68 and 0.72 respectively. The [evaluation plan](../results/protocol.md) and [checksums](../results/frozen.sha256) preserve the tested rule and inputs. Run `.venv/bin/python -m tools.benchmark` to reproduce the comparison and focus-swap check offline.

For a separate test with permissioned recordings, follow the [two-speaker recording guide](RECORDING.md). Imported recordings replace the synthetic order library for that run. They never contribute to the frozen benchmark.
