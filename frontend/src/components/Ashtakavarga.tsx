import { useState } from "react";
import { Natal, TransitRow } from "../lib/api";
import { HOUSES } from "../lib/houses";
import { ord } from "../lib/insights";
import { SIGN_LORD } from "../lib/lifeareas";
import { Collapse } from "./Collapse";

const SIGNS = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"];
const FULL = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];

/** 0–8 bindus on one violet → rose → gold ramp, so strength reads at a glance without traffic-light noise. */
const RAMP = ["#15122c", "#1c1940", "#252058", "#2f2878", "#3e3599", "#6b4bb8", "#a95fae", "#de8a7e", "#ffcf6b"];
function tile(v: number) {
  const i = Math.max(0, Math.min(8, v));
  return { background: RAMP[i], color: i >= 7 ? "#1a1030" : i <= 1 ? "#8f89bf" : "#fff", boxShadow: i >= 6 ? `0 0 16px -6px ${RAMP[i]}` : undefined };
}
const band = (v: number) => (v >= 28 ? "good" : v >= 25 ? "mid" : "low");

export function Ashtakavarga({ natal, transits }: { natal: Natal; transits?: Record<string, TransitRow> }) {
  const { bav, sav, sav_total } = natal.ashtakavarga;
  const order = Array.from({ length: 12 }, (_, i) => (natal.lagna.sign_index + i) % 12);
  const max = Math.max(...sav);
  const best = order.reduce((b, s) => (sav[s] > sav[b] ? s : b), order[0]);
  const [house, setHouse] = useState<number | null>(null);
  return (
    <div className="card reveal akv">
      <div className="toolbar">
        <div>
          <h3>Ashtakavarga</h3>
          <p className="muted">The 8-fold strength map: how much support each house gets when planets pass through it. Tap a house to explore it.</p>
        </div>
        <div className="sav-total" title="Sarvashtakavarga total is always 337"><b>{sav_total}</b><span>SAV total</span></div>
      </div>

      <h4 className="akv-h">Sarvashtakavarga by house</h4>
      <div className="sav-strip anim">
        {order.map((s, i) => (
          <button key={s} className={`sav-col ${band(sav[s])} ${house === i + 1 ? "picked" : ""}`} style={{ ["--i" as string]: i }}
            onClick={() => setHouse(house === i + 1 ? null : i + 1)} aria-pressed={house === i + 1}>
            <span className="v">{sav[s]}</span>
            <div className="sbar"><i style={{ height: `${Math.round((sav[s] / max) * 100)}%` }} /></div>
            <span className="h">H{i + 1}</span><span className="s">{SIGNS[s]}</span>
          </button>
        ))}
      </div>
      <div className="legend">
        <span><i className="good" />28+ supportive</span><span><i className="mid" />25–27 steady</span><span><i className="low" />under 25 needs care</span>
        <span className="muted">Strongest: {ord(order.indexOf(best) + 1)} house ({FULL[best]}) with {sav[best]}</span>
      </div>
      {house && <HouseDetail key={house} house={house} natal={natal} transits={transits} onClose={() => setHouse(null)} />}

      <Collapse label="each planet's bindus (Bhinnashtakavarga heat map)" summary="7 planets × 12 houses">
        <div className="scroll">
          <div className="bav anim" style={{ gridTemplateColumns: `78px repeat(12, minmax(34px, 1fr))` }}>
            <span />
            {order.map((s, i) => <span key={s} className="bh">{SIGNS[s]}<small>H{i + 1}</small></span>)}
            {Object.entries(bav).map(([p, row], r) => (
              <Row key={p} p={p} r={r} cells={order.map((s) => row[s])} />
            ))}
          </div>
        </div>
        <p className="muted">A planet scores best when it transits a sign where it holds 4 or more of its own bindus.</p>
      </Collapse>
    </div>
  );
}

function Row({ p, r, cells }: { p: string; r: number; cells: number[] }) {
  return (
    <>
      <span className="bp">{p}</span>
      {cells.map((v, i) => <span key={i} className="bt" style={{ ...tile(v), ["--d" as string]: `${(r + i) * 45}ms` }}>{v}</span>)}
    </>
  );
}

function HouseDetail({ house, natal, transits, onClose }: { house: number; natal: Natal; transits?: Record<string, TransitRow>; onClose: () => void }) {
  const info = HOUSES[house];
  const sign = (natal.lagna.sign_index + house - 1) % 12;
  const lord = SIGN_LORD[sign];
  const lp = natal.planets[lord];
  const occupants = Object.entries(natal.planets).filter(([, v]) => v.house === house).map(([p]) => p);
  const passing = Object.entries(transits ?? {}).filter(([, t]) => t.house_from_lagna === house).map(([p]) => p);
  const sav = natal.ashtakavarga.sav[sign];
  const givers = Object.entries(natal.ashtakavarga.bav).map(([p, row]) => [p, row[sign]] as const).sort((a, b) => b[1] - a[1]);
  const verdict = sav >= 30 ? "very strong: transits here tend to bring clear, visible results"
    : sav >= 28 ? "strong: this area of life is well supported"
    : sav >= 25 ? "steady: results come with normal effort"
    : sav >= 22 ? "below average: give this area patience and extra care" : "weak: this area improves through conscious effort, remedies and good timing";
  return (
    <div className="house-detail">
      <button className="modal-x" onClick={onClose} aria-label="Close">×</button>
      <span className="eyebrow">{ord(house)} house · {info.sanskrit}</span>
      <h4>{info.name} <span>in {FULL[sign]}</span></h4>
      <div className="hd-tags">{info.type.map((t) => <span key={t} className="pill">{t}</span>)}</div>
      <div className="hd-grid">
        <div>
          <h5>What this house governs</h5>
          <ul>{info.themes.map((t) => <li key={t}>{t[0].toUpperCase() + t.slice(1)}</li>)}</ul>
          <p className="muted">Body: {info.body}. People: {info.people}. Natural karaka: {info.karaka}.</p>
        </div>
        <div>
          <h5>In your chart</h5>
          <ul>
            <li><b>{sav} bindus</b>: {verdict}.</li>
            <li>Ruled by <b>{lord}</b>, placed in your {ord(lp.house)} house in {lp.sign} ({lp.dignity}). So matters of the {ord(house)} house flow into the {ord(lp.house)}.</li>
            <li>{occupants.length ? <>Natal planets here: <b>{occupants.join(", ")}</b>. They colour this house for life.</> : "No natal planets here; the lord and transits do the work."}</li>
            <li>{passing.length ? <>Transiting now: <b>{passing.join(", ")}</b>. This area is active at the moment.</> : "No planet is transiting here right now."}</li>
            <li>Most supportive planets here: {givers.slice(0, 3).map(([p, v]) => `${p} (${v})`).join(", ")}. Least: {givers.slice(-2).map(([p, v]) => `${p} (${v})`).join(", ")}. When the most supportive planets transit {FULL[sign]}, expect the best results.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
