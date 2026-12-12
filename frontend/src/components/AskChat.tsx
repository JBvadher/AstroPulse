import { useEffect, useRef, useState } from "react";
import {
  ApiError, AskBody, Blueprint, ChatAnswer, ChatItem, ChatJob, ChatMode, ChatSummary, Natal, Place, chat, searchPlaces,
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
  { label: "Casting your birth, KP and question charts", match: /casting/i },
  { label: "Weighing every factor and writing a clear answer", match: /writing|thinking/i },
  { label: "Checking each reason against your chart", match: /double/i },
];
const stepOf = (stage = "") => Math.max(0, STEPS.findIndex((s) => s.match.test(stage)));

const VERDICT_CLASS: Record<string, string> = {
  "Strongly favourable": "v-sgood", Favourable: "v-good", Mixed: "v-mixed", Unfavourable: "v-bad", "Strongly unfavourable": "v-sbad",
};
const LEAN: Record<string, { text: string; cls: string }> = {
  yes: { text: "Yes", cls: "v-sgood" }, likely_yes: { text: "Likely yes", cls: "v-good" },
  too_close: { text: "Too close to call", cls: "v-mixed" }, likely_no: { text: "Likely no", cls: "v-bad" }, no: { text: "No", cls: "v-sbad" },
};
const VERDICT_PLAIN: Record<string, string> = {
  "Strongly favourable": "Strong support", Favourable: "Supportive", Mixed: "Balanced", Unfavourable: "Challenging", "Strongly unfavourable": "Very challenging",
};
const SURE: Record<string, string> = { high: "Clear reading", medium: "Fairly clear", low: "Tentative" };
/** The plain badge: the yes/no lean when there is one, else the overall support in plain words. */
function badge(a?: ChatAnswer | null) {
  if (!a) return { text: "–", cls: "" };
  if (a.type === "multi") return { text: `${a.parts?.length ?? 0} answers`, cls: "v-mixed" };
  if (a.type === "clarify") return { text: "Detail needed", cls: "" };
  if (a.lean && LEAN[a.lean]) return LEAN[a.lean];
  return { text: VERDICT_PLAIN[a.verdict ?? ""] ?? a.verdict ?? "–", cls: VERDICT_CLASS[a.verdict ?? ""] ?? "" };
}
const GROUPS: [string, string][] = [
  ["N", "Your birth chart"], ["K", "KP reading of your birth chart"], ["D", "Planetary periods (Vimshottari dasha)"],
  ["T", "Transits and the day's panchang"], ["P", "Chart for the moment you asked (Prashna)"], ["W", "Timing windows"],
];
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
          <p className="muted">Exams, jobs, partnerships, marriage, property, travel. Ask in your own words, even two or three questions at once. Astro Pulse reads your birth chart, the planetary period you are in, where the planets are moving and a chart for the moment you ask, then gives you a clear answer in plain language, with the reasons and the best timing.</p>
        </div>
      </div>

      {!thinking && !job?.answer && (
        <form className="card ask-compose" onSubmit={ask}>
          <label className="ask-label" htmlFor="ask-q">Your question</label>
          <textarea id="ask-q" ref={boxRef} value={question} maxLength={600} rows={3}
            placeholder="For example: I have my CA final on 12 May. Will I clear it?"
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) ask(); }} />
          <div className="ask-count muted">{question.length}/600 · Add dates, the exam or role, and what you already know. Up to 3 questions in one message count as one.</div>
          <div className="ask-examples">
            {EXAMPLES.map((x) => <button type="button" key={x.q} className="chip" onClick={() => setQuestion(x.q)}><span aria-hidden="true">{x.icon}</span> {x.q}</button>)}
          </div>

          <div className="ask-modes" role="radiogroup" aria-label="Answer type">
            <button type="button" role="radio" aria-checked={mode === "standard"} className={`ask-mode ${mode === "standard" ? "on" : ""}`} onClick={() => setMode("standard")}>
              <b>Standard answer</b>
              <span>A clear answer with the reasons and the best timing. About a minute.</span>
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
          <button type="button" className="secondary" onClick={() => again(job.question ?? "")}>Try again</button></div>
      )}
      {!thinking && job?.answer && (
        <>
          <AnswerCard q={job.question ?? ""} a={job.answer} s={job.summary} mode={job.mode ?? "standard"} onClarify={() => again(job.question ?? "")} />
          {admin && job.admin_note && <p className="muted admin-note">Admin note (only you see this): {job.admin_note}</p>}
          <div className="ask-again"><button type="button" className="secondary" onClick={() => again()}>Ask another question</button></div>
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

function windowText(id: string, s?: ChatSummary) {
  const w = s?.windows?.[Number(id.slice(1)) - 1];
  return w ? `${w.md}–${w.ad}–${w.pd} periods, ${w.start} to ${w.end}${w.double_transit ? ", with Jupiter and Saturn both touching the matter" : ""}.` : null;
}

/** The technical lines behind an answer, grouped and labelled, for readers who want to check the astrology. */
function Behind({ a, s }: { a: ChatAnswer; s?: ChatSummary }) {
  if (!s) return null;
  const cited = new Set([...(a.reasons_for ?? []), ...(a.reasons_against ?? []), ...(a.timing ?? [])].flatMap((r) => r.evidence));
  const ids = cited.size ? [...cited] : Object.keys(s.evidence);
  const winIds = (s.windows ?? []).map((_, i) => `W${i + 1}`).filter((id) => !cited.size || cited.has(id));
  return (
    <Collapse label="the astrology behind this" summary="the exact chart factors, for the curious">
      <div className="behind">
        <p className="muted">Every reason above comes from these lines, computed from your chart with Swiss Ephemeris.</p>
        {GROUPS.map(([k, label]) => {
          const lines = k === "W" ? winIds.map((id) => [id, windowText(id, s)] as const) : ids.filter((id) => id[0] === k).map((id) => [id, s.evidence[id]] as const);
          const shown = lines.filter(([, t]) => t);
          if (!shown.length) return null;
          return (
            <div key={k}><h5>{label}</h5><ul>{shown.map(([id, t]) => <li key={id}>{t}</li>)}</ul></div>
          );
        })}
        {!!s.sensitivities?.length && <div><h5>Birth-time check</h5><ul>{s.sensitivities.map((x) => <li key={x}>{x}</li>)}</ul></div>}
        <p className="muted">Overall computed lean: {s.consensus.label}.</p>
      </div>
    </Collapse>
  );
}

function OneAnswer({ q, a, s, mode, part }: { q: string; a: ChatAnswer; s?: ChatSummary; mode: ChatMode; part?: number }) {
  const b = badge(a);
  if (a.type === "declined") {
    return <div className="card ask-answer">{q && <p className="ask-q">“{q}”</p>}<h3>{a.headline}</h3><p>{a.summary}</p></div>;
  }
  return (
    <div className={`card ask-answer ${b.cls}`}>
      <div className="ans-top">
        {part != null && <span className="pill">Question {part}</span>}
        <span className={`verdict ${b.cls}`}>{b.text}</span>
        {a.confidence && <span className="pill">{SURE[a.confidence] ?? a.confidence}</span>}
        {(a.topic || s?.topic) && <span className="pill">{a.topic || s?.topic}</span>}
        {mode === "deep" && <span className="pill deep-pill">Deep answer</span>}
      </div>
      {q && <p className="ask-q">“{q}”</p>}
      <h3 className="ans-head">{a.headline}</h3>
      {a.summary && <p className="ans-summary">{a.summary}</p>}
      {a.engine_only && <div className="notice">This is a short reading from our calculations only, because the full written answer couldn't be prepared this time.{a.not_counted ? " It wasn't counted, so you can ask again." : ""}</div>}
      {!!s?.sensitivities?.length && <div className="notice warn">⏱ Your birth time sits close to a turning point in the chart. If it is off by a few minutes, parts of this reading can change.</div>}

      <div className="ans-cols">
        {!!a.reasons_for?.length && <div><h4 className="ok">What helps</h4><ul className="reasons">{a.reasons_for.map((r) => <li key={r.point}>{r.point}</li>)}</ul></div>}
        {!!a.reasons_against?.length && <div><h4 className="bad">What holds it back</h4><ul className="reasons">{a.reasons_against.map((r) => <li key={r.point}>{r.point}</li>)}</ul></div>}
      </div>

      {!!a.timing?.length && (
        <><h4 className="gold">Best timing</h4><ul className="reasons">{a.timing.map((w) => <li key={w.period}><b>{w.period}</b>: {w.why}</li>)}</ul></>
      )}
      {!!a.advice?.length && <><h4>What to do</h4><ul>{a.advice.map((x) => <li key={x}>{x}</li>)}</ul></>}
      {!!a.remedies?.length && <Collapse label="optional remedies" summary={`${a.remedies.length} traditional suggestions`}><ul>{a.remedies.map((x) => <li key={x}>{x}</li>)}</ul></Collapse>}
      <Behind a={a} s={s} />
      {!!a.caveats?.length && <p className="muted ans-caveats">{a.caveats.join(" ")}</p>}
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
        {onClarify && <button type="button" className="secondary" onClick={onClarify}>Add the detail</button>}
      </div>
    );
  }
  if (a.type === "declined") {
    return <div className="card ask-answer"><h3>{a.headline}</h3><p>{a.summary}</p><p className="muted">Not counted.</p></div>;
  }
  if (a.type === "multi") {
    const parts = a.parts ?? [];
    return (
      <div className="ask-multi">
        <div className="card ask-multi-head">
          {q && <p className="ask-q">“{q}”</p>}
          <p>You asked {parts.length} questions, so here is an answer to each. {a.not_counted ? "This message wasn't counted." : "Together they count as one question."}</p>
        </div>
        {parts.map((p, i) => <OneAnswer key={i} part={i + 1} q={p.question ?? ""} a={p} s={s?.parts?.[i]} mode={mode} />)}
      </div>
    );
  }
  return <OneAnswer q={q} a={a} s={s} mode={mode} />;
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
            <button type="button" className="past-q" onClick={() => view(h.id)} aria-expanded={open === h.id}>
              <span className={`verdict mini ${badge(h.answer).cls}`}>{badge(h.answer).text}</span>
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
          <p className="muted">"I have an exam on this date, will I pass?" "Should I take this partnership offer?" Astro Pulse reads your birth chart, your planetary period, the transits on that date and a chart for the moment you ask, then answers in plain language with the reasons and the timing.</p>
        </div>
      </div>
      <div className="card ask-answer v-good ask-sample" aria-label="Sample answer">
        <div className="ans-top"><span className="verdict v-good">Likely yes</span><span className="pill">Fairly clear</span><span className="pill">Sample</span></div>
        <p className="ask-q">“I have my exam on 20 March. Will I pass?”</p>
        <h3 className="ans-head">Likely yes, especially if you revise steadily in the last two weeks.</h3>
        <p className="ans-summary">Your birth chart gives good promise for studies: Mercury, the planet of learning, is strong. The planetary period you are in now supports results through effort. The one pressure point is Saturn, the planet of discipline and delay, which weighs on your Moon sign that week, so expect a tiring run-up rather than an easy one.</p>
        <div className="ans-cols">
          <div><h4 className="ok">What helps</h4><ul className="reasons">
            <li>In the KP method, the planet that decides exams points to success in study and gains.</li>
            <li>Your current planetary period is ruled by a planet linked to higher learning.</li>
          </ul></div>
          <div><h4 className="bad">What holds it back</h4><ul className="reasons">
            <li>Saturn passes a tense point from your Moon sign that week: more pressure, slower recall when tired.</li>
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
