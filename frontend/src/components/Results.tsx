import { CSSProperties, ReactNode, Suspense, lazy, useMemo, useRef, useState } from "react";
import { Blueprint, ChartSummary, EventAnalysis } from "../lib/api";
import { Insight, insights, periodGuide, welcome } from "../lib/insights";
import { Ashtakavarga } from "./Ashtakavarga";
import { ChartStyle, Kundli, TransitKundli } from "./Kundli";
import { Nakshatras } from "./Nakshatras";
import { Collapse } from "./Collapse";
import { LifeArea } from "./LifeArea";
import { Quote } from "./Quote";
import { Locked, Plans } from "./Plans";
import { atLeast, usePlan } from "../lib/plan";
import { AskChat } from "./AskChat";
import { Now } from "./Now";
import { HouseStrengths } from "./HouseStrengths";
import { DEPTHS, Depth, useDepth } from "../lib/depth";
import { loadContext } from "../lib/context";
import { NAKSHATRA } from "../lib/insights";

// the numerology tab carries a lot of text, so it loads only when opened
const Numerology = lazy(() => import("./Numerology"));

type Tab = "now" | "chart" | "numbers" | "career" | "money" | "love" | "ask";
const TABS: { id: Tab; label: string; short: string; icon: string; next: string }[] = [
  { id: "now", label: "Now", short: "Now", icon: "⚡", next: "See what matters now" },
  { id: "chart", label: "Chart analysis", short: "Chart", icon: "🪐", next: "See chart analysis" },
  { id: "numbers", label: "Numerology", short: "Numbers", icon: "🔢", next: "See numerology" },
  { id: "career", label: "Career", short: "Career", icon: "💼", next: "See career" },
  { id: "money", label: "Money", short: "Money", icon: "💰", next: "See money" },
  { id: "love", label: "Love", short: "Love", icon: "💞", next: "See love" },
  { id: "ask", label: "Ask Astro Pulse", short: "Ask", icon: "✦", next: "Ask Astro Pulse a question" },
];

const fmt = (iso: string, tz: string) =>
  new Date(iso).toLocaleString(undefined, { timeZone: tz, dateStyle: "medium", timeStyle: "short" });
const DASHA_LABEL: Record<string, string> = { mahadasha: "Mahadasha", antardasha: "Antardasha", pratyantardasha: "Pratyantar" };

