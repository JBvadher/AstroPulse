import { useEffect, useRef, useState } from "react";
import {
  ApiError, AskBody, Blueprint, ChatAnswer, ChatItem, ChatJob, ChatMode, ChatReason, ChatSummary, Natal, Place, chat, searchPlaces,
} from "../lib/api";
import { PLAN_COPY, atLeast, buy, openPlans, usePlan } from "../lib/plan";
import { Collapse } from "./Collapse";

const EXAMPLES = [
  { icon: "📝", q: "I have an exam on 20 March. What does my chart say, will I pass?" },
  { icon: "🤝", q: "A businessman I know has offered me a partnership. Should I take it or leave it?" },
  { icon: "💼", q: "Will I get a better job in the next six months?" },
  { icon: "💍", q: "When is marriage likely for me?" },
  { icon: "🏠", q: "Is this a good year to buy a house?" },
  { icon: "✈️", q: "Will my plan to settle abroad work out?" },
];

/** The worker's stages, grouped into four steps the user can follow. */
const STEPS = [
  { label: "Understanding your question", match: /reading|queued/i },
  { label: "Casting your KP and Prashna charts", match: /casting/i },
  { label: "Weighing natal promise, Dasha, transits and Prashna", match: /weighing/i },
  { label: "Writing the answer and checking every reason", match: /writing|thinking|double/i },
];
const stepOf = (stage = "") => Math.max(0, STEPS.findIndex((s) => s.match.test(stage)));

const PILLAR_OF: Record<string, string> = { N: "Natal", K: "KP", D: "Dasha", T: "Transit", P: "Prashna", C: "Context", W: "Timing" };
const PILLAR_KEY: Record<string, string> = { natal: "Natal", kp: "KP", dasha: "Dasha", transit: "Transit", prashna: "Prashna" };
const leans = (label: string) => (/favourable/i.test(label) && !/unfav/i.test(label) ? "good" : /unfav/i.test(label) ? "bad" : "");
const VERDICT_CLASS: Record<string, string> = {
  "Strongly favourable": "v-sgood", Favourable: "v-good", Mixed: "v-mixed", Unfavourable: "v-bad", "Strongly unfavourable": "v-sbad",
};
const JOB_KEY = "astropulse.chatJob";
const POLL_MS = 2500;
const GIVE_UP_MS = 17 * 60 * 1000; // the worker stops at 15 minutes

/** Birth details rebuilt from the chart on screen, for charts that are not saved yet. */
function birthFrom(n: Natal) {
  return {
    name: n.name ?? undefined, date: n.birth.local_iso.slice(0, 10), time: n.birth.local_iso.slice(11, 19),
    place: n.birth.place ?? undefined, latitude: n.birth.latitude, longitude: n.birth.longitude,
    timezone: n.birth.timezone, ayanamsa: n.ayanamsa,
  };
}

