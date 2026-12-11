import { Blueprint, EventAnalysis } from "../lib/api";
import { Ashtakavarga } from "./Ashtakavarga";
import { Kundli } from "./Kundli";

const fmt = (iso: string, tz: string) =>
  new Date(iso).toLocaleString(undefined, { timeZone: tz, dateStyle: "medium", timeStyle: "short" });

export function Results({ data }: { data: Blueprint }) {
  const { natal, transits, upcoming } = data;
  const tz = natal.birth.timezone;
  return (
    <div className="results">
      {data.message && <div className={`notice ${data.email_sent === false ? "warn" : ""}`}>{data.message}</div>}
      {natal.warnings.map((w) => <div key={w} className="notice warn">{w}</div>)}
      <div className="card reveal">
        <h2>Natal Blueprint{natal.name ? ` – ${natal.name}` : ""}</h2>
        <p className="muted">{natal.birth.local_iso} · {tz} · {natal.birth.place} · {natal.ayanamsa} {natal.ayanamsa_value.toFixed(4)}°</p>
        <p><b>Lagna</b> {natal.lagna.formatted} ({natal.lagna.nakshatra.name} {natal.lagna.nakshatra.pada}), lord {natal.lagna.lord}</p>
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
      </div>
      <div className="two">
        <Kundli natal={natal} />
        <div className="card reveal">
          <h3>Vimshottari Dasha now</h3>
          <ul>
            {Object.entries(transits.active_dasha).map(([lvl, d]) => (
              <li key={lvl}><b>{lvl}</b>: {d.lord} <span className="muted">until {fmt(d.end, tz)}</span></li>
            ))}
          </ul>
          <h3>Saturn from Moon</h3>
          <p>{transits.sade_sati?.phase ?? "No Sade Sati, Ashtama or Kantaka Shani now."}</p>
        </div>
      </div>
      <Ashtakavarga natal={natal} />
      <div className="card reveal">
        <h3>Live transits on your chart</h3>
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
      </div>
      <div className="card reveal">
        <h3>Upcoming events you would be alerted about</h3>
        {upcoming.length === 0 && <p className="muted">Nothing above the alert threshold in the next 45 days.</p>}
        <ul className="events">
          {upcoming.map((e) => (
            <li key={e.id}>
              <span className={`sev s${Math.min(10, e.severity)}`}>{e.severity}</span>
              <div className="ev-body"><b>{e.title}</b><br /><span className="muted">{fmt(e.exact_utc, tz)}</span>
                {e.analysis && <span className={`tone ${e.analysis.tone}`}>{e.analysis.tone}</span>}
                <p>{e.summary}</p>
                {e.analysis && <Analysis a={e.analysis} />}</div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Analysis({ a }: { a: EventAnalysis }) {
  return (
    <details className="analysis">
      <summary>Full analysis for your chart</summary>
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
    </details>
  );
}
