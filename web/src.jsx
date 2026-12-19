import { Demo, Basket, Guided, Evidence } from "./study";
import React, {
  useState as stateHook,
  useEffect as effectHook,
  useRef as refHook,
} from "react";
import { createRoot } from "react-dom/client";
import {
  AudioLines,
  CloudUpload,
  ListOrdered,
  ChartNoAxesColumn,
  RotateCcw,
  CircleHelp,
  Compass,
  Tag,
  Headphones,
  FileAudio,
  ChevronDown,
  Play,
  Pause,
  Pencil,
  ShoppingBag,
  Coffee,
  MessagesSquare,
  Info,
  ArrowRight,
  LockKeyhole,
  ChevronRight,
  Download,
  X,
  CheckCircle2,
  SlidersHorizontal,
  Eye,
  Repeat2,
  ArrowLeft,
  LoaderCircle,
  BookOpen,
  ShieldCheck,
  FlaskConical,
} from "lucide-react";
const useState = stateHook,
  useEffect = effectHook,
  useRef = refHook;
const titles = ["Upload & ask", "Decision queue", "Agreement"],
  icons = [CloudUpload, ListOrdered, ChartNoAxesColumn];
const descriptions = [
  "Choose a clip and see how vocal emphasis changes the next question.",
  "See which cases need clarification and what drove each recommendation.",
  "Compare your original labels with the model and review each disagreement.",
];
const names = [
  "Word focus",
  "Correction",
  "Question",
  "Hesitation",
  "Clarity",
  "Number or size",
  "Number accent",
  "Final pitch",
  "Seeking confirmation",
];
const why = [
  "One choice compares candidate words. Other covers a different word and unclear avoids a forced selection.",
  "A separate yes or no judgment checks whether a stressed word is a correction or just a restatement.",
  "A yes or no judgment lets a request for a readback take priority over a suggested edit.",
  "Hesitation can coexist with emphasis. Its own yes or no judgment helps avoid leading an uncertain caller.",
  "A separate yes or no check lets the agent ask for a repeat before interpreting unclear speech.",
  "Compare the two possible edits directly. Neither can win if both sound ordinary.",
  "Diagnostic only. P3 does not use this score to choose an edit.",
  "Diagnostic only. Rising pitch alone does not trigger a readback.",
  "When correction evidence is weak, check whether a readback would help.",
];
const pct = (n) => (n == null ? "—" : Number((100 * n).toFixed(2)) + "%");
const fmt = (t) =>
  Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
const formatEdit = (e) =>
  e ? "Line " + e.line + " · " + e.field + " " + e.old + " → " + e.new : "";
const clipName = (m) =>
  (m.script
    ? m.script === "A"
      ? "Coffee order"
      : "Tea order"
    : m.source === "Upload"
      ? "Private clip"
      : m.source) +
  " · " +
  m.id;
