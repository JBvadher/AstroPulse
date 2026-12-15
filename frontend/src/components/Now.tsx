import { useEffect, useMemo, useRef, useState } from "react";
import { Blueprint, ChartSummary } from "../lib/api";
import { Context, FAMILIARITY, INTERESTS, Interest, RELATIONSHIP, WORK, isEmpty, label, loadContext, saveContext } from "../lib/context";
import { buildNow, NowTheme } from "../lib/now";
import { Graha, GRAHAS, VOICES } from "../lib/planetVoice";
import { buildEncounter, visitors } from "../lib/encounter";
import { EN } from "../lib/encounters/en";
import { EncounterCard } from "./Encounter";
import { Collapse } from "./Collapse";
import { Depth } from "../lib/depth";

/** The first tab (AP-18): outcome first, the reasons after, and the planets in charge speaking for themselves (AP-22). */
export function Now({ data, chartId, chart, readOnly = false, depth = "standard" }: {
  data: Blueprint; chartId?: string; chart?: ChartSummary; readOnly?: boolean; depth?: Depth;
}) {
  const [ctx, setCtx] = useState<Context | null>(() => (readOnly ? chart?.context ?? null : loadContext(chartId, chart?.context)));
  useEffect(() => { setCtx(readOnly ? chart?.context ?? null : loadContext(chartId, chart?.context)); }, [chartId, chart?.context, readOnly]);
  const [asking, setAsking] = useState(false);
  const [skipped, setSkipped] = useState(() => sessionStorage.getItem("astropulse.ctxSkip") === "1");
  const view = useMemo(() => buildNow(data, new Date(), ctx), [data, ctx]);
  const speaking = useMemo(() => visitors(data).map((x) => buildEncounter(EN, data, x.planet, x.role, ctx)).filter((x) => !!x), [data, ctx]);
  const [pick, setPick] = useState<Graha | null>(null);
  const picked = useMemo(() => (pick ? buildEncounter(EN, data, pick, "guest", ctx) : null), [data, pick, ctx]);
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
        {!isEmpty(ctx) && !asking && (
          <p className="small now-told">
            <b>Based on what you told us:</b> {[label(RELATIONSHIP, ctx?.relationship), label(WORK, ctx?.work), label(FAMILIARITY, ctx?.familiarity), ctx?.interests?.length ? `interested in ${ctx.interests.map((i) => label(INTERESTS, i)!.toLowerCase()).join(", ")}` : ""].filter(Boolean).join(" · ")}.
            {!readOnly && <> <button type="button" className="link" onClick={() => setAsking(true)}>Edit</button></>}
          </p>
        )}
        {isEmpty(ctx) && skipped && !asking && !readOnly && (
          <p className="small"><button type="button" className="link" onClick={() => setAsking(true)}>Make this more personal</button></p>
        )}
        {view.focus.length > 0 && (
          <div className="now-focus" aria-label="Life areas in focus">
            {view.focus.map((f) => <span key={f.house} className="chip">{f.label}</span>)}
          </div>
        )}
      </div>

      {!readOnly && (asking || (isEmpty(ctx) && !skipped)) && (
        <ContextCard initial={ctx} chartId={chartId}
          onDone={(c) => { setCtx(c); setAsking(false); }}
          onSkip={() => { setAsking(false); setSkipped(true); try { sessionStorage.setItem("astropulse.ctxSkip", "1"); } catch { /* private mode */ } }} />
      )}

      {view.themes.slice(0, depth === "simple" ? 3 : 4).map((t) => <ThemeCard key={t.id} t={t} openWhy={depth === "expert"} />)}

      {view.revisit && (
        <div className="card now-revisit">
          <span aria-hidden="true">🗓️</span>
          <p><b>Look again on {view.revisit.when}.</b> Next change: {view.revisit.what.charAt(0).toUpperCase() + view.revisit.what.slice(1)}. Until then, the themes above stay the same.</p>
        </div>
      )}

      {speaking.length > 0 && <>
        <h3 className="now-sub">The planets speaking to you now</h3>
        {speaking.map((e) => <EncounterCard key={e.planet} e={e} />)}
      </>}

      <div className="card planet-pick">
        <h3>Hear from every planet</h3>
        <p className="muted small">Any of the nine can speak to you, in its own voice, about your years, your life now and what it wants from you.</p>
        <div className="chips" role="group" aria-label="Choose a planet">
          {GRAHAS.map((g) => (
            <button key={g} type="button" className={`chip-btn ${pick === g ? "on" : ""}`} aria-pressed={pick === g} onClick={() => setPick(pick === g ? null : g)}>
              <span aria-hidden="true">{VOICES[g].glyph}</span> {g}
            </button>
          ))}
        </div>
      </div>
      <div ref={pickedAt} className="pv-anchor" />
      {picked && <EncounterCard key={picked.planet} e={picked} start />}
    </div>
  );
}

