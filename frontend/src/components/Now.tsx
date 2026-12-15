import { useEffect, useMemo, useRef, useState } from "react";
import { Blueprint } from "../lib/api";
import { buildNow, NowTheme } from "../lib/now";
import { ChartLesson, chartLesson, Graha, GRAHAS, speakingNow, VOICES } from "../lib/planetVoice";
import { Collapse } from "./Collapse";

/** The first tab (AP-18): outcome first, the reasons after, and the planets in charge speaking for themselves (AP-22). */
export function Now({ data }: { data: Blueprint }) {
  const view = useMemo(() => buildNow(data), [data]);
  const speaking = useMemo(() => speakingNow(data), [data]);
  const [pick, setPick] = useState<Graha | null>(null);
  const picked = useMemo(() => (pick ? chartLesson(data.natal, pick) : null), [data, pick]);
  const pickedAt = useRef<HTMLDivElement>(null);
  // bring the chosen planet's lesson into view (it opens below the buttons, often off-screen on a phone)
  useEffect(() => { if (pick) pickedAt.current?.scrollIntoView({ block: "start", behavior: "auto" }); }, [pick]);
  return (
    <div className="now">
      <div className="card now-head">
        <span className="eyebrow">Now</span>
        <h2>What matters for you now</h2>
        <p className="muted small">
          {data.natal.name ? `${data.natal.name} · ` : ""}born {data.natal.birth.local_iso.slice(0, 10)}{data.natal.birth.place ? ` in ${data.natal.birth.place}` : ""}
        </p>
        <p className="muted small">
          Updated {view.asOf} ({data.natal.birth.timezone}). Read from your birth chart, your current periods and today's
          planet positions. A planning guide, not a prediction.
        </p>
        {view.focus.length > 0 && (
          <div className="now-focus" aria-label="Life areas in focus">
            {view.focus.map((f) => <span key={f.house} className="chip">{f.label}</span>)}
          </div>
        )}
      </div>

      {view.themes.map((t) => <ThemeCard key={t.id} t={t} />)}

      {view.revisit && (
        <div className="card now-revisit">
          <span aria-hidden="true">🗓️</span>
          <p><b>Look again on {view.revisit.when}.</b> Next change: {view.revisit.what.charAt(0).toUpperCase() + view.revisit.what.slice(1)}. Until then, the themes above stay the same.</p>
        </div>
      )}

      {speaking.length > 0 && <>
        <h3 className="now-sub">The planets speaking to you now</h3>
        {speaking.map((l) => <PlanetVoice key={l.voice.planet} lesson={l} />)}
      </>}

      <div className="card planet-pick">
        <h3>Hear from every planet</h3>
        <p className="muted small">Each planet speaks in its own classical character: what it asks of you, how to carry yourself, where to grow and what it teaches.</p>
        <div className="chips" role="group" aria-label="Choose a planet">
          {GRAHAS.map((g) => (
            <button key={g} type="button" className={`chip-btn ${pick === g ? "on" : ""}`} aria-pressed={pick === g} onClick={() => setPick(pick === g ? null : g)}>
              <span aria-hidden="true">{VOICES[g].glyph}</span> {g}
            </button>
          ))}
        </div>
      </div>
      <div ref={pickedAt} className="pv-anchor" />
      {picked && <PlanetVoice key={picked.voice.planet} lesson={picked} open />}
    </div>
  );
}

function ThemeCard({ t }: { t: NowTheme }) {
  return (
    <div className="card now-theme" data-status={t.status}>
      <span className="now-badge">{t.label}</span>
      <h3>{t.title}</h3>
      <div className="now-cols">
        <div>
          <h4>What you might notice</h4>
          <ul>{t.notice.map((x) => <li key={x}>{x.charAt(0).toUpperCase() + x.slice(1)}</li>)}</ul>
        </div>
        <div>
          <h4 className="ok">What you can do</h4>
          <ol>{t.actions.map((x) => <li key={x}>{x}</li>)}</ol>
        </div>
      </div>
      <p className="now-when"><b>When:</b> {t.window}</p>
      <p className="muted small now-alt">{t.alt}</p>
      <Collapse label="why this appears in your chart">
        <ul className="small">{t.why.map((x) => <li key={x}>{x}</li>)}</ul>
      </Collapse>
    </div>
  );
}

export function PlanetVoice({ lesson, open = false }: { lesson: ChartLesson; open?: boolean }) {
  const v = lesson.voice;
  const [full, setFull] = useState(open);
  return (
    <div className="card planet-voice" data-planet={v.planet}>
      <div className="pv-head">
        <span className="pv-glyph" aria-hidden="true">{v.glyph}</span>
        <div>
          <h3>{v.planet} <small className="muted">· {v.sanskrit}</small></h3>
          {lesson.now && <p className="pv-now small">{v.planet} {lesson.now}.</p>}
        </div>
      </div>
      <blockquote className="pv-quote">
        <p>{v.intro}</p>
        {lesson.lines.map((l) => <p key={l}>{l}</p>)}
        {lesson.now && <p>{v.period}</p>}
        <p className="pv-learn">{v.learn}</p>
      </blockquote>
      {full ? (
        <div className="pv-body">
          <div className="pv-grid">
            <div><h4 className="ok">What I ask of you</h4><ul>{v.ask.map((x) => <li key={x}>{x}</li>)}</ul></div>
            <div><h4 className="gold">How to carry yourself</h4><ul>{v.conduct.map((x) => <li key={x}>{x}</li>)}</ul></div>
            <div><h4 className="bad">Where to grow</h4><ul>{v.grow.map((x) => <li key={x}>{x}</li>)}</ul></div>
          </div>
          <p className="small"><b>A small practice:</b> {v.practice}</p>
          <button type="button" className="link" onClick={() => setFull(false)}>Show less</button>
        </div>
      ) : (
        <button type="button" className="secondary pv-more" onClick={() => setFull(true)}>Hear {v.planet}'s full lesson</button>
      )}
      <Collapse label="why this voice">
        <p className="small"><b>Classical character:</b> {v.role}</p>
        <p className="small"><b>How it speaks:</b> {v.tone}</p>
        {lesson.facts.length > 0 && <p className="small"><b>In your chart:</b> {lesson.facts.join("; ")}.</p>}
        <p className="small muted">Roles from Brihat Parashara Hora Shastra ch. 3 and significations from Phaladeepika ch. 2, in our own words. Traditional symbolism for reflection, not a prediction or professional advice.</p>
      </Collapse>
    </div>
  );
}
