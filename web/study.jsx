import React, { useState, useRef } from "react";
import {
  ArrowRight,
  ArrowLeftRight,
  CheckCircle2,
  ClipboardList,
  Coffee,
  Download,
  Eye,
  Headphones,
  ShieldCheck,
  Timer,
  ChartNoAxesColumn,
  Tag,
  Upload,
  ChevronRight,
} from "lucide-react";

const percent = (n) => (100 * n).toFixed(2) + "%";

export function Basket({ basket, edit }) {
  if (!basket || !edit) return null;
  return (
    <div className="after">
      <div className="between">
        <strong>If confirmed</strong>
        <small>{basket.total} drinks total</small>
      </div>
      {basket.items.map((item, i) => (
        <div className={edit.line === "AB"[i] ? "changed" : ""} key={i}>
          <b>{"AB"[i]}</b>
          {item}
          <small>{edit.line === "AB"[i] ? "Proposed" : "Kept"}</small>
        </div>
      ))}
    </div>
  );
}

export function Restore({ send, fail }) {
  const file = useRef();
  return (
    <>
      <input
        ref={file}
        hidden
        type="file"
        accept=".json"
        aria-label="Listening checkpoint"
        onChange={async (e) => {
          const f = e.target.files[0];
          e.target.value = "";
          if (!f) return;
          try {
            if (f.size > 100000) throw Error();
            const checkpoint = JSON.parse(await f.text());
            if (!Array.isArray(checkpoint?.answers)) throw Error();
            send("review", { checkpoint });
          } catch {
            fail(
              "Choose a listening checkpoint JSON downloaded from this app.",
            );
          }
        }}
      />
      <button className="link" onClick={() => file.current.click()}>
        <Upload />
        Resume from file
      </button>
    </>
  );
}

// Ambient art derived from the two amplitude envelopes. No label or model data.
const SoundField = React.memo(function SoundField({ peaks, side }) {
  const palette = side
    ? ["#9580ba", "#aaa7e8", "#b6d9ef"]
    : ["#f5a486", "#f1afbc", "#b998d1"];
  // Group neighboring samples into a low-resolution equalizer.
  return (
    <svg
      className={"soundField field" + side}
      viewBox="0 0 400 160"
      aria-hidden="true"
    >
      {Array.from({ length: 50 }, (_, i) => {
        const height = Math.round(
          Math.max(...peaks.slice(i * 3, i * 3 + 3)) * 9,
        );
        return Array.from({ length: height * 2 + 1 }, (_, j) => {
          const y = j - height;
          return (
            <rect
              key={i + "-" + j}
              width="5.8"
              height="5.8"
              rx=".9"
              x={8 * i}
              y={77 + 8 * y}
              fill={palette[Math.floor((i * 3) / 50)]}
              opacity={
                (0.18 + 0.5 * Math.pow(Math.sin(i * 13 + y * 31), 2)) *
                (1 - Math.abs(y) / 13)
              }
            />
          );
        });
      })}
    </svg>
  );
});

