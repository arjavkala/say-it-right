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

The queue puts orders where the action or edit differs from the text baseline first. Each group ranks Repeat, Clarify, Verify and Confirm in that order. Within each group, smaller gaps between the two highest word scores come first. General audio and failed requests appear separately. Each snapshot preserves the first valid result and its request history. The threshold experiment reuses scores. Restore P2 to return to the original comparison.

## Live analysis and privacy

The default checkout works with saved responses. To enable live requests, copy the settings from [secrets.example.toml](../.streamlit/secrets.example.toml) to a local `.streamlit/secrets.toml` and enter a Decisions-enabled key. You can also set `HUME_API_KEY` in the server environment. Configure each setting in one place. Streamlit can overwrite environment variables with top-level values from user or project secrets files, even a blank key or a zero request limit. Restart the app after changes. Keep credentials off the client and out of Git.

**Run analysis** sends the original audio file, the questions with their answer options and any saved transcript text to Hume. This includes text saved with **I have checked the transcript** unchecked. That checkbox controls whether the app can suggest an order change. Clear any private text before saving and only use recordings you have permission to process. The request excludes reviewer labels, votes, targets and cart state.

**Replay saved API response** uses the bundled data. Changing the transcript requires new scores. Changing just the cart can reuse scores if the audio, context and ordered questions remain identical.

- **Audio** — WAV or MP3, mono or stereo, 8–192 kHz, 1–300 seconds. Audio and question JSON together must fit within 25,000,000 bytes.
- **Transcript** — All five questions work without a transcript. The editor accepts up to 982 characters after normalizing whitespace. The server reserves 18 for the fixed prefix and checks the final [1,000-character context limit](https://dev.hume.ai/audio-decisions/docs/limits-and-errors). A checked transcript is still user-supplied. Valid probabilities cannot establish that it is accurate.
- **Order context** — Check the transcript, select a cart and confirm one speaker. The parser supports one to three small or large coffees or teas. Wording outside the supported grammar remains available for audio analysis.
- **Session data** — Uploads, notes and judgments live in memory. Reloading can lose work. Save your [listening checkpoint](LISTENING.md) before leaving. Checkpoints include private notes. CSVs can contain candidate words and labels. Review exports before sharing.
- **Limits** — Without overrides, the server allows 20 HTTP attempts per session and 200 per process per UTC day. Retries count toward both. `LIVE_CLIP_SECONDS` caps the duration sent for new inference, up to 300 seconds. It does not affect saved replay.

## Deploy on Streamlit Community Cloud

1. In [Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), select `arjavkala/say-it-right`, branch `codex/evaluate-order-followups` for this version, entry point `app.py`. Choose Python 3.11 in Advanced settings. The compiled frontend is included.
2. Leave secrets empty for a saved demo. To enable fresh recordings, put the four settings from [the example](../.streamlit/secrets.example.toml) in [the host's secrets panel](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management). Supply a Decisions-enabled key there. The example allows three attempts per session, 40 per process per UTC day, and 30 seconds per live request.
3. Anyone with app access can consume the enabled budget. Restrict access for live testing. Session limits reset in a new session and shared counters reset on process restart. Use shared enforcement across workers for a durable spending limit. Remove the key to disable live inference.
4. Verify access in a fresh browser. Play both readings, load the saved queue and inspect Agreement. If live use is authorized, upload a short permissioned clip with a blank transcript, run analysis and check all five distributions. Never include keys, real order details or private checkpoints in the URL or repository.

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
| `.venv/bin/python -m tools.diagnostics` | [Exploratory checks](../results/diagnostics.json) from the 20 archived test runs. Run as a separate offline command. Agreement checks the run IDs before showing these comparisons. |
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

## Optional local models

The web app and `tools.diagnostics` replay the committed [speech](../results/local-speech.json) and [text](../results/local-text.json) outputs without downloading models. The following separate experiment regenerates those files using local CPU inference on the bundled synthetic restaurant set. It does not read uploads or private speaker folders. Use Python 3.11 and allow about 1.2 GB for model data plus the extra packages. The model directories stay under the ignored `private/` folder.

```sh
.venv/bin/python -m pip install -r requirements-study.txt
.venv/bin/python - <<'PY'
from huggingface_hub import snapshot_download
from tools.local_models import WHISPER, QWEN

for repo, revision in (WHISPER, QWEN):
    snapshot_download(
        repo_id=repo, revision=revision,
        allow_patterns=["*.json", "*.txt", "model.safetensors"],
        local_dir="private/" + repo.split("/")[1],
    )
PY
.venv/bin/python -m tools.local_models
.venv/bin/python -m tools.diagnostics
.venv/bin/python -m pytest -q
```

Use `--only text` or `--only speech` on the inference command to refresh one archive. The [runner](../tools/local_models.py) pins the [Whisper tiny.en](https://huggingface.co/openai/whisper-tiny.en) and [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) revisions. Keep the downloaded assets local. Exact inference values can differ across hardware. Review the changed files before accepting a regenerated archive.

The independent acoustic baseline uses the English PocketSphinx model and a 16 kHz mono waveform. It aligns all reviewed words, checks the final three candidate boundaries and measures their relative durations, RMS amplitudes and median voiced fundamental frequencies. Pitch uses 40 ms autocorrelation windows at 10 ms intervals. The [comparison code](../tools/comparisons.py) uses only development recordings to form word references. The alignment and pitch estimator are approximate.

Each noisy test signal adds Gaussian white noise scaled to 10 dB signal-to-noise ratio with a seed derived from its public clip ID. The clean ASR check regenerates the question context. Lowercasing, punctuation changes or new audio can invalidate a saved request even when candidate edits remain identical. The CLI uses the text decision if a matching request is unavailable and records unsupported transcripts separately. No live scoring, ordering or customer outcomes are implied.