const mmss = (ms: number) => { const s = Math.max(0, Math.round(ms / 1000)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };

export function AskChat({ data, chartId }: { data: Blueprint; chartId?: string }) {
  const plan = usePlan();
  const level = plan?.level ?? data.plan ?? "free";
  if (!atLeast(level, "premium")) return <AskTeaser />;
  return <AskPro data={data} chartId={chartId} admin={!!plan?.admin} startCredits={plan?.deep_credits ?? 0} />;
}

function AskPro({ data, chartId, admin, startCredits }: { data: Blueprint; chartId?: string; admin: boolean; startCredits: number }) {
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<ChatMode>("standard");
  const [number, setNumber] = useState("");
  const [placeQuery, setPlaceQuery] = useState("");
  const [place, setPlace] = useState<Place | null>(null);
  const [options, setOptions] = useState<Place[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ text: string; plans?: boolean } | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [job, setJob] = useState<ChatJob | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [startedAt, setStartedAt] = useState(0);
  const [now, setNow] = useState(Date.now());
  const [history, setHistory] = useState<ChatItem[]>([]);
  const [used, setUsed] = useState<number | null>(null);
  const [limit, setLimit] = useState<number | null>(null);
  const [credits, setCredits] = useState(startCredits);
  const answerRef = useRef<HTMLDivElement>(null);
  const boxRef = useRef<HTMLTextAreaElement>(null);
  const ctrl = useRef<AbortController | null>(null);

  const loadHistory = () => chat.history().then((h) => {
    setHistory(h.items); setUsed(h.used); setLimit(h.limit); setCredits(h.deep_credits ?? 0);
  }).catch(() => undefined);

  // history and usage, then pick up a question that was still being answered when the page was left
  useEffect(() => {
    loadHistory();
    try {
      const saved = JSON.parse(localStorage.getItem(JOB_KEY) ?? "null");
      if (saved?.id && Date.now() - saved.at < GIVE_UP_MS) { setJobId(saved.id); setStartedAt(saved.at); setMode(saved.mode ?? "standard"); }
      else localStorage.removeItem(JOB_KEY);
    } catch { /* ignore */ }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // place search for "asking from"
  useEffect(() => {
    if (!placeQuery || (place && place.label === placeQuery)) { setOptions([]); return; }
    const t = setTimeout(async () => {
      ctrl.current?.abort();
      ctrl.current = new AbortController();
      try { setOptions(await searchPlaces(placeQuery, ctrl.current.signal)); } catch { /* aborted */ }
    }, 350);
    return () => clearTimeout(t);
  }, [placeQuery, place]);

  // poll the answer
  useEffect(() => {
    if (!jobId) return;
    let stop = false;
    let timer = 0;
    const tick = async () => {
      if (stop) return;
      setNow(Date.now());
      try {
        const j = await chat.job(jobId);
        if (stop) return;
        setJob(j);
        if (j.status === "done" || j.status === "error") {
          localStorage.removeItem(JOB_KEY);
          setJobId(null);
          loadHistory();
          if (j.status === "done") setTimeout(() => answerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);
          return;
        }
      } catch (e) {
        if ((e as ApiError).status === 404) { localStorage.removeItem(JOB_KEY); setJobId(null); return; }
      }
      if (Date.now() - startedAt > GIVE_UP_MS) {
        localStorage.removeItem(JOB_KEY); setJobId(null);
        setError({ text: "This answer is taking far longer than it should. If it doesn't appear in your past questions soon, please ask again; a failed answer is never counted." });
        return;
      }
      timer = window.setTimeout(tick, POLL_MS);
    };
    tick();
    const clock = window.setInterval(() => setNow(Date.now()), 1000);
    return () => { stop = true; clearTimeout(timer); clearInterval(clock); };
  }, [jobId]); // eslint-disable-line react-hooks/exhaustive-deps

  const free = admin;
  const left = limit == null ? null : Math.max(0, limit - (used ?? 0));
  const deepReady = free || credits > 0;

  async function ask(e?: React.FormEvent) {
    e?.preventDefault();
    const q = question.trim();
    if (q.length < 8) { setError({ text: "Please write your question in a full sentence, with any date that matters." }); boxRef.current?.focus(); return; }
    const n = number ? Number(number) : undefined;
    if (n !== undefined && !(Number.isInteger(n) && n >= 1 && n <= 249)) { setError({ text: "The KP number must be a whole number from 1 to 249." }); return; }
    if (placeQuery && !place) { setError({ text: "Pick the place you're asking from in the list, or clear it." }); return; }
    setError(null); setNotice(null); setBusy(true);
    try {
      if (mode === "deep" && !deepReady) {
        const p = await buy("deep");
        if (!p) return; // payment window closed
        if (!p.deep_credits) { setNotice("Payment received. It takes a minute to arrive; then press Ask again. Nothing is charged twice."); return; }
        setCredits(p.deep_credits);
      }
      const body: AskBody = {
        question: q, mode, ...(chartId ? { chart_id: chartId } : { birth: birthFrom(data.natal) }),
        ...(n ? { horary_number: n } : {}), ...(place ? { place: { latitude: place.lat, longitude: place.lon, name: place.label } } : {}),
      };
      const r = await chat.ask(body);
      setUsed(r.used); setLimit(r.limit); setCredits(r.deep_credits ?? 0);
      const at = Date.now();
      try { localStorage.setItem(JOB_KEY, JSON.stringify({ id: r.job_id, at, mode })); } catch { /* private mode */ }
      setJob({ id: r.job_id, status: "queued", stage: "Queued", mode, question: q });
      setStartedAt(at); setJobId(r.job_id);
      setTimeout(() => answerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
    } catch (x) {
      const err = x as ApiError;
      if (err.status === 402 && err.data?.deep_required) setError({ text: "A deep answer is ₹99. Press Ask to pay and send your question." });
      else if (err.status === 402) setError({ text: err.message, plans: true });
      else if (err.status === 404) setError({ text: "Ask Astro Pulse is being switched on. Please try again a little later." });
      else setError({ text: err.message || "Couldn't send your question. Please try again." });
    } finally { setBusy(false); }
  }

  function again(prefill = "") {
    setJob(null); setQuestion(prefill); setError(null);
    setTimeout(() => { boxRef.current?.focus(); boxRef.current?.scrollIntoView({ behavior: "smooth", block: "center" }); }, 60);
  }

  const thinking = !!jobId;
  return (
    <div className="ask">
      <div className="card ask-hero">
        <div className="ask-orb" aria-hidden="true"><span>✦</span></div>
        <div>
          <span className="eyebrow">Ask Astro Pulse</span>
          <h3>Ask anything about your own chart</h3>
          <p className="muted">Exams, jobs, partnerships, marriage, property, travel. Each answer reads your birth chart, KP cusps, your running Dasha, the transits on the date you mention and a Prashna chart for the moment you ask, and shows the exact reasons behind it.</p>
        </div>
      </div>

      {!thinking && !job?.answer && (
        <form className="card ask-compose" onSubmit={ask}>
          <label className="ask-label" htmlFor="ask-q">Your question</label>
          <textarea id="ask-q" ref={boxRef} value={question} maxLength={600} rows={3}
            placeholder="For example: I have my CA final on 12 May. Will I clear it?"
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) ask(); }} />
          <div className="ask-count muted">{question.length}/600 · Add dates, the exam or role, and what you already know. Context sharpens the answer.</div>
          <div className="ask-examples">
            {EXAMPLES.map((x) => <button type="button" key={x.q} className="chip" onClick={() => setQuestion(x.q)}><span aria-hidden="true">{x.icon}</span> {x.q}</button>)}
          </div>

          <div className="ask-modes" role="radiogroup" aria-label="Answer type">
            <button type="button" role="radio" aria-checked={mode === "standard"} className={`ask-mode ${mode === "standard" ? "on" : ""}`} onClick={() => setMode("standard")}>
              <b>Standard answer</b>
              <span>Full five-pillar reading with cited reasons. About a minute.</span>
              <em>{free ? "Unlimited for you" : left == null ? "Included in Pro" : `Included in Pro · ${left} of ${limit} left this month`}</em>
            </button>
            <button type="button" role="radio" aria-checked={mode === "deep"} className={`ask-mode deep ${mode === "deep" ? "on" : ""}`} onClick={() => setMode("deep")}>
              <span className="ask-mode-badge">Best reasoning</span>
              <b>Deep answer</b>
              <span>Our most capable reasoning model weighs every factor longer and more carefully. 2 to 5 minutes.</span>
              <em>{free ? "Free for you" : credits > 0 ? `${credits} paid answer${credits > 1 ? "s" : ""} ready` : `${PLAN_COPY.deep.price} ${PLAN_COPY.deep.per}`}</em>
            </button>
          </div>

          <Collapse label="extra details (optional)" summary="KP number, where you're asking from">
            <div className="ask-extra">
              <label className="form-like">KP number (1 to 249)
                <input inputMode="numeric" value={number} placeholder="Optional"
                  onChange={(e) => setNumber(e.target.value.replace(/[^0-9]/g, "").slice(0, 3))} />
                <small className="muted">Think of your question, then pick the first number from 1 to 249 that comes to mind. KP astrologers cast a chart for the question from it. Leave empty to use the moment you ask.</small>
              </label>
              <label className="form-like place">Asking from
                <input value={placeQuery} placeholder="City (default: your birth place)"
                  onChange={(e) => { setPlaceQuery(e.target.value); setPlace(null); }} />
                {options.length > 0 && !place && (
                  <ul className="suggest">
                    {options.map((o) => <li key={`${o.label}${o.lat}`} onClick={() => { setPlace(o); setPlaceQuery(o.label); setOptions([]); }}>{o.label}</li>)}
                  </ul>
                )}
                <small className="muted">The Prashna chart is cast for where you are when you ask.</small>
              </label>
            </div>
          </Collapse>

          {error && <div className="notice warn">{error.text} {error.plans && <button type="button" className="link" onClick={openPlans}>See plans</button>}</div>}
          {notice && <div className="notice">{notice}</div>}
          <div className="ask-send">
            <button className="cta" disabled={busy || (!free && mode === "standard" && left === 0)}>
              {busy ? (mode === "deep" && !deepReady ? "Opening payment…" : "Sending…")
                : mode === "deep" && !deepReady ? `Pay ${PLAN_COPY.deep.price} and ask` : "Ask Astro Pulse"}
            </button>
            {!free && mode === "standard" && left === 0 && <span className="muted">This month's questions are used. They renew on the 1st, or ask with a Deep answer.</span>}
          </div>
          <p className="muted ask-fine">Astrology shows tendencies, not certainties. We never guess: every reason points to a factor computed from your chart.</p>
        </form>
      )}

      <div ref={answerRef} className="ask-anchor" />
      {thinking && <Thinking job={job} mode={mode} elapsed={now - startedAt} />}
      {!thinking && job?.status === "error" && (
        <div className="card"><div className="notice warn">{job.error || "Something went wrong. Your question was not counted."}</div>
          <button className="secondary" onClick={() => again(job.question ?? "")}>Try again</button></div>
      )}
      {!thinking && job?.answer && (
        <>
          <AnswerCard q={job.question ?? ""} a={job.answer} s={job.summary} mode={job.mode ?? "standard"} onClarify={() => again(job.question ?? "")} />
          <div className="ask-again"><button className="secondary" onClick={() => again()}>Ask another question</button></div>
        </>
      )}
      {!thinking && error && job?.status !== "error" && job?.answer && <div className="notice warn">{error.text}</div>}

      {history.length > 0 && <Past items={history.filter((h) => h.id !== job?.id)} />}
    </div>
  );
}

function Thinking({ job, mode, elapsed }: { job: ChatJob | null; mode: ChatMode; elapsed: number }) {
  const at = stepOf(job?.stage);
  return (
    <div className="card ask-thinking" role="status" aria-live="polite">
      <div className="ask-think-orb" aria-hidden="true"><i /><i /><i /><b /></div>
      <div className="ask-think-body">
        <span className="eyebrow">{mode === "deep" ? "Deep answer in progress" : "Reading your chart"}</span>
        {job?.question && <p className="ask-q">“{job.question}”</p>}
        <ol className="ask-steps">
          {STEPS.map((s, i) => <li key={s.label} className={i < at ? "done" : i === at ? "now" : ""}><span className="dot" aria-hidden="true" />{s.label}</li>)}
        </ol>
        <p className="muted">{mmss(elapsed)} · {mode === "deep" ? "Deep answers usually take 2 to 5 minutes." : "Usually about a minute."} You can leave this page: the answer is saved under your past questions.</p>
      </div>
    </div>
  );
}

function Chips({ ids, s, open, onOpen }: { ids: string[]; s?: ChatSummary; open: string | null; onOpen: (id: string | null) => void }) {
  return (
    <span className="ev-chips">
      {ids.map((id) => (
        <button key={id} type="button" className={`ev-chip k-${id[0]} ${open === id ? "on" : ""}`} disabled={!s?.evidence?.[id] && id[0] !== "W"}
          onClick={() => onOpen(open === id ? null : id)} title={s?.evidence?.[id] ?? PILLAR_OF[id[0]]}>
          {PILLAR_OF[id[0]] ?? id[0]} {id.slice(1)}
        </button>
      ))}
    </span>
  );
}

function evidenceText(id: string, s?: ChatSummary) {
  if (!s) return null;
  if (id[0] === "W") {
    const w = s.windows[Number(id.slice(1)) - 1];
    return w ? `${w.md}–${w.ad}–${w.pd} periods, ${w.start} to ${w.end}${w.double_transit ? ", with Jupiter and Saturn both touching the matter" : ""}.` : null;
  }
  return s.evidence[id] ?? null;
}

function Reason({ r, s }: { r: ChatReason; s?: ChatSummary }) {
  const [open, setOpen] = useState<string | null>(null);
  const text = open ? evidenceText(open, s) : null;
  return (
    <li>
      <span>{r.point}</span> <Chips ids={r.evidence} s={s} open={open} onOpen={setOpen} />
      {text && <div className="ev-text"><b>{PILLAR_OF[open![0]]} {open!.slice(1)}</b> {text}</div>}
    </li>
  );
}

function Pillars({ s }: { s: ChatSummary }) {
  return (
    <div className="pillars">
      {s.pillars.map((p) => {
        const v = Math.max(-2, Math.min(2, p.score));
        return (
          <div key={p.key} className="pillar">
            <span className="pillar-name">{p.name}<small>{Math.round(p.weight * 100)}%</small></span>
            <span className="pillar-bar" aria-label={`${p.name}: ${p.label} (${p.score.toFixed(2)})`}>
              <i className={v >= 0 ? "pos" : "neg"} style={{ width: `${(Math.abs(v) / 2) * 50}%`, [v >= 0 ? "left" : "right"]: "50%" } as React.CSSProperties} />
            </span>
            <span className={`pillar-label ${leans(p.label)}`}>{p.label}</span>
          </div>
        );
      })}
      <p className="muted pillar-note">Each pillar is computed separately from your chart; the bar shows how strongly it leans for (right) or against (left). Agreeing with the overall reading: {s.consensus.agreeing_pillars.map((k) => PILLAR_KEY[k] ?? k).join(", ") || "none"}.</p>
    </div>
  );
}

export function AnswerCard({ q, a, s, mode, onClarify }: { q: string; a: ChatAnswer; s?: ChatSummary; mode: ChatMode; onClarify?: () => void }) {
  if (a.type === "clarify") {
    return (
      <div className="card ask-answer clarify">
        <span className="eyebrow">One detail needed</span>
        <h3>{a.headline}</h3>
        <p className="muted">Add it to your question and ask again. This one was not counted.</p>
        {onClarify && <button className="secondary" onClick={onClarify}>Add the detail</button>}
      </div>
    );
  }
  if (a.type === "declined") {
    return (
      <div className="card ask-answer">
        <h3>{a.headline}</h3><p>{a.summary}</p><p className="muted">Not counted.</p>
      </div>
    );
  }
  return (
    <div className={`card ask-answer ${VERDICT_CLASS[a.verdict ?? ""] ?? ""}`}>
      <div className="ans-top">
        <span className={`verdict ${VERDICT_CLASS[a.verdict ?? ""] ?? ""}`}>{a.verdict}</span>
        {a.confidence && <span className="pill">Confidence: {a.confidence}</span>}
        {s?.topic && <span className="pill">{s.topic}</span>}
        {mode === "deep" && <span className="pill deep-pill">Deep answer</span>}
      </div>
      {q && <p className="ask-q">“{q}”</p>}
      <h3 className="ans-head">{a.headline}</h3>
      {a.summary && <p className="ans-summary">{a.summary}</p>}
      {a.engine_only && <div className="notice">Our AI writer couldn't finish this one, so this is the engine's own reading of the five pillars.{a.not_counted ? " It was not counted; you can ask again." : ""}</div>}
      {!!s?.sensitivities?.length && <div className="notice warn">⏱ {s.sensitivities.join(" ")}</div>}

      <div className="ans-cols">
        {!!a.reasons_for?.length && <div><h4 className="ok">In your favour</h4><ul className="reasons">{a.reasons_for.map((r) => <Reason key={r.point} r={r} s={s} />)}</ul></div>}
        {!!a.reasons_against?.length && <div><h4 className="bad">Against</h4><ul className="reasons">{a.reasons_against.map((r) => <Reason key={r.point} r={r} s={s} />)}</ul></div>}
      </div>

      {!!a.timing?.length && (
        <>
          <h4 className="gold">Timing</h4>
          <ul className="reasons">{a.timing.map((w) => <Reason key={w.period} r={{ point: `${w.period}: ${w.why}`, evidence: w.evidence }} s={s} />)}</ul>
        </>
      )}
      {!!a.advice?.length && <><h4>What to do</h4><ul>{a.advice.map((x) => <li key={x}>{x}</li>)}</ul></>}
      {s && <Collapse label="the five pillars" summary={`consensus: ${s.consensus.label} (${s.consensus.score >= 0 ? "+" : ""}${s.consensus.score.toFixed(2)})`}><Pillars s={s} /></Collapse>}
      {!!a.remedies?.length && <Collapse label="remedies" summary={`${a.remedies.length} suggestions`}><ul>{a.remedies.map((x) => <li key={x}>{x}</li>)}</ul></Collapse>}
      {!!a.caveats?.length && <p className="muted ans-caveats">{a.caveats.join(" ")}</p>}
    </div>
  );
}

function Past({ items }: { items: ChatItem[] }) {
  const [open, setOpen] = useState<string | null>(null);
  const [jobs, setJobs] = useState<Record<string, ChatJob | null>>({});
  if (!items.length) return null;
  const view = (id: string) => {
    setOpen(open === id ? null : id);
    if (!(id in jobs)) chat.job(id).then((j) => setJobs((m) => ({ ...m, [id]: j }))).catch(() => setJobs((m) => ({ ...m, [id]: null })));
  };
  return (
    <div className="card ask-past">
      <h4>Your past questions</h4>
      <ul>
        {items.map((h) => (
          <li key={h.id} className={open === h.id ? "open" : ""}>
            <button className="past-q" onClick={() => view(h.id)} aria-expanded={open === h.id}>
              <span className={`verdict mini ${VERDICT_CLASS[h.answer?.verdict ?? ""] ?? ""}`}>{h.answer?.verdict ?? "–"}</span>
              <span className="past-text">{h.question}</span>
              <small className="muted">{new Date(h.at).toLocaleDateString(undefined, { dateStyle: "medium" })}{h.mode === "deep" ? " · Deep" : ""}{h.chart_name ? ` · ${h.chart_name}` : ""}</small>
            </button>
            {open === h.id && h.answer && <AnswerCard q="" a={h.answer} s={jobs[h.id]?.summary} mode={h.mode ?? "standard"} />}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** What free and Plus users see: what the chat does, a sample answer, and the way to Pro. */
function AskTeaser() {
  return (
    <div className="ask">
      <div className="card ask-hero">
        <div className="ask-orb" aria-hidden="true"><span>✦</span></div>
        <div>
          <span className="eyebrow">Ask Astro Pulse · Pro</span>
          <h3>Ask the questions that keep you up at night</h3>
          <p className="muted">"I have an exam on this date, will I pass?" "Should I take this partnership offer?" Astro Pulse reads your birth chart, KP cusps, Dasha, transits on that date and a Prashna chart for the moment you ask, then answers with the exact reasons.</p>
        </div>
      </div>
      <div className="card ask-answer v-good ask-sample" aria-label="Sample answer">
        <div className="ans-top"><span className="verdict v-good">Favourable</span><span className="pill">Confidence: medium</span><span className="pill">Sample</span></div>
        <p className="ask-q">“I have my exam on 20 March. Will I pass?”</p>
        <h3 className="ans-head">Yes, the chart supports passing, with steady revision in the last two weeks.</h3>
        <div className="ans-cols">
          <div><h4 className="ok">In your favour</h4><ul className="reasons">
            <li>The 4th cusp sub lord signifies 4, 9 and 11, the classic KP promise of success in study. <span className="ev-chips"><span className="ev-chip k-K">KP 2</span></span></li>
            <li>Your running Antardasha lord rules the 9th. <span className="ev-chips"><span className="ev-chip k-D">Dasha 1</span></span></li>
          </ul></div>
          <div><h4 className="bad">Against</h4><ul className="reasons">
            <li>Saturn transits your 8th from the Moon that week, so expect pressure and delays. <span className="ev-chips"><span className="ev-chip k-T">Transit 3</span></span></li>
          </ul></div>
        </div>
      </div>
      <div className="locked">
        <span className="lock-ic" aria-hidden="true">🔒</span>
        <div>
          <b>Ask Astro Pulse is part of Pro</b>
          <p className="muted">{PLAN_COPY.premium.price} {PLAN_COPY.premium.per} includes 5 answers a month. A Deep answer from our most capable reasoning model is {PLAN_COPY.deep.price} each.</p>
        </div>
        <button className="cta small" onClick={openPlans}>See plans</button>
      </div>
    </div>
  );
}