export function Demo({ d, send, navigate, Player, fail }) {
  const [alternate, change] = useState(false);
  const [heard, mark] = useState([false, false]);
  const key = alternate ? "A" : "B",
    demo = d.demo,
    shown = demo.revealed;
  const previous = demo.takes[0].carts?.[key];
  const takes = demo.takes;
  const ready =
    d.reports["New voices"]?.rows.filter((r) => r.scores).length === 20;
  return (
    <div className="story">
      <div className="listenIntro">
        {takes.map((t, i) => (
          <SoundField key={t.clip} side={i} peaks={t.peaks} />
        ))}
        <div className="eyebrow">
          <span className="halo" />
          Hume Audio Decisions
        </div>
        <h1>Which detail would you check?</h1>
        <p>
          Listen to both readings. Would you ask the caller the same question
          twice?
        </p>
      </div>
      <section className="scene">
        <div className="ticket">
          <h3>
            <Coffee />
            Current order
          </h3>
          {d.carts[key].map((line, i) => (
            <div className="orderLine" key={i}>
              <b>{"AB"[i]}</b>
              <span>{line}</span>
            </div>
          ))}
          {shown ? (
            <button className="link" onClick={() => change(!alternate)}>
              <ArrowLeftRight />
              {alternate ? "Restore original cart" : "Change only the cart"}
            </button>
          ) : (
            <small>
              <ShieldCheck />
              Read-only cart
            </small>
          )}
        </div>
        <div className="quote">
          <div className="eyebrow">What the caller said</div>
          <blockquote>“{demo.text}”</blockquote>
          <small>Same transcript · One synthetic voice</small>
        </div>
      </section>
      <div className="grid twins">
        {takes.map((take, i) => {
          const res = take.carts?.[key],
            focus = take.scores?.focus,
            word =
              focus &&
              Object.keys(focus).sort((a, b) => focus[b] - focus[a])[0],
            edit = res?.decision.edit;
          return (
            <section key={take.clip} className="take">
              <div className="between">
                <h2>
                  <Headphones />
                  Reading {i + 1}
                </h2>
                <small>
                  {shown ? (
                    "Saved Hume response · " + take.clip
                  ) : heard[i] ? (
                    <span className="listened">
                      <CheckCircle2 />
                      Played
                    </span>
                  ) : (
                    take.duration.toFixed(1) + " seconds"
                  )}
                </small>
              </div>
              <Player
                d={take}
                label={"reading " + (i + 1)}
                onEnd={() => mark((prev) => prev.map((v, j) => v || i === j))}
              />
              {shown && (
                <div className="takeout">
                  <div className="signal">
                    <span>Strongest word</span>
                    <b>“{word}”</b>
                    <strong>{percent(focus[word])}</strong>
                  </div>
                  <div className="focusRail">
                    <i style={{ width: percent(focus[word]) }} />
                  </div>
                  <h2>
                    {edit
                      ? edit.field === "product"
                        ? "Check the drink"
                        : "Check the size"
                      : "Ask for clarification"}
                  </h2>
                  <p className="ask">“{res.spoken}”</p>
                  {edit ? (
                    <Basket basket={res.basket} edit={edit} />
                  ) : (
                    <div className="noEdit">
                      {res.decision.reason} The scores stay the same.
                    </div>
                  )}
                  <details>
                    <summary>Why this question?</summary>
                    <p>{res.decision.reason}</p>
                    {edit && (
                      <p>Original policy wording · “{res.decision.prompt}”</p>
                    )}
                    <p>
                      Correction {percent(take.scores.repair)} · Question{" "}
                      {percent(take.scores.query)} · Hesitation{" "}
                      {percent(take.scores.hesitate)} · Clarity{" "}
                      {percent(take.scores.clear)}
                    </p>
                    <small>
                      {res.decision.rule} · Run {take.run}
                    </small>
                  </details>
                </div>
              )}
            </section>
          );
        })}
      </div>
      {!shown ? (
        <div className="revealRow">
          <button className="primary" onClick={() => send("reveal-demo")}>
            <Eye />
            Reveal both decisions
          </button>
          <small aria-live="polite">
            {heard.every(Boolean)
              ? "Both played. Revealing marks both clips as seen."
              : "Uses saved Hume responses. Revealing marks both clips as seen."}
          </small>
        </div>
      ) : (
        <>
          <section className="contrast">
            <h3>
              <ClipboardList />
              Text alone asks the same question twice
            </h3>
            <p className="ask">
              “
              {alternate
                ? previous.text
                : "Switch the coffees to teas, make the small teas large, or something else?"}
              ”
            </p>
            {!alternate && (
              <details>
                <summary>Compare the original wording</summary>
                <p>
                  The demo uses conversational wording and lets the caller
                  reject both options. The benchmark scores the proposed action
                  and edit. Its original text prompt was “{previous.text}”
                </p>
              </details>
            )}
            <p>
              {alternate
                ? "Two fields would have to change on either line. The cart rules override the word scores."
                : "Both proposed baskets contain four drinks. If the caller meant only two drinks in total, neither edit is sufficient. Confirm the complete order before making any change."}
            </p>
            {!alternate && (
              <details className="recovery">
                <summary>Neither change fits</summary>
                <p>
                  <b>Agent</b> “What should the full order be?”
                </p>
                <p>
                  <b>Caller</b> “Just two large teas. Nothing else.”
                </p>
                <p>
                  <b>Agent</b> “Two large teas and nothing else. Is that the
                  whole order?”
                </p>
                <small>
                  Example recovery dialogue · Discard both edits and wait for
                  confirmation. This demo leaves the cart unchanged.
                </small>
              </details>
            )}
          </section>
          <section className="nextStep between">
            <div>
              <h2>How often did this work?</h2>
              <p>
                This is the only complete win in six correction pairs. See the
                misses, compare policies and test a response deadline.
              </p>
            </div>
            <button
              className="primary"
              onClick={() => {
                if (d.experiment && !ready) {
                  send("experiment", { focus: 0.6, lead: 0.3 });
                  return;
                }
                if (!ready) send("holdout");
                navigate(2);
              }}
            >
              {ready
                ? d.experiment
                  ? "View experiment"
                  : "View agreement"
                : d.experiment
                  ? "Restore P2 before revealing"
                  : "Reveal all 20 results"}
              <ArrowRight />
            </button>
          </section>
          <section className="publicCheck">
            <h2>
              <Headphones /> Can we hear the same cue in public audio?
            </h2>
            {demo.public ? (
              <PublicAudio rows={demo.public} />
            ) : (
              <>
                <p>
                  Compare two pairs of human recordings and four synthetic clips
                  with published listener votes. Revealing marks these eight
                  clips as seen and leaves the order benchmark separate.
                </p>
                <button
                  className="outline"
                  onClick={() => send("public-examples")}
                >
                  Compare public recordings <ArrowRight />
                </button>
              </>
            )}
          </section>
        </>
      )}
      <div className="reviewInvitation between">
        <div>
          <h3>
            <Tag />
            Want to judge the clips yourself?
          </h3>
          <p>
            Review 20 short clips in about 10–15 minutes. Scores stay hidden
            until you finish.
          </p>
        </div>
        <div className="studyActions">
          <button className="outline" onClick={() => send("review")}>
            Start listening review <ChevronRight />
          </button>
          <Restore send={send} fail={fail} />
        </div>
      </div>
    </div>
  );
}