function download(filename, text, type = "text/csv") {
  const link = document.createElement("a"),
    url = URL.createObjectURL(new Blob([text], { type }));
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}
function Modal({ title, close, children }) {
  const dialog = useRef();
  useEffect(() => {
    dialog.current.showModal();
    return () => dialog.current?.close();
  }, []);
  return (
    <dialog
      ref={dialog}
      onCancel={close}
      onClick={(e) => {
        if (e.target === dialog.current) close();
      }}
    >
      <div className="inside">
        <div className="between">
          <h2>{title}</h2>
          <button className="icon" aria-label="Close" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Player({ d, label, onEnd }) {
  const audio = useRef(),
    [t, setT] = useState(0),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState(1);
  const [error, setError] = useState(false);
  const [skipped, setSkipped] = useState(false);
  return (
    <>
      <div className="player" data-playing={playing}>
        <audio
          ref={audio}
          src={d.audio}
          onTimeUpdate={(e) => setT(e.target.currentTime)}
          onPlay={(e) => {
            e.currentTarget
              .getRootNode()
              .querySelectorAll("audio")
              .forEach((a) => {
                if (a !== e.currentTarget) a.pause();
              });
            setPlaying(true);
          }}
          onPause={() => setPlaying(false)}
          onEnded={(event) => {
            const player = event.currentTarget;
            // Seeking to the end fires "ended" even when most of the clip was skipped.
            // The browser merges overlapping play ranges across pauses and replays.
            if (onEnd) {
              const played = player.played;
              const complete =
                played.length === 1 &&
                played.start(0) <= 0.05 &&
                played.end(0) >= player.duration - 0.05;
              setSkipped(!complete);
              if (complete) onEnd();
            }
            player.currentTime = 0;
          }}
        />
        <button
          aria-label={(playing ? "Pause" : "Play") + (label ? " " + label : "")}
          className="play"
          onClick={() =>
            playing
              ? audio.current.pause()
              : audio.current.play().catch(() => setError(true))
          }
        >
          {playing ? (
            <Pause fill="currentColor" />
          ) : (
            <Play fill="currentColor" />
          )}
        </button>
        <div className="track">
          <svg
            viewBox="0 0 600 80"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            {d.peaks.map((v, i) => (
              <rect
                key={i}
                x={4 * i}
                y={40 - Math.max(2, v * 39)}
                rx="1.5"
                width="2.7"
                height={Math.max(4, v * 78)}
                className={i / d.peaks.length < t / d.duration ? "played" : ""}
              />
            ))}
          </svg>
          <input
            type="range"
            min="0"
            max={d.duration}
            value={t}
            step=".01"
            aria-label="Seek audio"
            onChange={(e) => {
              setT(+e.target.value);
              audio.current.currentTime = +e.target.value;
            }}
          />
        </div>
        <span className="time">
          {fmt(t)} <span>/ {fmt(d.duration)}</span>
        </span>
        <button
          className="speed"
          aria-label="Playback speed"
          onClick={() => {
            let n = { 1: 1.25, 1.25: 1.5, 1.5: 0.75, 0.75: 1 }[speed];
            audio.current.playbackRate = n;
            setSpeed(n);
          }}
        >
          {speed}×
        </button>
      </div>
      {skipped && (
        <p role="status">
          Part of this clip was skipped. Replay it from the start to finish
          listening.
        </p>
      )}
      {error && (
        <p role="alert">
          Playback failed. Check the audio format in your browser.
        </p>
      )}
    </>
  );
}
function Editor({ d, send }) {
  const [draft, set] = useState(d.inputs),
    [words, change] = useState(draft.words.join(", "));
  const length = Array.from(draft.text.trim().replace(/\s+/gu, " ")).length;
  const excess = length - d.transcript_limit;
  function update(value) {
    set({ ...draft, ...value });
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (excess <= 0)
          send("edit", { inputs: { ...draft, words: words.split(",") } });
      }}
    >
      <label>
        Neutral transcript
        <textarea
          aria-describedby="transcript-count"
          aria-invalid={excess > 0}
          rows="4"
          value={draft.text}
          onChange={(e) => update({ text: e.target.value, confirmed: false })}
          placeholder="Enter only the words spoken, without emphasis cues."
        />
      </label>
      <small
        id="transcript-count"
        className={excess > 0 ? "error" : ""}
        aria-live="polite"
      >
        {excess > 0
          ? `Shorten by ${excess} ${excess === 1 ? "character" : "characters"} to save.`
          : `${length} / ${d.transcript_limit} characters · Optional for audio analysis`}
      </small>
      <label>
        Cart
        <select
          value={draft.cart}
          onChange={(e) => update({ cart: e.target.value })}
        >
          <option value="">No cart · analysis only</option>
          {Object.entries(d.carts).map(([k, v]) => (
            <option key={k} value={k}>
              Script {k} · {v.join(" + ")}
            </option>
          ))}
        </select>
      </label>
      {draft.cart && (
        <>
          <label>
            <input
              type="checkbox"
              checked={draft.single}
              onChange={(e) => update({ single: e.target.checked })}
            />{" "}
            There is one speaker.
          </label>
          <label>
            <input
              type="checkbox"
              checked={draft.confirmed}
              onChange={(e) => update({ confirmed: e.target.checked })}
            />{" "}
            I have checked the transcript.
          </label>
          <p>
            Order mode supports 1–3 small or large coffees or teas. Try “I asked
            for two large coffees” or “Change line B to large”.
          </p>
        </>
      )}
      <label>
        Focus words for general audio{" "}
        <input
          value={words}
          onChange={(e) => change(e.target.value)}
          placeholder="Up to three, separated by commas"
        />
      </label>
      <p>
        Eligible orders use the words from the transcript. Without a word list,
        the model listens for a number, size or product.
      </p>
      <button className="primary full" disabled={excess > 0}>
        Save context
      </button>
    </form>
  );
}
function Source({ d, send, open, fail }) {
  const file = useRef();
  function upload(f) {
    if (d.development || !f) return;
    if (f.size > 25000000) return fail("Choose a WAV or MP3 under 25 MB.");
    const reader = new FileReader();
    reader.onload = () => send("upload", { data: reader.result.split(",")[1] });
    reader.onerror = () => fail("Unable to read this file.");
    reader.readAsDataURL(f);
  }
  const editable =
      !d.development &&
      ["Order demo", "Synthetic holdout", "Upload"].includes(d.source),
    cart = d.carts[d.inputs.cart];
  return (
    <div className="stack">
      <section
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          upload(e.dataTransfer.files[0]);
        }}
      >
        <div className="between">
          <h2>
            <Headphones /> Audio clip
          </h2>
          <button className="link muted" onClick={() => open("source")}>
            <i className="dot" />
            {d.source === "Synthetic holdout"
              ? "Synthetic test voice"
              : d.source === "Order demo"
                ? "Synthetic sample"
                : d.source === "E-VOC"
                  ? "Synthetic · E-VOC"
                  : d.source === "Upload"
                    ? "Private upload"
                    : "Public sample"}{" "}
            <Info size={14} />
          </button>
        </div>
        <div className="picker">
          <div className="select">
            <FileAudio />
            <select
              aria-label="Select clip"
              value={d.clip}
              onChange={(e) => send("select", { id: e.target.value })}
            >
              {[...new Set(d.samples.map((m) => m.source))].map((src) => (
                <optgroup key={src} label={src}>
                  {d.samples
                    .filter((m) => m.source === src)
                    .map((m) => (
                      <option key={m.id} value={m.id}>
                        {clipName(m)}
                        {m.locked ? " ✓" : ""}
                      </option>
                    ))}
                </optgroup>
              ))}
            </select>
            <ChevronDown />
          </div>
          {!d.development && (
            <>
              <input
                ref={file}
                type="file"
                accept=".mp3,.wav,audio/mpeg,audio/wav"
                hidden
                onChange={(e) => {
                  upload(e.target.files[0]);
                  e.target.value = "";
                }}
              />
              <button
                className="outline"
                onClick={() => file.current.click()}
                title="WAV or MP3 · 1–300 s · 25 MB max"
              >
                <CloudUpload /> Upload
              </button>
            </>
          )}
        </div>
        {!d.development && (
          <p className="uploadHint">
            {d.live && d.remaining > 0 && d.live_seconds > 0
              ? `Upload a WAV or MP3 (1–${d.live_seconds} s, up to 25 MB). Get five answers without a transcript. Add a checked transcript and cart for order suggestions.`
              : "Live scoring is off. Replay a saved response on a bundled clip or upload a WAV or MP3 to listen and label privately."}
          </p>
        )}
        {!d.development && (
          <details>
            <summary>Which orders can I check?</summary>
            <p>
              Use one speaker, a checked transcript and one of the two carts in
              Edit. Try “I asked for two large teas” with cart B. The menu
              covers one to three small or large coffees or teas. Each
              suggestion changes one detail on one line.
            </p>
            <p>
              Other speech can still get five probability distributions when
              live scoring is enabled. Use only audio and transcripts you have
              permission to share with Hume.
            </p>
          </details>
        )}
        <Player key={d.clip} d={d} />
        {d.duration < 5 && (
          <small>Short clip · {d.duration.toFixed(2)} seconds</small>
        )}
        <div className="between subtitle">
          <h3>Transcript</h3>
          {editable && (
            <button className="link" onClick={() => open("edit")}>
              <Pencil size={14} />
              Edit
            </button>
          )}
        </div>
        <div className="transcript">
          {d.inputs.text || "No transcript yet. Add one to provide context."}
        </div>
        {d.peer && (
          <button
            className="link partner"
            onClick={() => send("select", { id: d.peer })}
          >
            <Repeat2 /> Listen to paired clip {d.peer}
          </button>
        )}
      </section>
      <section className="context">
        <div className="between">
          <h2>
            <ShoppingBag /> Order context
          </h2>
          {editable && (
            <button className="chip" onClick={() => open("edit")}>
              {cart ? "Script " + d.inputs.cart : "Add context"}
              <ChevronDown size={15} />
            </button>
          )}
        </div>
        {cart && (
          <>
            <h3 className="subtitle">Previous prompt</h3>
            <p className="prompt">“{d.prior}”</p>
            <div className="cart">
              {cart.map((v, i) => (
                <div key={i}>
                  <span className="cup">
                    <Coffee />
                  </span>
                  <div>
                    <small>Line {"AB"[i]}</small>
                    <strong>{v}</strong>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
        {!d.eligible && (
          <p>
            {d.reason}{" "}
            {d.live || d.saved || d.row?.scores
              ? "You can still inspect five audio questions."
              : ""}
          </p>
        )}
        {d.mode === "Explore" &&
          d.eligible &&
          !d.row?.scores &&
          (d.baseline ? (
            <Decision title="Text only · B1" v={d.baseline} />
          ) : (
            <button
              className="link partner"
              onClick={() => open("preview")}
              title="Revealing the text decision makes later labels unblinded."
            >
              Preview text decision <ArrowRight size={15} />
            </button>
          ))}
        {!d.canonical && editable && (
          <button className="link partner" onClick={() => send("restore")}>
            Restore original context
          </button>
        )}
      </section>
    </div>
  );
}
function Decision({ title, v }) {
  return (
    <article>
      <div className="between">
        <h3>{title}</h3>
        <span className={"tag " + v.action}>{v.action}</span>
      </div>
      {v.prompt && <p className="ask">“{v.prompt}”</p>}
      {v.edit && <strong>{formatEdit(v.edit)}</strong>}
      <p>
        {v.rule} · {v.reason}
      </p>
    </article>
  );
}
function Compare({ row, proposed }) {
  return (
    <section>
      <h2>
        <MessagesSquare />
        Next question
      </h2>
      <div className="compare">
        {row.baseline && <Decision title="Text only · B1" v={row.baseline} />}
        <Decision title={"With audio · " + row.policy} v={row.decision} />
      </div>
      {proposed && <Basket basket={proposed} edit={row.decision.edit} />}
      {row.baseline && (
        <small>
          <ShieldCheck />
          Original P1 · {row.p1_action} · {row.p1_rule}.
          {row.p2_action &&
            " P2 · " + row.p2_action + " · " + row.p2_rule + "."}{" "}
          No cart changes.
        </small>
      )}
    </section>
  );
}
function Paired({ d }) {
  return (
    <section className="paired">
      <h2>
        <Repeat2 />
        Same words, different delivery
      </h2>
      <p>“{d.inputs.text}”</p>
      {d.row.baseline && <p>Text only · {d.row.baseline.prompt}</p>}
      <div className="grid">
        {[d, d.paired].map((clip) => (
          <article key={clip.clip}>
            <h3>
              Clip {clip.clip} · {clip.row.origin}
            </h3>
            <audio
              controls
              src={clip.audio}
              onPlay={(e) => {
                const current = e.currentTarget;
                current
                  .getRootNode()
                  .querySelectorAll("audio")
                  .forEach((a) => {
                    if (a !== current) a.pause();
                  });
              }}
            />
            {d.development && <small>Word focus</small>}
            <Bars scores={clip.row.scores.focus} />
            {d.development && (
              <>
                {d.edits.some((e) => e.field === "quantity") && (
                  <>
                    <small>Number or size</small>
                    <Bars scores={clip.row.scores.contrast} />
                  </>
                )}
                <p>
                  Seeking confirmation {pct(clip.row.scores.check)} · Correction{" "}
                  {pct(clip.row.scores.repair)}
                </p>
              </>
            )}
            {clip.row.baseline && (
              <p>
                <strong>
                  {clip.row.action}{" "}
                  {clip.row.audio_edit
                    ? "line " + clip.row.decision.edit.line
                    : ""}
                </strong>{" "}
                · {clip.row.decision.prompt}
              </p>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}
function Bars({ scores }) {
  return (
    <div className="bars">
      {Object.entries(scores).map(([word, v]) => (
        <div key={word}>
          <span>{word}</span>
          <div>
            <b style={{ width: pct(v) }} />
          </div>
          <span>{pct(v)}</span>
        </div>
      ))}
    </div>
  );
}
function Questions({ d, send, open }) {
  const row = d.row,
    scores = row?.scores;
  const tooLong = d.duration > d.live_seconds;
  return (
    <section className="questions">
      <div className="between">
        <h2>
          <MessagesSquare />
          Listener questions
        </h2>
        <span className="version">
          {scores ? row.origin : Object.keys(d.questions).length + " questions"}
        </span>
      </div>
      {Object.entries(d.questions).map(([k, q], i) => (
        <div className="question" key={k}>
          <span className="number">{i + 1}</span>
          <div>
            <h3>
              {names[i]}
              <button
                className="info"
                aria-label={"Why ask about " + names[i]}
                onClick={() => open("why" + i)}
              >
                <Info size={14} />
              </button>
            </h3>
            <p>{q.instructions}</p>
            {scores ? (
              <Bars
                scores={
                  q.type === "choice"
                    ? scores[k]
                    : { Yes: scores[k], No: 1 - scores[k] }
                }
              />
            ) : (
              <div className="options">
                {(q.criteria?.map((o) => o.name) || ["Yes", "No"]).map((o) => (
                  <span key={o}>{o}</span>
                ))}
              </div>
            )}
          </div>
        </div>
      ))}
      {scores ? (
        <>
          <p>
            {row.tokens} input tokens ·{" "}
            {row.origin === "Live API"
              ? row.latency_ms + " ms request"
              : "Saved scores"}{" "}
            · {row.rule}
          </p>
          <details>
            <summary>Run details</summary>
            <p>
              Run {row.run} · {row.snapshot} · {row.question}
            </p>
            {d.archive && (
              <button
                className="link"
                onClick={() =>
                  download(
                    d.archive.signature + ".json",
                    JSON.stringify(d.archive, null, 2),
                    "application/json",
                  )
                }
              >
                Download public response
              </button>
            )}
          </details>
        </>
      ) : (
        <>
          {row?.action === "Failed" && <p className="error">{row.reason}</p>}
          {d.saved && (
            <button className="outline full" onClick={() => send("saved")}>
              Replay saved API response
            </button>
          )}
          {d.live && d.remaining > 0 && (
            <p className="uploadHint">
              {tooLong
                ? `Live scoring accepts up to ${d.live_seconds} seconds. Choose a shorter clip.`
                : "Run analysis sends the original audio, questions and any saved transcript to Hume, even if unchecked. Use only material you have permission to share."}
            </p>
          )}
          <button
            className="primary full"
            disabled={!d.live || !d.remaining || tooLong}
            onClick={() => send("run")}
          >
            <AudioLines />
            {row?.action === "Failed" ? "Retry analysis" : "Run analysis"}{" "}
            <ArrowRight />
          </button>
          <div className="foot">
            {d.live ? (
              <span>
                {d.remaining
                  ? `${d.remaining} live attempts left`
                  : "Live request limit reached"}
              </span>
            ) : (
              <span>
                <LockKeyhole size={14} />
                Live scoring is off
              </span>
            )}
            <button className="link" onClick={() => open("example")}>
              View example <ChevronRight size={15} />
            </button>
          </div>
        </>
      )}
      {d.history.some((r) => r.error) && (
        <details>
          <summary>Request history</summary>
          {d.history.map((r, i) => (
            <p key={i}>
              {r.origin} · {r.origin === "Live API" ? r.latency + " ms · " : ""}
              {r.error || "Valid"}
            </p>
          ))}
        </details>
      )}
    </section>
  );
}
function LabelForm({ d, send, heard = true }) {
  const [focus, set] = useState(""),
    [action, choose] = useState(""),
    [line, pick] = useState(""),
    [revise, revision] = useState(false);
  const original = d.labels[0];
  function buttons(items, value, setter) {
    return (
      <div className="choices">
        {items.map((v) => (
          <button
            key={v}
            type="button"
            aria-pressed={v === value}
            onClick={() => setter(v)}
          >
            {v}
          </button>
        ))}
      </div>
    );
  }
  return (
    <section className="labels">
      <h2>
        <Tag />
        {d.guided ? "Your judgment" : "Listener label"}
      </h2>
      {original && !revise ? (
        <>
          <p>
            <CheckCircle2 /> Original locked ·{" "}
            {original.blind ? "Blind" : "Unblinded"}
          </p>
          {d.labels.map((l) => (
            <article key={l.id}>
              #{l.revision} ·{" "}
              {[l.focus, l.action, l.line].filter(Boolean).join(" · ")}
              <p>{l.notes}</p>
            </article>
          ))}
          <button className="link" onClick={() => revision(true)}>
            Add a revision
          </button>
          {d.pending.length ? (
            <button
              className="primary full"
              onClick={() => send("select", { id: d.pending[0] })}
            >
              Label paired clip {d.pending[0]} <ArrowRight />
            </button>
          ) : (
            <button className="primary full" onClick={() => send("explore")}>
              Finish & reveal <Eye />
            </button>
          )}
        </>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const fields = new FormData(e.target);
            send(d.guided ? "review-lock" : "lock", {
              focus,
              action,
              line,
              notes: fields.get("notes"),
              self: fields.has("self") || d.unblinded,
            });
            revision(false);
          }}
        >
          <p>
            {original
              ? "Revisions never replace the original label."
              : d.unblinded
                ? "Previously revealed. This label will be unblinded."
                : "Choose what you heard, even if the intended delivery seems different."}
          </p>
          {d.guided && (
            <small role="status" className={heard ? "notice heard" : "notice"}>
              {heard
                ? "Played in full. You can listen again before locking your answer."
                : "Play the recording to the end before locking your answer."}
            </small>
          )}
          <h3>Which word stands out?</h3>
          {buttons(d.options, focus, set)}
          {d.guided && (
            <p className="muted choiceHelp">
              Choose “other” for a different word or “unclear” if none stands
              out.
            </p>
          )}
          {d.eligible && (
            <>
              <h3>What should the agent do?</h3>
              {buttons(
                ["Repeat", "Clarify", "Verify", "Confirm"],
                action,
                choose,
              )}
              {action === "Confirm" && (
                <>
                  <h3>Which line?</h3>
                  {buttons(["A", "B"], line, pick)}
                </>
              )}
            </>
          )}
          <label>
            Notes (optional)
            <textarea
              name="notes"
              placeholder="What made you choose that?"
              maxLength="500"
            />
          </label>
          <label>
            <input
              name="self"
              type="checkbox"
              defaultChecked={d.unblinded}
              disabled={d.unblinded}
            />{" "}
            I recorded this, recognize the example or know its answer.
          </label>
          <button
            className="primary full"
            disabled={
              !heard ||
              !focus ||
              (d.eligible && !action) ||
              (action === "Confirm" && !line)
            }
          >
            <LockKeyhole />
            {d.guided
              ? d.guided.count === d.guided.total - 1
                ? "Lock final label"
                : "Lock & continue"
              : original
                ? "Lock revision"
                : "Lock label"}
          </button>
        </form>
      )}
    </section>
  );
}
function Queue({ d, open, go, send }) {
  const orders = d.queue.filter((r) => r.decision && r.baseline);
  const changed = (r) => r.action !== r.b1 || r.audio_edit !== r.b1_edit;
  const groups = [
    ["Changed from text", orders.filter(changed)],
    ["Same as text", orders.filter((r) => !changed(r))],
    ["Analysis only", d.queue.filter((r) => r.decision && !r.baseline)],
    ["Retry", d.queue.filter((r) => !r.decision)],
  ];
  return (
    <section>
      <div className="between">
        <h2>
          <ListOrdered />
          Ranked clips
        </h2>
        {!d.development && (
          <button className="outline" onClick={() => open("policy")}>
            <SlidersHorizontal />
            Thresholds
          </button>
        )}
      </div>
      <p>
        Review changed actions or edits first. Within each group, rank Repeat →
        Clarify → Verify → Confirm, then the smallest gap between the top two
        words. Check unchanged cases for missed opportunities.
      </p>
      {!d.queue.length &&
        (d.has_holdout ? (
          <div className="study between queuePrompt">
            <div>
              <h3>Review 20 orders with saved results</h3>
              <p>
                Revealing the queue marks the test set as seen. For personal
                labels, start the listening review first.
              </p>
            </div>
            <button className="primary" onClick={() => send("holdout")}>
              Reveal test queue <ArrowRight />
            </button>
            <button className="link" onClick={() => send("review")}>
              Label first
            </button>
          </div>
        ) : (
          <Empty go={go} />
        ))}
      {groups.map(
        ([name, rows]) =>
          !!rows.length && (
            <div className="rankGroup" key={name}>
              <h3>
                {name} · {rows.length}
              </h3>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Rank",
                        "Clip",
                        "Action",
                        "Top choices",
                        "Gap",
                        "Why it ranks here",
                        "",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={r.snapshot} onClick={() => go(r.snapshot)}>
                        <td>{name === "Retry" ? "—" : i + 1}</td>
                        <td>
                          {r.clip}
                          <small>
                            {r.source} · {r.snapshot.slice(0, 6)}
                          </small>
                        </td>
                        <td>
                          <span className={"tag " + r.action}>{r.action}</span>
                          {r.baseline && changed(r) && (
                            <small>Text · {r.b1_edit || r.b1}</small>
                          )}
                        </td>
                        <td>
                          {r.first
                            ? [r.first, r.second].map(([w, v]) => (
                                <div key={w}>
                                  {w} · {pct(v)}
                                </div>
                              ))
                            : r.reason}
                        </td>
                        <td>
                          <span className="gapValue">{pct(r.gap)}</span>
                          {r.gap != null && (
                            <div className="gapMeter" aria-hidden="true">
                              <i style={{ width: pct(r.gap) }} />
                            </div>
                          )}
                        </td>
                        <td>
                          <strong>
                            {r.decision?.edit
                              ? "Check " +
                                r.decision.edit.field +
                                " on " +
                                r.decision.edit.line
                              : r.reason}
                          </strong>
                          <small>
                            {r.rule} · {r.origin}
                          </small>
                        </td>
                        <td>
                          <button className="link">
                            {name === "Retry" ? "Retry" : "Inspect"}
                            <ChevronRight />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ),
      )}
    </section>
  );
}
function Empty({ go }) {
  return (
    <div className="empty">
      <FileAudio size={38} />
      <h3>No results yet</h3>
      <p>Choose a clip to label or analyze.</p>
      <button className="link" onClick={() => go()}>
        Upload & ask <ArrowRight />
      </button>
    </div>
  );
}
function Stats({ metrics: m, experiment = false, changes }) {
  return (
    <>
      <div className="stats">
        {Object.entries(m.outcomes).map(([k, v]) => (
          <article key={k}>
            <small>{k}</small>
            <b>{v}</b>
          </article>
        ))}
      </div>
      <div className="grid">
        <div>
          <h3>Matched order turns</h3>
          <p className="keytext">
            B1 uses text.{" "}
            {experiment
              ? "The experiment uses your thresholds. Open the frozen P2 report below for the original comparison."
              : "P1 and P2 use the same audio scores."}{" "}
            {m.comparison.p3 &&
              "P3 also considers number versus size and whether the speaker seeks confirmation."}
          </p>
          <div className="measure">
            <table>
              <thead>
                <tr>
                  <th>Measure</th>
                  <th>B1</th>
                  <th>P1</th>
                  <th>{experiment ? "Experiment" : "P2"}</th>
                  {m.comparison.p3 && <th>P3</th>}
                </tr>
              </thead>
              <tbody>
                {Object.entries(m.comparison.b1).map(([k, v]) => (
                  <tr key={k}>
                    <td>{k}</td>
                    <td>{v}</td>
                    <td>{m.comparison.p1[k]}</td>
                    <td>{m.comparison.p2[k]}</td>
                    {m.comparison.p3 && <td>{m.comparison.p3[k]}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        {changes || (
          <div>
            <h3>Reviewer agreement</h3>
            {Object.entries(m.review).map(([k, v]) => (
              <p className="between metric" key={k}>
                {k}
                <strong>{v}</strong>
              </p>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
function Agreement({ data, go, send }) {
  const [subset, filter] = useState("all");
  const [group, setGroup] = useState("");
  const selected = data.reports[group] ? group : Object.keys(data.reports)[0];
  const d = data.reports[selected] || data;
  const held = data.reports["New voices"]?.rows || [];
  const remaining = data.samples.filter(
    (m) =>
      m.source === "Synthetic holdout" &&
      !held.some((r) => r.clip === m.id && r.scores),
  ).length;
  const matches = d.rows.filter(
    (r) =>
      r.pair &&
      r.audio_hit &&
      r.audio_edit &&
      d.rows.some(
        (other) =>
          other.pair === r.pair &&
          other.clip !== r.clip &&
          other.audio_hit &&
          other.audio_edit,
      ),
  );
  const matched =
    (data.development &&
      matches.find((r) => r.decision.edit.field === "quantity")) ||
    matches[0];
  const missed = d.rows.find(
    (r) => r.audio_hit === false && r.target?.includes("."),
  );
  const all = d.rows.filter((r) => r.outcome);
  // Human judgments, scripted targets and public votes are separate references.
  const filters = [
    ["all", "All clips", d.rows],
    ...(d.rows.some((r) => r.label_id)
      ? [
          [
            "personal",
            "My disagreements only",
            d.rows.filter(
              (r) => r.focus_match === false || r.action_match === false,
            ),
          ],
        ]
      : []),
    ...(all.length
      ? [
          [
            "audio",
            "Audio missed target",
            all.filter((r) => r.audio_hit === false),
          ],
          ["text", "Text missed target", all.filter((r) => r.b1_hit === false)],
        ]
      : []),
    ...(d.rows.some((r) => r.vote_match != null)
      ? [
          [
            "votes",
            "Public vote mismatches",
            d.rows.filter((r) => r.vote_match === false),
          ],
        ]
      : []),
  ];
  const [active, , rows] = filters.find(([id]) => id === subset) || filters[0];
  return (
    <div className="stack">
      {data.has_holdout && remaining > 0 && (
        <section className="study between">
          <div>
            <h2>
              <Headphones />
              Same words, three new voices
            </h2>
            <p>
              Compare B1, P1 and P2 on 12 corrections and 8 controls. Replaying
              the 20 saved Hume results uses no API requests. Label first for
              blind review.
            </p>
          </div>
          <button
            className="primary"
            onClick={() => {
              setGroup("New voices");
              filter("all");
              send("holdout");
            }}
          >
            Reveal test set <ArrowRight />
          </button>
        </section>
      )}
      {Object.keys(data.reports).length > 1 && (
        <div className="choices">
          {Object.keys(data.reports).map((label) => (
            <button
              key={label}
              aria-pressed={selected === label}
              onClick={() => {
                setGroup(label);
                filter("all");
              }}
            >
              {label}
            </button>
          ))}
        </div>
      )}
      {data.published_review && remaining === 0 && (
        <button
          className="link"
          onClick={() =>
            download(
              "published-review.md",
              data.published_review,
              "text/markdown",
            )
          }
        >
          <Download /> Download the published listener comparison
        </button>
      )}
      {d.markdown && (
        <section className="study between">
          <div>
            <h2>Your listening results</h2>
            <p>
              {d.rows.filter((r) => r.label_id).length} of 20 labeled ·{" "}
              {d.rows.filter((r) => r.blind === true).length} blind ·{" "}
              {d.rows.filter((r) => r.blind === false).length} previously
              exposed
            </p>
            <p>
              Compare your first answers with text and audio. The table omits
              personal notes and uploads.
            </p>
          </div>

          <button
            className="outline"
            onClick={() =>
              download("listener-agreement.md", d.markdown, "text/markdown")
            }
          >
            <Download />
            Download label table
          </button>
        </section>
      )}
      {d.timing && <Evidence part={d} go={go} />}
      <section>
        <div className="between">
          <h2>
            <ChartNoAxesColumn />
            {data.development
              ? "P3 · Original orders"
              : selected === "New voices"
                ? "New voices · Synthetic test"
                : "Agreement report"}
          </h2>
          <button
            disabled={!d.rows.length}
            className="outline"
            onClick={() => download("report-" + d.report + ".csv", d.csv)}
          >
            <Download />
            Export CSV
          </button>
        </div>
        <p>
          {data.development ? (
            "These are the same synthetic clips used to tune P3. Results on other speakers are unknown."
          ) : (
            <>
              Only first judgments made before seeing an answer count toward
              blind agreement.{" "}
              {data.synthetic
                ? "Order targets come from synthetic demos."
                : "Order targets come from recorded role-plays."}{" "}
              No live order outcomes are assumed.
            </>
          )}
        </p>
        {all.length > 0 && (
          <div className="finding">
            <strong>
              Exact scripted follow-ups ·{" "}
              {data.development ? "P3" : data.experiment ? "Experiment" : "P2"}{" "}
              met {all.filter((r) => r.audio_hit).length}/{all.length} targets.
              Text alone met {all.filter((r) => r.b1_hit).length}/{all.length}.{" "}
              Offering both edits earns no correction credit.
            </strong>
            <div>
              {matched && (
                <button
                  className="link"
                  onClick={() => go(matched.snapshot, true)}
                >
                  Hear a matching pair <ChevronRight />
                </button>
              )}
              {missed && (
                <button className="link" onClick={() => go(missed.snapshot)}>
                  Inspect a miss <ChevronRight />
                </button>
              )}
            </div>
          </div>
        )}
        <Stats
          metrics={d.metrics}
          experiment={data.experiment}
          changes={
            data.development && (
              <div className="changes">
                <h3>What changed from P2</h3>
                {d.rows
                  .filter(
                    (r) =>
                      r.p2_action !== r.action || r.p2_edit !== r.audio_edit,
                  )
                  .map((r) => (
                    <article key={r.snapshot}>
                      <button
                        className="link"
                        onClick={() => go(r.snapshot, true)}
                      >
                        {r.clip} · {r.p2_action} → {r.action}{" "}
                        {r.decision.edit?.field} <ChevronRight size={15} />
                      </button>
                      <p>{r.reason}</p>
                    </article>
                  ))}
              </div>
            )
          }
        />
        {d.primary && (
          <details>
            <summary>Frozen P2 report</summary>
            <Stats metrics={d.primary} />
          </details>
        )}
      </section>
      <section>
        <h2>Labels and outcomes</h2>
        {filters.length > 1 && (
          <div
            className="resultFilters"
            role="radiogroup"
            aria-label="Filter labels and outcomes"
          >
            {filters.map(([id, label, list]) => (
              <label key={id}>
                <input
                  type="radio"
                  name="outcome-filter"
                  aria-label={label}
                  checked={id === active}
                  onChange={() => filter(id)}
                />
                {label} <span>{list.length}</span>
              </label>
            ))}
          </div>
        )}
        {d.rows.length > 0 &&
          !d.rows.some((r) => r.label_id) &&
          !data.development && (
            <p>
              No personal labels in this report. Scripted targets and public
              votes are separate from your judgments.
            </p>
          )}
        {!d.rows.length ? (
          <Empty go={go} />
        ) : !rows.length ? (
          <p>No clips match this filter.</p>
        ) : (
          <div className="scroll outcomeGrid">
            <table>
              <thead>
                <tr>
                  {[
                    "Clip",
                    "Original label",
                    "Model",
                    "Target / votes",
                    "Outcome",
                    "Exclusions",
                  ].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr
                    key={r.snapshot}
                    className={
                      r.focus_match === false || r.action_match === false
                        ? "different"
                        : ""
                    }
                    onClick={() => go(r.snapshot)}
                  >
                    <td>
                      <button className="link">{r.clip}</button>
                      <small>
                        {r.source} · {r.split}
                      </small>
                    </td>
                    <td>
                      {[r.reviewer_focus, r.reviewer_action, r.reviewer_line]
                        .filter(Boolean)
                        .join(" · ") || "—"}
                      <small>
                        {r.label_id && (r.blind ? "Blind" : "Unblinded")}
                      </small>
                    </td>
                    <td>
                      {r.top && r.top + " · "}
                      {r.action}
                      <small>
                        {r.audio_edit} {r.rule}
                      </small>
                      {r.b1 && (
                        <small>
                          B1 · {r.b1} {r.b1_edit} · P1 · {r.p1_action || "—"}
                          {r.p2_action && " · P2 · " + r.p2_action}
                        </small>
                      )}
                    </td>
                    <td>
                      {r.target ||
                        Object.entries(r.votes)
                          .map(([k, v]) => k + " " + v)
                          .join(", ") ||
                        "—"}
                    </td>
                    <td>
                      {r.outcome || "N/A"}
                      <small>
                        {r.focus_match === false && (
                          <strong>Focus differs. </strong>
                        )}
                        {r.action_match === false && (
                          <strong>Action or line differs. </strong>
                        )}
                        {r.vote_match === false && "Plurality differs. "}
                        {r.reason}
                      </small>
                    </td>
                    <td>
                      {[
                        ...new Set(
                          [
                            r.agreement_exclusion,
                            r.comparison_exclusion,
                          ].filter(Boolean),
                        ),
                      ].join(" · ") || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {!data.development && (
        <section className="study between">
          <div>
            <h2>
              <FlaskConical />
              Quantity corrections and question controls
            </h2>
            <p>
              Replay P3 on the original 12 synthetic orders. This reveals their
              results and leaves the separate test set closed. No API calls.
            </p>
          </div>
          <button className="outline" onClick={() => send("development")}>
            Replay P3 <ArrowRight />
          </button>
        </section>
      )}
    </div>
  );
}
function Thresholds({ d, send }) {
  const [focus, f] = useState(d.config.focus),
    [lead, l] = useState(d.config.lead);
  return (
    <>
      <p>
        Test a different minimum focus and lead. Saved scores are reused. The
        original policy stays fixed.
      </p>
      <label>
        Minimum focus · {pct(focus)}
        <input
          type="range"
          min="0"
          max="1"
          step=".01"
          value={focus}
          onChange={(e) => f(+e.target.value)}
        />
      </label>
      <label>
        Minimum lead · {pct(lead)}
        <input
          type="range"
          min="0"
          max="1"
          step=".01"
          value={lead}
          onChange={(e) => l(+e.target.value)}
        />
      </label>
      <button
        className="primary full"
        onClick={() => send("experiment", { focus, lead })}
      >
        Apply thresholds
      </button>
      <button
        className="link partner"
        onClick={() => send("experiment", { focus: 0.6, lead: 0.3 })}
      >
        Restore P2 defaults
      </button>
    </>
  );
}
function App({ d, trigger }) {
  const [tab, setTab] = useState(d.development ? 2 : d.demo ? 3 : 0),
    [modal, open] = useState(""),
    [busy, loading] = useState(false),
    [err, fail] = useState(""),
    [back, remember] = useState(null);
  const waiting = useRef(null);
  const lastOp = useRef("");
  const home = tab === 3 && d.demo && !d.guided;
  const openDemo = () => {
    remember(null);
    navigate(d.demo ? 3 : 0);
  };
  const blind = d.mode === "Label";
  useEffect(() => {
    if (waiting.current && d.ack === waiting.current) {
      loading(false);
      waiting.current = null;
      fail(d.error);
      if (!d.error) {
        open("");
        if (lastOp.current === "review-finish") navigate(2);
        if (lastOp.current === "review" || lastOp.current === "review-lock")
          navigate(0);
      }
    }
  }, [d.ack]);
  function send(op, args = {}) {
    if (waiting.current) return;
    if (op === "holdout" && d.experiment) {
      fail("Restore P2 before opening the saved test set.");
      return;
    }
    const nonce = crypto.randomUUID?.() || Date.now().toString();
    lastOp.current = op;
    waiting.current = nonce;
    loading(true);
    fail("");
    trigger("event", { nonce, op, snapshot: d.snapshot, ...args });
  }
  function navigate(i, pos = 0) {
    setTab(i);
    fail("");
    requestAnimationFrame(() => {
      document.querySelector("[data-testid=stMain]")?.scrollTo(0, pos);
    });
  }
  function go(id, pairFirst = false) {
    remember(
      id
        ? {
            tab,
            pairFirst: pairFirst ? id : null,
            y: document.querySelector("[data-testid=stMain]")?.scrollTop,
          }
        : null,
    );
    if (id) send("open", { id });
    navigate(0);
  }
  function mode() {
    if (!blind) navigate(0);
    send(blind ? "explore" : "label");
  }
  const close = () => {
    open("");
    fail("");
  };
  let index = +modal.slice(3);
  const pages = d.development
    ? ["Listen & compare", ...titles.slice(1)]
    : titles;
  const current = d.samples.find((m) => m.id === d.clip);
  return (
    <div className={home ? "app home" : "app"} aria-busy={busy}>
      <header>
        <div className="wrap">
          <button className="brand" onClick={openDemo}>
            <svg className="signature" viewBox="0 0 35 35" aria-hidden="true">
              {[1, 3, 5, 3, 1].map((n, i) =>
                Array.from({ length: n }, (_, j) => (
                  <rect
                    key={i + "-" + j}
                    x={1 + i * 7}
                    y={15 + (j - (n - 1) / 2) * 7}
                    width="5"
                    height="5"
                    rx="1.5"
                    fill={
                      ["#ffb898", "#ffd7c5", "#d7c2ff", "#bcd7ff", "#a9ded2"][i]
                    }
                  />
                )),
              )}
            </svg>
            Say It Right
          </button>
          {!d.guided && (
            <nav>
              {d.demo && (
                <button
                  aria-current={home ? "page" : undefined}
                  onClick={openDemo}
                >
                  <Headphones />
                  Demo
                </button>
              )}
              {pages.map((t, i) => {
                const Icon = icons[i];
                return (
                  <button
                    key={t}
                    aria-current={tab === i ? "page" : undefined}
                    onClick={() => navigate(i)}
                  >
                    <Icon />
                    {t}
                  </button>
                );
              })}
            </nav>
          )}
          <div className="tools">
            {home && (
              <button className="try" onClick={() => navigate(0)}>
                Try your own audio <ArrowRight />
              </button>
            )}
            <button
              className="icon"
              aria-label="Help"
              onClick={() => open("help")}
            >
              <CircleHelp />
            </button>
            <button
              aria-label="Reset"
              title="Reset session"
              onClick={() => open("reset")}
            >
              <RotateCcw /> <span>Reset</span>
            </button>
          </div>
        </div>
      </header>
      <main className="wrap">
        {!home && !d.guided && (
          <div className="heading between">
            <div>
              <div className="eyebrow">
                <span className="halo" />
                Hume Audio Decisions
              </div>
              <h1>{pages[tab]}</h1>
              <p>
                {d.development
                  ? "P3 development replay · Original 12 clips · Saved Hume responses"
                  : blind
                    ? "Listen and lock your labels before revealing any predictions."
                    : descriptions[tab]}
              </p>
            </div>
            {d.development ? (
              <button
                className="outline"
                onClick={() => send("close-development")}
              >
                <ArrowLeft /> Exit replay
              </button>
            ) : (
              <div className="modes">
                <button aria-pressed={!blind} onClick={() => blind && mode()}>
                  <Compass />
                  Explore
                </button>
                <button aria-pressed={blind} onClick={() => !blind && mode()}>
                  <Tag />
                  Label
                </button>
              </div>
            )}
          </div>
        )}
        {busy && (
          <div className="busy" role="status">
            <LoaderCircle />
            Working…
          </div>
        )}
        {err && !modal && (
          <p className="error" role="alert">
            {err}
          </p>
        )}
        {d.experiment && (
          <div className="banner">
            <FlaskConical />
            <span>
              {home
                ? "Demo uses frozen P2. Queue and Agreement use the experiment"
                : "Experiment"}{" "}
              · {pct(d.config.focus)} focus · {pct(d.config.lead)} lead
            </span>
            <button
              className="link"
              onClick={() => send("experiment", { focus: 0.6, lead: 0.3 })}
            >
              Restore P2
            </button>
          </div>
        )}
        {!home && !d.guided && !!tab && (
          <button className="link return" onClick={() => go()}>
            <Headphones /> {clipName(current)} · {d.source}
            <ChevronRight />
          </button>
        )}
        {!d.guided && !tab && back && (
          <button
            className="link return"
            onClick={() => {
              navigate(back.tab, back.y);
              remember(null);
            }}
          >
            <ArrowLeft />
            Back to {titles[back.tab]}
          </button>
        )}
        {d.guided ? (
          <Guided
            d={d}
            send={send}
            Player={Player}
            Form={LabelForm}
            download={download}
            fail={fail}
          />
        ) : home ? (
          <Demo
            d={d}
            send={send}
            navigate={navigate}
            Player={Player}
            fail={fail}
          />
        ) : blind && tab ? (
          <section>
            <h2>
              <LockKeyhole />
              Blind review in progress
            </h2>
            <p>
              Rankings, published votes and predictions are hidden in Label
              mode.
            </p>
            <button className="link" onClick={() => go()}>
              Continue labeling <ArrowRight />
            </button>
          </section>
        ) : tab === 1 ? (
          <Queue d={d} go={go} open={open} send={send} />
        ) : tab === 2 ? (
          <Agreement data={d} go={go} send={send} />
        ) : (
          <>
            {d.paired && back?.pairFirst === d.snapshot && <Paired d={d} />}
            {d.row?.scores && <Compare row={d.row} proposed={d.proposed} />}
            <div className="grid work">
              <div className="stack">
                <Source d={d} send={send} open={open} fail={fail} />
                {!blind && !d.development && (
                  <button className="link" onClick={() => navigate(2)}>
                    <FlaskConical /> Compare P3 on 12 original orders{" "}
                    <ArrowRight />
                  </button>
                )}
                {!blind && d.has_holdout && (
                  <button className="link" onClick={() => navigate(2)}>
                    <ChartNoAxesColumn /> Compare policies on 20 test clips{" "}
                    <ArrowRight />
                  </button>
                )}
                {d.row?.scores && d.eligible && (
                  <section>
                    <h2>Candidate edits</h2>
                    {d.edits.length ? (
                      d.edits.map((e) => <p key={e.line}>{formatEdit(e)}</p>)
                    ) : (
                      <p>No single-field changes.</p>
                    )}
                    <small>Focus gap · {pct(d.row.gap)}</small>
                  </section>
                )}
              </div>
              {blind ? (
                <LabelForm key={d.snapshot} d={d} send={send} />
              ) : (
                <Questions d={d} open={open} send={send} />
              )}
            </div>
            {d.paired && back?.pairFirst !== d.snapshot && <Paired d={d} />}
          </>
        )}
        <div className="bottom">
          <span>
            <ShieldCheck /> Read-only orders · Built with Hume Audio Decisions
          </span>
          <button className="link muted" onClick={() => open("help")}>
            <BookOpen /> How it works
          </button>
        </div>
      </main>
      {modal && (
        <Modal
          title={
            modal.startsWith("why")
              ? names[index]
              : {
                  source: "Clip details",
                  preview: "Reveal the text decision?",
                  help: "How it works",
                  edit: "Review context",
                  reset: "Reset session?",
                  example: "Worked example",
                  policy: "Threshold experiment",
                }[modal]
          }
          close={close}
        >
          {err && (
            <p className="error" role="alert">
              {err}
            </p>
          )}
          {modal === "preview" && (
            <>
              <p>
                Viewing the baseline makes future labels for this clip
                unblinded. Choose Label first if you want this clip in primary
                agreement.
              </p>
              <button className="primary full" onClick={() => send("preview")}>
                Reveal text decision
              </button>
            </>
          )}
          {modal === "edit" && <Editor d={d} send={send} />}
          {modal === "policy" && <Thresholds d={d} send={send} />}
          {modal.startsWith("why") && <p>{why[index]}</p>}
          {modal === "source" && (
            <>
              <p>
                {clipName(current)} · {d.duration.toFixed(2)} seconds
              </p>
              <p>
                {d.creator} · {d.rights}
              </p>
              {d.url && (
                <a href={d.url} target="_blank" rel="noreferrer">
                  View source
                </a>
              )}
              <p>
                Upload one WAV or MP3 between 1 and 300 seconds. The audio and
                questions together must fit within 25 MB.
              </p>
            </>
          )}
          {modal === "reset" && (
            <>
              <p>
                This clears all uploads, results and labels. Export your report
                first if you need a copy. The request limit stays in place.
              </p>
              <button
                className="primary full"
                onClick={() => {
                  send("reset");
                }}
              >
                Reset session
              </button>
            </>
          )}
          {modal === "help" && (
            <>
              <p>
                Start with Demo to compare two readings, or start the listening
                review before revealing results. The 20 new-voice turns use
                saved Hume responses. Agreement also offers a separate
                development replay.
              </p>
              <p>
                Play a sample or upload a WAV or MP3. Review the transcript and
                cart. Select Label before analysis to preserve a blind judgment
                for each paired clip.
              </p>
              <h3>How a question is chosen</h3>
              <p>
                B1 uses the reviewed order. P1 and P2 use five listener
                judgments. Clarity below 75% triggers a repeat. A question score
                of 60% or a matching order calls for verification. Hesitation at
                55% or a focus conflict calls for clarification.
              </p>
              <p>
                P1 requires a 60% correction score. P2 also accepts 30% or more
                when “I asked for” identifies a prior order, two edits fit,
                emphasis selects just one and correction outranks both question
                and hesitation.
              </p>
              <p>
                With multiple possible edits, a unique word needs at least 60%
                of the votes and a 30 point lead to identify one edit. Every
                proposal still requires confirmation.
              </p>
              <p>
                P3 revisits unresolved prior orders. With weak correction
                evidence, a confirmation score of 60% prompts a readback. With
                correction at 60% or higher, number or size needs at least 50%
                and a 20-point lead over the next choice. Strong conflicting
                emphasis still blocks a proposal.
              </p>
              <h3>Session privacy</h3>
              <p>
                Only run audio you have permission to share. Live analysis sends
                the recording and neutral context to Hume. Keep a CSV before you
                reset or leave. Server request limits apply even after a reset.
              </p>
            </>
          )}
          {modal === "example" && (
            <>
              <p className="notice">
                Illustrative only · Independent of your clip. Excluded from the
                queue and agreement.
              </p>
              <p>
                “I asked for two large coffees.” Line A has one large coffee.
                Line B has two small coffees.
              </p>
              <Decision
                title="Text only · B1"
                v={{
                  action: "Clarify",
                  rule: "B1.3",
                  reason: "Both changes fit.",
                  prompt:
                    "Should I change the number of large coffees or the size of the two small ones?",
                }}
              />
              <p>
                Suppose “large” leads “two” by 66 points (78% vs 12%). Clarity
                is 94%, correction 81%, question 8% and hesitation 10%.
              </p>
              <Decision
                title="With audio · P1"
                v={{
                  action: "Confirm",
                  rule: "P1.6",
                  reason: "Only line B needs a size change.",
                  prompt:
                    "Should I make the two small coffees large and keep the other large coffee?",
                }}
              />
            </>
          )}
        </Modal>
      )}
    </div>
  );
}
export default function ({ parentElement, data, setTriggerValue }) {
  const node = parentElement.querySelector("#studio");
  node.studioRoot ??= createRoot(node);
  node.studioRoot.render(
    <App key={data.session} d={data} trigger={setTriggerValue} />,
  );
}