export function Results({ data, greet = false, actions, chartId, chart, readOnly = false }: {
  data: Blueprint; greet?: boolean; actions?: ReactNode; chartId?: string;
  /** The saved chart being shown, for what the person told us about themselves (AP-10). */
  chart?: ChartSummary;
  /** An admin's read-only look at someone's chart: no chat and no alert controls. */
  readOnly?: boolean;
}) {
  const { natal, transits, upcoming } = data;
  const tz = natal.birth.timezone;
  const [style, setStyle] = useState<ChartStyle>("north");
  const hello = useMemo(() => welcome(data), [data]);
  const notes = useMemo(() => insights(data), [data]);
  const guide = useMemo(() => periodGuide(data), [data]);
  const [tab, setTab] = useState<Tab>("now");
  const familiarity = useMemo(() => (readOnly ? chart?.context : loadContext(chartId, chart?.context))?.familiarity, [chartId, chart, readOnly]);
  const [depth, setDepth] = useDepth(familiarity);
  const simple = depth === "simple";
  const live = usePlan();
  const level = live?.level ?? data.plan ?? "free";
  const paid = atLeast(level, "basic");
  const tabsTop = useRef<HTMLDivElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  // A new tab always starts at its top. The tab bar is sticky, so scrolling it "into view" did nothing once it was stuck
  // under the menu; measure a plain marker just above it instead. The jump is instant (no long animated scroll), and
  // focus moves to the new tab's content for keyboard and screen-reader users.
  const pick = (t: Tab) => {
    setTab(t);
    requestAnimationFrame(() => {
      const mark = tabsTop.current;
      if (!mark) return;
      const nav = document.querySelector("nav.top")?.getBoundingClientRect().bottom ?? 60;
      const y = mark.getBoundingClientRect().top + window.scrollY - nav - 6;
      if (window.scrollY > y + 2) window.scrollTo({ top: Math.max(0, y), behavior: "auto" });
      panel.current?.focus({ preventScroll: true });
    });
  };
  const take = (i: number) => notes[i] && <InsightCard key={i} n={notes[i]} />;
  const expertBlock = (
    <>
      <div className="two charts">
        <Kundli natal={natal} style={style} onStyle={setStyle} />
        <TransitKundli natal={natal} transits={transits.planets} style={style} />
      </div>

      <div className="card reveal dasha-strip">
        {Object.entries(transits.active_dasha).map(([lvl, d]) => (
          <div key={lvl}><span>{DASHA_LABEL[lvl] ?? lvl}</span><b>{d.lord}</b><small>until {new Date(d.end).toLocaleDateString(undefined, { timeZone: tz, dateStyle: "medium" })}</small></div>
        ))}
        <div className="sat"><span>Saturn from Moon</span><b>{transits.sade_sati?.phase ?? "Clear skies"}</b><small>{transits.sade_sati ? "Saturn is testing and strengthening you" : "No Sade Sati, Ashtama or Kantaka Shani now"}</small></div>
      </div>

      {take(0)}

      <div className="card reveal">
        <h2>Natal Blueprint{natal.name ? ` – ${natal.name}` : ""}</h2>
        <p className="muted">{natal.birth.local_iso} · {tz} · {natal.birth.place} · {natal.ayanamsa} {natal.ayanamsa_value.toFixed(4)}°</p>
        <p><b>Lagna</b> {natal.lagna.formatted} ({natal.lagna.nakshatra.name} {natal.lagna.nakshatra.pada}), lord {natal.lagna.lord}</p>
        <Collapse label="planet table" summary={`${Object.keys(natal.planets).length} grahas with D9 and D10`}>
        <div className="scroll">
          <table>
            <thead><tr><th>Graha</th><th>Position</th><th>Nakshatra</th><th>H</th><th>Dignity</th><th>D9</th><th>D10</th><th>Function</th></tr></thead>
            <tbody>
              {Object.entries(natal.planets).map(([p, v]) => (
                <tr key={p}>
                  <td>{p}{v.retrograde && p !== "Rahu" && p !== "Ketu" ? " ᴿ" : ""}{v.combust ? " ☀︎" : ""}</td>
                  <td>{v.formatted}</td><td>{v.nakshatra.name} {v.nakshatra.pada}</td><td>{v.house}</td>
                  <td>{v.dignity}{v.neechabhanga?.length ? " (NB)" : ""}</td>
                  <td>{v.d9_sign}{v.vargottama ? " ★" : ""}</td><td>{v.d10_sign}</td>
                  <td>{natal.functional_nature[p]?.nature ?? "–"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        </Collapse>
      </div>

      <Nakshatras natal={natal} />

      <div className="insight-pair">{take(1)}{take(2)}</div>

      <div className="card reveal">
        <h3>Live transits on your chart</h3>
        <Collapse label="transit table" summary="where every planet is now, from your Lagna and Moon">
        <div className="scroll">
          <table>
            <thead><tr><th>Graha</th><th>Now</th><th>Nakshatra</th><th>From Lagna</th><th>From Moon</th><th>SAV</th><th>BAV</th><th>Gochara</th></tr></thead>
            <tbody>
              {Object.entries(transits.planets).map(([p, t]) => (
                <tr key={p}><td>{p}{t.retrograde && p !== "Rahu" && p !== "Ketu" ? " ᴿ" : ""}</td><td>{t.position}</td><td>{t.nakshatra}</td>
                  <td>{t.house_from_lagna}</td><td>{t.house_from_moon}</td><td>{t.sav}</td><td>{t.bav ?? "–"}</td><td>{t.gochara_from_moon ?? "–"}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        </Collapse>
      </div>

      {take(3)}
      <Ashtakavarga natal={natal} transits={transits.planets} />
      <div className="insight-pair">{take(4)}{take(5)}</div>

    </>
  );
  const tabs = TABS.filter((t) => (t.id !== "money" || data.life?.money) && !(readOnly && t.id === "ask")); // older servers send no money reading
  return (
    <div className="results">
      {data.message && <div className={`notice ${data.email_sent === false ? "warn" : ""}`}>{data.message}</div>}
      {natal.warnings.map((w) => <div key={w} className="notice warn">{w}</div>)}

      {greet && (
        <div className="card welcome reveal">
          <div className="welcome-glow" />
          <span className="eyebrow">Your cosmic blueprint is ready</span>
          <h2>{hello.title}</h2>
          <p>{hello.text}</p>
        </div>
      )}

      <div ref={tabsTop} className="tabs-top" aria-hidden="true" />
      <div className="tabs" role="tablist" style={{ ["--n" as string]: tabs.length } as CSSProperties}>
        {tabs.map((t) => (
          <button key={t.id} role="tab" aria-selected={tab === t.id} className={`${tab === t.id ? "on" : ""} t-${t.id}`} onClick={() => pick(t.id)}>
            <span className="t-icon" aria-hidden="true">{t.icon}</span> <span className="t-long">{t.label}</span><span className="t-short">{t.short}</span>
          </button>
        ))}
      </div>

      {tab !== "ask" && <DepthSwitch depth={depth} onChange={setDepth} />}

      <div ref={panel} role="tabpanel" tabIndex={-1} className="tab-panel" aria-label={tabs.find((t) => t.id === tab)?.label}>
      {tab === "now" && <Now data={data} chartId={chartId} chart={chart} readOnly={readOnly} depth={depth} />}
      {tab === "numbers" && <Suspense fallback={<p className="muted center">Counting your numbers…</p>}><Numerology date={natal.birth.local_iso.slice(0, 10)} name={natal.name} paid={paid} /></Suspense>}
      {tab === "ask" && <AskChat data={data} chartId={chartId ?? (data as Blueprint & { chart?: { user_id: string } }).chart?.user_id} />}
      {(tab === "career" || tab === "money" || tab === "love") && <LifeArea key={tab} data={data} kind={tab} paid={paid} />}
      {tab === "chart" && <>
      <div className={`card reveal period ${guide.tone}`}>
        <span className="eyebrow">Your current period</span>
        <h3>{guide.headline}</h3>
        {guide.summary && <p>{guide.summary}</p>}
        <div className="period-cols">
          <div><h4 className="ok">Your next steps</h4><ol>{guide.todo.map((x) => <li key={x}>{x}</li>)}</ol></div>
          <div>
            <h4 className="bad">Go easy on</h4><ul>{guide.avoid.map((x) => <li key={x}>{x[0].toUpperCase() + x.slice(1)}</li>)}</ul>
            {guide.focus.length > 0 && <><h4 className="gold">Where life is active</h4><ul>{guide.focus.map((x) => <li key={x}>{x}</li>)}</ul></>}
          </div>
        </div>
      </div>

      <HouseStrengths natal={natal} />
      {simple && <SimpleStar natal={natal} />}
      {simple && take(0)}
      {simple ? (
        <div className="card reveal simple-more">
          <h3>Your charts and the expert details</h3>
          <p className="muted small">Your birth chart, today's sky, planet tables, nakshatras and Ashtakavarga. Switch to Standard or Expert above to see them laid out, or open them here.</p>
          <Collapse label="charts and expert details" summary="for those who like the technical side">
            {expertBlock}
          </Collapse>
        </div>
      ) : expertBlock}

      <div className="card reveal">
        <h3>Next 3 events for your chart</h3>
        {upcoming.length === 0 && <p className="muted">Nothing above the alert threshold in the next 45 days. A calm stretch to build on.</p>}
        <ul className="events">
          {upcoming.slice(0, 3).map((e) => (
            <li key={e.id}>
              <div className="ev-head">
                <span className={`sev s${Math.min(10, e.severity)}`}>{e.severity}</span>
                <div className="ev-body"><b>{e.title}</b><br /><span className="muted">{fmt(e.exact_utc, tz)}</span>
                  {e.analysis && <span className={`tone ${e.analysis.tone}`}>{e.analysis.tone}</span>}
                  {!simple && <p>{e.summary}</p>}</div>
              </div>
              {e.analysis && <Analysis a={e.analysis} />}
              {!e.analysis && e.locked && <Locked what="Full report: what it means for you, timeline, do's, don'ts and remedies" />}
            </li>
          ))}
        </ul>
        {upcoming.length > 3 && <p className="muted">{upcoming.length - 3} more events follow in the next 45 days. {paid ? "Each one arrives by email before it happens." : "With Plus, each one arrives by email and on your phone before it happens."}</p>}
      </div>

      {!simple && notes.length > 6 && <div className="insight-pair">{notes.slice(6).map((n, i) => <InsightCard key={i} n={n} />)}</div>}
      </>}
      </div>

      <div className="tab-next">
        {tabs.filter((t) => t.id !== tab).map((t) => <button key={t.id} className={`ghost ${t.id === "ask" ? "ask-next" : ""}`} onClick={() => pick(t.id)}>{t.icon} {t.next}</button>)}
      </div>
      {!readOnly && actions}
      <Quote />
      {/* once someone has subscribed, the results stop selling to them */}
      {!paid && !readOnly && <Plans title="Get every transit report and alert for ₹51" />}
    </div>
  );
}

function DepthSwitch({ depth, onChange }: { depth: Depth; onChange: (d: Depth) => void }) {
  return (
    <div className="depth-row">
      <span className="muted small" id="depth-label">Reading depth</span>
      <div className="seg small" role="radiogroup" aria-labelledby="depth-label">
        {DEPTHS.map(([d, l, hint]) => (
          <button key={d} type="button" role="radio" aria-checked={depth === d} title={hint} className={depth === d ? "on" : ""} onClick={() => onChange(d)}>{l}</button>
        ))}
      </div>
    </div>
  );
}

/** The birth star in plain words, for the Simple view (feedback 17: the full nakshatra card read like a foreign language). */
function SimpleStar({ natal }: { natal: Blueprint["natal"] }) {
  const n = natal.planets.Moon.nakshatra;
  return (
    <div className="card reveal">
      <span className="eyebrow">Your birth star</span>
      <h3>{n.name}</h3>
      <p>The Moon was in {n.name} when you were born. Traditionally it gives {NAKSHATRA[n.name] ?? "its own gifts"}.</p>
      <p className="muted small">It is one of 27 star groups the Moon passes through each month. It also sets the order of your life periods (dashas), which is why your current chapter is ruled by the planets on the Now tab.</p>
    </div>
  );
}

function InsightCard({ n }: { n: Insight }) {
  return (
    <div className="card reveal insight">
      <span className="i-icon" aria-hidden="true">{n.icon}</span>
      <div><h4>{n.title}</h4><p>{n.text}</p></div>
    </div>
  );
}

function Analysis({ a }: { a: EventAnalysis }) {
  const [open, setOpen] = useState(false);
  return (
    <div className={`analysis ${open ? "open" : ""}`}>
      <button className="toggle" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="chev" aria-hidden="true">▸</span>{open ? "Close full analysis" : "Open full analysis"}
      </button>
      {open && (
        <div className="analysis-body">
          <div className="tl">
            <div><span>Begins</span>{a.timeline.start}</div><div><span>Peak</span>{a.timeline.peak}</div><div><span>Settles</span>{a.timeline.end}</div>
          </div>
          <h4>Why it matters for your chart</h4>
          <ul>{a.mechanics.map((m) => <li key={m}>{m}</li>)}</ul>
          <h4>How it manifests</h4>
          <ul>{a.domains.map((d) => <li key={d.domain}><b>{d.domain}</b> <span className="muted">({d.houses})</span>: {d.text}</li>)}</ul>
          {a.deep.map((b) => (
            <div key={b.title}><h4>{b.title}</h4><ul>{b.items.map((x) => <li key={x}>{x}</li>)}</ul></div>
          ))}
          <div className="three">
            <div><h4 className="ok">Do</h4><ul>{a.dos.map((x) => <li key={x}>{x}</li>)}</ul></div>
            <div><h4 className="bad">Avoid</h4><ul>{a.donts.map((x) => <li key={x}>{x}</li>)}</ul></div>
            <div><h4 className="gold">Remedies</h4><ul>{a.remedies.map((x) => <li key={x}>{x}</li>)}</ul></div>
          </div>
          <button className="link close-bottom" onClick={() => setOpen(false)}>Close full analysis</button>
        </div>
      )}
    </div>
  );
}