function PublicAudio({ rows }) {
  const human = rows.filter((r) => r.source === "Edinburgh");
  const votes = rows.filter((r) => r.source === "E-VOC");
  return (
    <>
      <p>
        Edinburgh · The same sentence, recorded twice. The highlighted word led
        even in the normal readings. Its score rose with accent, so a leading
        word alone is weak evidence for a correction.
      </p>
      <div className="grid twins">
        {[...new Set(human.map((r) => r.text))].map((text) => (
          <article key={text}>
            <h3>“{text}”</h3>
            {human
              .filter((r) => r.text === text)
              .map((r) => (
                <div key={r.clip}>
                  <div className="between">
                    <span>
                      {r.condition === "normal" ? "Normal" : "Accented"} ·{" "}
                      {r.clip}
                    </span>
                    <strong>
                      {r.top} · {percent(r.probability)}
                    </strong>
                  </div>
                  <audio
                    controls
                    preload="metadata"
                    aria-label={r.condition + " " + r.top}
                    src={r.audio}
                  />
                </div>
              ))}
          </article>
        ))}
      </div>
      <details>
        <summary>
          E-VOC · {votes.filter((r) => r.match).length}/{votes.length} leading
          words matched the listener plurality
        </summary>
        <div className="grid twins">
          {votes.map((r) => (
            <article key={r.clip}>
              <h3>“{r.text}”</h3>
              <p>
                {r.clip} · Hume <strong>{r.top}</strong> (
                {percent(r.probability)}) · Listeners{" "}
                <strong>{r.plurality}</strong>
              </p>
              <audio
                controls
                preload="metadata"
                aria-label={"E-VOC " + r.clip}
                src={r.audio}
              />
            </article>
          ))}
        </div>
      </details>
      <p>
        These selected examples test word emphasis only. They have no shopping
        cart or correct order action.
      </p>
      <small>
        Unmodified audio · CC BY 4.0 ·{" "}
        <a
          href="https://doi.org/10.7488/ds/315"
          target="_blank"
          rel="noreferrer"
        >
          Cummins &amp; Rohde
        </a>{" "}
        ·{" "}
        <a
          href="https://huggingface.co/datasets/wizzzzzzzzz/E-VOC"
          target="_blank"
          rel="noreferrer"
        >
          Lin et al.
        </a>
      </small>
    </>
  );
}