function ThemeCard({ t, openWhy = false }: { t: NowTheme; openWhy?: boolean }) {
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
      <Collapse key={String(openWhy)} label="why this appears in your chart" open={openWhy}>
        <ul className="small">{t.why.map((x) => <li key={x}>{x}</li>)}</ul>
      </Collapse>
    </div>
  );
}

/** AP-10: a few quick, optional questions. Every one can be skipped and changed later. */
function ContextCard({ initial, chartId, onDone, onSkip }: {
  initial: Context | null; chartId?: string; onDone: (c: Context | null) => void; onSkip: () => void;
}) {
  const [c, setC] = useState<Context>(initial ?? {});
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const one = <K extends "relationship" | "work" | "familiarity">(k: K, list: [NonNullable<Context[K]>, string][], title: string) => (
    <fieldset className="ctx-q">
      <legend>{title}</legend>
      <div className="chips">
        {list.map(([v, l]) => (
          <button key={v} type="button" className={`chip-btn ${c[k] === v ? "on" : ""}`} aria-pressed={c[k] === v}
            onClick={() => setC({ ...c, [k]: c[k] === v ? undefined : v })}>{l}</button>
        ))}
      </div>
    </fieldset>
  );
  const toggle = (i: Interest) => {
    const now = new Set(c.interests ?? []);
    if (now.has(i)) now.delete(i); else now.add(i);
    setC({ ...c, interests: [...now] });
  };
  const save = async () => {
    setBusy(true); setNote(null);
    try {
      const where = await saveContext(chartId, isEmpty(c) ? null : c);
      onDone(isEmpty(c) ? null : c);
      if (where === "page") setNote("Used on this page only. Log in and save the chart to keep it.");
    } catch {
      setNote("We couldn't save that just now. Your answers are used on this page; try again later to keep them.");
      onDone(isEmpty(c) ? null : c);
    } finally { setBusy(false); }
  };
  return (
    <div className="card ctx-card">
      <h3>Make this more personal <small className="muted">(optional)</small></h3>
      <p className="muted small">A few taps help us pick examples that fit your life and leave out advice that doesn't. Your answers never change the chart itself. Skip any question.</p>
      {one("work", WORK, "Your work")}
      {one("relationship", RELATIONSHIP, "Relationships")}
      {one("familiarity", FAMILIARITY, "Astrology")}
      <fieldset className="ctx-q">
        <legend>What matters most to you now? <span className="muted">(any)</span></legend>
        <div className="chips">
          {INTERESTS.map(([v, l]) => (
            <button key={v} type="button" className={`chip-btn ${c.interests?.includes(v) ? "on" : ""}`} aria-pressed={!!c.interests?.includes(v)} onClick={() => toggle(v)}>{l}</button>
          ))}
        </div>
      </fieldset>
      <div className="ctx-actions">
        <button type="button" className="cta small" disabled={busy} onClick={save}>{busy ? "Saving…" : "Save"}</button>
        <button type="button" className="secondary" onClick={onSkip}>Skip for now</button>
      </div>
      {note && <p className="small muted">{note}</p>}
    </div>
  );
}
