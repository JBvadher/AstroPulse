import { Natal } from "../lib/api";
import { NAKSHATRA } from "../lib/insights";
import { Collapse } from "./Collapse";
import { GANA_TEXT, nakDetail, padaAim } from "../lib/nakshatra";

const dm = (deg: number) => `${Math.floor(deg)}°${String(Math.floor((deg % 1) * 60)).padStart(2, "0")}′`;

/** Nakshatra deep dive: Janma nakshatra in full, then every point down to KP sub and sub-sub lord. */
export function Nakshatras({ natal }: { natal: Natal }) {
  const rows = [
    { key: "Lagna", lon: natal.lagna.longitude, d9: natal.lagna.d9_sign_index },
    ...Object.entries(natal.planets).map(([p, v]) => ({ key: p, lon: v.longitude, d9: v.d9_sign_index })),
  ].map((r) => ({ ...r, n: nakDetail(r.lon) }));
  const moon = rows.find((r) => r.key === "Moon")!;
  const m = moon.n;
  const aim = padaAim(moon.d9);
  return (
    <div className="card reveal naks">
      <div className="toolbar">
        <div>
          <h3>Your nakshatras</h3>
          <p className="muted">The 27 lunar mansions, divided down to KP sub and sub-sub lord for precise timing.</p>
        </div>
      </div>
      <div className="janma">
        <div className="janma-orb" title="Position in the zodiac, not a score"><small>Nakshatra</small><b>#{m.index + 1}</b><small>of 27</small></div>
        <div className="janma-body">
          <span className="eyebrow">Janma nakshatra (your Moon)</span>
          <h4>{m.name} <span>pada {m.pada}</span></h4>
          <p>{m.name} gives you {NAKSHATRA[m.name] ?? "a unique gift"}. Its deity is {m.info.deity} and its symbol is {m.info.symbol}; its power (shakti) is {m.info.power}.</p>
          <div className="nak-bar" title={`${dm(m.degIn)} of 13°20′ travelled`}><i style={{ width: `${(m.pct * 100).toFixed(1)}%` }} /><span style={{ left: `${(m.pct * 100).toFixed(1)}%` }} /></div>
          <div className="nak-facts">
            <span>Lord chain <b>{m.lord} → {m.sub} → {m.subSub}</b></span>
            <span>Gana <b>{m.info.gana}</b> ({GANA_TEXT[m.info.gana]})</span>
            <span>Nature <b>{m.info.nature}</b></span>
            <span>Pada aim <b>{aim.aim}</b> ({aim.text})</span>
          </div>
          <p className="nak-note">#{m.index + 1} of 27 is simply where {m.name} sits in the sequence of 27 nakshatras, counted from Ashwini (#1) to Revati (#27). It is a position, not a score: no nakshatra is good or bad, each has its own gifts.</p>
          <p className="muted">Your life story is told in Dashas starting from {m.lord}, the lord of {m.name}. Within it, {m.sub} (sub lord) fine-tunes how the Moon delivers, and {m.subSub} adds the last layer of detail.</p>
        </div>
      </div>
      <Collapse label="every planet and the Lagna" summary="nakshatra, pada and KP lords">
        <div className="scroll">
          <table className="nak-table">
            <thead><tr><th>Point</th><th>Nakshatra</th><th>Pada</th><th>Travelled</th><th>Star lord</th><th>Sub lord</th><th>Sub-sub</th><th>Deity</th><th>Gana</th></tr></thead>
            <tbody>
              {rows.map(({ key, n }) => (
                <tr key={key}>
                  <td><b>{key}</b></td><td>{n.name}</td><td>{n.pada}</td>
                  <td><div className="nak-mini"><i style={{ width: `${(n.pct * 100).toFixed(0)}%` }} /></div><small>{dm(n.degIn)}</small></td>
                  <td>{n.lord}</td><td>{n.sub}</td><td>{n.subSub}</td><td className="muted">{n.info.deity.split(",")[0]}</td><td>{n.info.gana}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">In KP astrology the sub lord decides whether a planet's promise is fulfilled; the star lord shows where its results come from.</p>
        </div>
      </Collapse>
    </div>
  );
}