export function Guided({ d, send, Player, Form, download, fail }) {
  const { count, total, checkpoint } = d.guided,
    complete = count === total;
  const [heard, mark] = useState("");
  const backup = () =>
    download(
      "listening-progress-" + count + ".json",
      JSON.stringify(checkpoint, null, 2),
      "application/json",
    );
  return (
    <div className="story guided">
      <div className="introRow between">
        <div>
          <div className="eyebrow">
            <span className="halo" />
            Independent listening review
          </div>
          <h1>
            {complete ? "Your judgments are locked" : "What do you hear?"}
          </h1>
          <p>
            {count} of {total} saved in this session · Scores hidden · No API
            calls
          </p>
        </div>
        <div className="studyActions">
          <button className="outline" disabled={!count} onClick={backup}>
            <Download />
            Save progress
          </button>
          {!count && <Restore send={send} fail={fail} />}
        </div>
      </div>
      <progress max={total} value={count} aria-label="Review progress" />
      {complete ? (
        <section className="finished">
          <CheckCircle2 size={36} />
          <h2>All {total} recordings reviewed</h2>
          <p>
            Save a checkpoint first. Compare your original answers with the
            archived results, then download the table from Agreement. Familiar
            examples are counted separately.
          </p>
          <button className="primary" onClick={() => send("review-finish")}>
            Compare with Hume <ArrowRight />
          </button>
        </section>
      ) : (
        <div className="grid work">
          <div className="stack">
            <section>
              <div className="between">
                <h2>
                  <Headphones />
                  Recording {count + 1}
                </h2>
                <small>Clip {d.clip}</small>
              </div>
              <Player key={d.snapshot} d={d} onEnd={() => mark(d.snapshot)} />
              <p className="transcript">“{d.inputs.text}”</p>
              <h3>What the agent just asked</h3>
              <p>“{d.prior}”</p>
              <div className="cart">
                {d.carts[d.inputs.cart].map((v, i) => (
                  <div key={i}>
                    <div>
                      <small>Line {"AB"[i]}</small>
                      <strong>{v}</strong>
                    </div>
                  </div>
                ))}
              </div>
            </section>
            <section className="glossary">
              <details>
                <summary>What each option means</summary>
                <p>
                  <strong>Repeat</strong> · Ask the caller to say it again if it
                  was hard to hear.
                </p>
                <p>
                  <strong>Clarify</strong> · Ask which change they mean.
                </p>
                <p>
                  <strong>Verify</strong> · Read back the existing order.
                </p>
                <p>
                  <strong>Confirm</strong> · Propose a change to one line and
                  ask permission.
                </p>
              </details>
            </section>
          </div>
          <Form
            key={d.snapshot}
            d={d}
            send={send}
            heard={heard === d.snapshot}
          />
        </div>
      )}
      <p className="reviewNote">
        Save progress before leaving or reloading. Checkpoints include your
        answers and notes, never audio or scores. Treat recordings you remember
        from earlier sessions as previously seen.
      </p>
    </div>
  );
}

function ThresholdCheck({ diagnostic }) {
  const [mode, setMode] = useState("correction");
  const repair = mode === "correction";
  const frozen = repair ? "30" : "60";
  return (
    <details className="probe">
      <summary>What if the threshold changed?</summary>
      <p>
        Each replay changes one cutoff across the same 20 turns. The highlighted
        row is the original P2 rule. Exploring these results leaves all
        decisions and labels unchanged.
      </p>
      <div className="choices">
        <button aria-pressed={repair} onClick={() => setMode("correction")}>
          Correction floor
        </button>
        <button aria-pressed={!repair} onClick={() => setMode("question")}>
          Question threshold
        </button>
      </div>
      <div className="scroll">
        <table
          aria-label={
            repair ? "Correction sensitivity" : "Question sensitivity"
          }
        >
          <thead>
            <tr>
              <th>Cutoff</th>
              <th>Exact targets</th>
              <th>{repair ? "Correct proposals" : "Correct readbacks"}</th>
              <th>{repair ? "Wrong proposals" : "False readbacks"}</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(diagnostic[mode]).map(([level, r]) => (
              <tr key={level} className={level === frozen ? "original" : ""}>
                <th scope="row">
                  {level}% {level === frozen && "· P2"}
                </th>
                <td>{r.exact}/20</td>
                <td>
                  {repair ? r.correct_proposals + "/12" : r.readbacks + "/4"}
                </td>
                <td>
                  {repair ? r.wrong_proposals : r.false_readbacks + "/16"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        {repair
          ? `At 29%, two more proposals pass. Word focus and margin alone also match ${diagnostic.focus_only.exact}/20 targets. We kept 30% because these comparisons came after the test. New cases must establish whether the gate prevents mistakes.`
          : "At 15%, the agent reads back three of four scripted questions but also eight other turns. To test a different prompt, open Replay P3 on the separate development set."}
      </p>
    </details>
  );
}

function PairCheck({ diagnostic }) {
  const { pairs, word_hits } = diagnostic;
  return (
    <details className="probe">
      <summary>From emphasis to a proposal · six matched pairs</summary>
      <p>
        Each pair holds the voice, words and cart fixed. Both readings must pass
        each check.
      </p>
      {[
        ["Each word scores higher in its intended reading", pairs.shifted],
        ["The intended word leads in both recordings", pairs.both_top],
        ["Both proposals match the script", pairs.both_confirmed],
      ].map(([label, count]) => (
        <div className="pairCheck" key={label}>
          <span>{label}</span>
          <div aria-hidden="true">
            {Array.from({ length: pairs.total }, (_, i) => (
              <i key={i} className={i < count ? "hit" : ""} />
            ))}
          </div>
          <strong>
            {count}/{pairs.total}
          </strong>
        </div>
      ))}
      <p>
        The first check needs both recordings. On individual corrections the
        intended word led {word_hits}/12 times. All three quantity readings
        favored the product word. Swapping only the two readings’ word scores
        left six proposals, all wrong.
      </p>
    </details>
  );
}

const signals = {
  focus: "Word emphasis",
  repair: "Correction",
  query: "Question",
  hesitate: "Hesitation",
  clear: "Clarity",
};

function Breakdown({ study }) {
  const [group, setGroup] = useState("field");
  const cases = Object.values(study.predictions).filter((r) =>
    r.target.includes("."),
  );
  const label = (r) =>
    group === "field"
      ? r.target.split(".")[1]
      : group === "speaker"
        ? r.speaker.split(" • ").at(-1)
        : "Script " + r.script;
  const names = [...new Set(cases.map(label))].sort();
  return (
    <details className="probe">
      <summary>Which corrections did each strategy catch?</summary>
      <p>
        Each cell counts correct single proposals out of all corrections in that
        group. Check the strategy table for wrong edits and proposals on
        controls.
      </p>
      <div className="choices">
        {["field", "speaker", "script"].map((k) => (
          <button
            key={k}
            aria-pressed={k === group}
            onClick={() => setGroup(k)}
          >
            {{ field: "By field", speaker: "By voice", script: "By script" }[k]}
          </button>
        ))}
      </div>
      <div className="scroll">
        <table aria-label="Correct proposals by group">
          <thead>
            <tr>
              <th>Method</th>
              {names.map((name) => (
                <th key={name}>{name}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.keys(study.methods).map((method) => (
              <tr
                key={method}
                className={method === "Hume · P2" ? "reference" : ""}
              >
                <th scope="row">{method}</th>
                {names.map((name) => {
                  const matching = cases.filter((r) => label(r) === name);
                  return (
                    <td key={name}>
                      {
                        matching.filter((r) => r.methods[method] === r.target)
                          .length
                      }
                      /{matching.length}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}

function Study({ study, rows, go }) {
  const [ablate, setAblate] = useState(false);
  const table = ablate ? study.ablations : study.methods;
  return (
    <>
      <details className="probe">
        <summary>Compare strategies and remove one signal at a time</summary>
        <p>
          Exploratory replay of 12 corrections and 8 controls. A wrong edit can
          steer the caller toward a different basket. A control should never
          receive an edit. Readbacks and other actions are separate from the
          first three columns.
        </p>
        <div className="choices">
          <button aria-pressed={!ablate} onClick={() => setAblate(false)}>
            Strategies
          </button>
          <button aria-pressed={ablate} onClick={() => setAblate(true)}>
            Remove a signal
          </button>
        </div>
        <div className="scroll">
          <table
            aria-label={ablate ? "Signal ablations" : "Follow-up strategies"}
          >
            <thead>
              <tr>
                <th>{ablate ? "Without" : "Method"}</th>
                <th>Right edit</th>
                <th>Wrong edit</th>
                <th>Asked both</th>
                <th>Control edits</th>
                <th>{ablate ? "Changed vs P2" : "Readbacks on questions"}</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(table).map(([key, r]) => (
                <tr
                  key={key}
                  className={key === "Hume · P2" ? "reference" : ""}
                >
                  <th scope="row">{signals[key] || key}</th>
                  <td>{r.right}/12</td>
                  <td>{r.wrong}/12</td>
                  <td>{r.both}/12</td>
                  <td>{r.controls}/8</td>
                  <td>{ablate ? r.changed + "/20" : r.readbacks + "/4"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {ablate ? (
          <p>
            Each replay disables one check on the saved scores. Changed counts
            include a different edit or action. A zero here says little about
            noisier calls.
          </p>
        ) : (
          <>
            <p>
              Qwen2.5 0.5B answered once per unique text and cart. Invalid
              answers fell back to clarification ({study.invalid_llm_answers}
              /2). The acoustic rule uses aligned duration, loudness and pitch.
              Failed alignments also clarify ({study.alignment_failures}/20).
              The margin variant requires a larger lead than any incorrect
              acoustic proposal on the development set.
            </p>
            <p>
              The focus-only rule made{" "}
              {study.methods["Hume · focus only"].right} correct proposals. The
              refit used two development voices to select a{" "}
              {study.calibration.refit}% correction floor. The demo keeps the
              original 30% floor.
            </p>
          </>
        )}
      </details>
      <Breakdown study={study} />
      <details className="probe">
        <summary>Why did all three quantity corrections fail?</summary>
        <p>
          “Coffees” led each time. Both lines already contained coffee, so that
          word identified neither edit. Lowering the correction floor alone
          cannot make “two” lead. Duration, loudness and pitch together picked
          the right line on all three, but that rule also proposed edits on{" "}
          {study.methods["Acoustic features"].controls} of eight controls.
        </p>
        <div className="scroll">
          <table aria-label="Quantity corrections">
            <thead>
              <tr>
                <th>Recording</th>
                <th>Two</th>
                <th>Large</th>
                <th>Coffees</th>
              </tr>
            </thead>
            <tbody>
              {rows
                .filter((r) => r.target.includes(".quantity."))
                .map((r) => (
                  <tr key={r.clip}>
                    <th scope="row">
                      <button className="link" onClick={() => go(r.snapshot)}>
                        Hear {r.clip}
                      </button>
                    </th>
                    {["two", "large", "coffees"].map((w) => (
                      <td key={w}>{percent(r.scores.focus[w])}</td>
                    ))}
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </details>
      <details className="probe">
        <summary>What survived automatic transcription?</summary>
        <p>
          Whisper tiny.en transcribed each recording locally, first as recorded
          and then with synthetic white noise. The demo itself still uses
          reviewed text.
        </p>
        <div className="scroll">
          <table aria-label="Speech recognition">
            <thead>
              <tr>
                <th>Audio</th>
                <th>Same words</th>
                <th>Parser accepted</th>
                <th>Same edits</th>
                <th>Reusable Hume scores</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(study.asr).map(([mode, r]) => (
                <tr key={mode}>
                  <th scope="row">
                    {mode === "clean" ? "Original" : "10 dB SNR"}
                  </th>
                  <td>{r.same_words}/20</td>
                  <td>{r.supported}/20</td>
                  <td>{r.same_edits}/20</td>
                  <td>{r.replayable}/20</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Clean transcription retained {study.asr.clean.fallback_replay.right}{" "}
          correct proposals. With noise, “teas” became “teams” twice. Word
          matching ignores case and punctuation. Reusing scores requires
          identical audio and question context. Changed requests need fresh
          scoring to measure full system performance.
        </p>
      </details>
    </>
  );
}

export function Evidence({ part, go }) {
  const [limit, setLimit] = useState(750);
  const [overlap, setOverlap] = useState(0);
  const { rows, timing, diagnostics } = part;
  const coverage = diagnostics?.coverage;
  const costPerTurn = ((timing.tokens / rows.length) * 0.47) / 1_000_000;
  const proposals = rows.filter((r) => r.audio_edit),
    corrections = rows.filter((r) => r.target.includes("."));
  const onTime = rows.filter((r) => timing.ms[r.clip] <= limit + overlap);
  const hits = rows.filter((r) =>
    timing.ms[r.clip] <= limit + overlap ? r.audio_hit : r.b1_hit,
  );
  const miss = rows.find((r) => r.clip === "74652");
  const wait = Object.values(timing.ms).reduce((a, b) => a + b, 0);
  const pairCount =
    part.metrics.comparison.p2["Both corrections / correction pairs"].split(
      " · ",
    )[0];
  return (
    <section className="evidence">
      <div className="between">
        <h2>
          <ChartNoAxesColumn />
          What changed with audio?
        </h2>
        <small>Frozen P2 · 20 synthetic turns · 3 new voices</small>
      </div>
      <div className="scoreComparison">
        <div>
          <h3>Which question did we ask?</h3>
          <p className="questionKey">
            <span>One correct edit</span>
            <span>Both options</span>
          </p>
        </div>
        {["Text only", "With Hume audio"].map((name, i) => {
          const count = corrections.filter((r) =>
            i ? r.audio_hit : r.b1_hit,
          ).length;
          return (
            <div key={name} className="scoreRow">
              <span>{name}</span>
              <div aria-hidden="true">
                {corrections.map((r, j) => (
                  <i key={r.clip} className={j < count ? "hit" : ""} />
                ))}
              </div>
              <b
                aria-label={
                  count +
                  " correct proposals and " +
                  (corrections.length - count) +
                  " two-option questions"
                }
              >
                {count} + {corrections.length - count}
              </b>
            </div>
          );
        })}
      </div>
      <div className="stats">
        {[
          [
            corrections.filter((r) => r.action === "Clarify").length +
              "/" +
              corrections.length,
            "Asked both options",
          ],
          [
            proposals.filter((r) => !r.audio_hit).length +
              "/" +
              proposals.length,
            "Wrong proposals",
          ],
          [pairCount, "Both readings correct"],
          [
            rows.filter((r) => r.target === "Verify" && r.audio_hit).length +
              "/4",
            "Questions read back",
          ],
        ].map(([n, k]) => (
          <article key={k}>
            <b>{n}</b>
            <small>{k}</small>
          </article>
        ))}
      </div>
      <p>
        {coverage && (
          <strong>
            Intended edit included · Text {coverage.text}/{coverage.total} ·
            Audio {coverage.audio}/{coverage.total}.{" "}
          </strong>
        )}
        Text offered both options. Audio narrowed six corrections to one correct
        proposal. Either question could work in one reply. We did not measure
        checkout accuracy or time saved. The targets reflect intended synthetic
        readings on two familiar scripts. No independent listener judged these
        outcomes.
      </p>
      <div className="grid findings">
        <div>
          <h3>Where the rule held back</h3>
          <p>
            “{miss.top}” led at {percent(miss.scores.focus[miss.top])}, but
            correction scored {percent(miss.scores.repair)} against a 30% floor.
            The agent clarified instead of checking the size.
          </p>
          <button className="link" onClick={() => go(miss.snapshot)}>
            Listen to the miss <ChevronRight />
          </button>
          <p>
            None of the three quantity corrections or four question controls met
            their targets. The six correct suggestions are too few to establish
            safety.
          </p>
        </div>
        <div>
          <h3>
            <Timer />
            Would the result arrive in time?
          </h3>
          <label className="between">
            Response deadline <strong>{limit} ms</strong>
            <input
              aria-label="Response deadline"
              type="range"
              min="500"
              max="1150"
              step="50"
              value={limit}
              onChange={(e) => setLimit(+e.target.value)}
            />
          </label>
          <label className="between">
            Assumed overlap <strong>{overlap} ms</strong>
            <input
              aria-label="Assumed overlap"
              type="range"
              min="0"
              max="700"
              step="50"
              value={overlap}
              onChange={(e) => setOverlap(+e.target.value)}
            />
          </label>
          <p aria-live="polite">
            <strong>{onTime.length}/20</strong> in time ·{" "}
            <strong>{onTime.filter((r) => r.audio_edit).length}/6</strong>{" "}
            proposals kept · <strong>{hits.length}/20</strong> exact targets
          </p>
          <small>
            Late answers use text. Overlap simulates work in parallel after the
            words are available. All 20 turns are ambiguous, so filtering by
            ambiguity skips none. Median {timing.median} ms · p95 {timing.p95}{" "}
            ms · {timing.tokens.toLocaleString("en-US")} input tokens.
          </small>
        </div>
      </div>
      {diagnostics && (
        <>
          {diagnostics.study && (
            <Study study={diagnostics.study} rows={rows} go={go} />
          )}
          <PairCheck diagnostic={diagnostics} />
          <ThresholdCheck diagnostic={diagnostics} />
        </>
      )}
      <details className="probe">
        <summary>What would it cost to break even?</summary>
        <p>
          {timing.tokens / rows.length} input tokens per scored turn at{" "}
          <a
            href="https://dev.hume.ai/audio-decisions/docs/billing"
            target="_blank"
            rel="noopener noreferrer"
          >
            {" "}
            $0.47 per million
          </a>{" "}
          comes to <strong>${costPerTurn.toFixed(6)} per turn</strong>, or $
          {(costPerTurn * 1000).toFixed(3)} for 1,000 similar requests. This
          estimate excludes speech recognition, infrastructure and integration.
        </p>
        <p>
          With no overlap or deadline, requests added together take{" "}
          {(wait / 1000).toFixed(3)} seconds. Each changed question would have
          to save {(wait / 1000 / proposals.length).toFixed(3)} seconds on
          average to offset that wait. Actual call latency depends on the
          integration.
        </p>
        <h3>What to measure in a pilot</h3>
        <p>
          First measure how often a real order fits two plausible edits. In a
          controlled trial, compare a concise two-option question with
          audio-assisted confirmation. Measure correct resolution in one
          follow-up without further correction through checkout, wrong
          suggestions, elapsed time and transfers. Keep timeouts and failures in
          the denominator.
        </p>
      </details>
    </section>
  );
}
