import { Natal } from "../lib/api";
import { HOUSE, ord } from "../lib/insights";

const SIGNS = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"];
const FULL = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];

/** 0–8 bindus on one violet → rose → gold ramp, so strength reads at a glance without traffic-light noise. */
const RAMP = ["#15122c", "#1c1940", "#252058", "#2f2878", "#3e3599", "#6b4bb8", "#a95fae", "#de8a7e", "#ffcf6b"];
function tile(v: number) {
  const i = Math.max(0, Math.min(8, v));
  return { background: RAMP[i], color: i >= 7 ? "#1a1030" : i <= 1 ? "#8f89bf" : "#fff", boxShadow: i >= 6 ? `0 0 16px -6px ${RAMP[i]}` : undefined };
}
const band = (v: number) => (v >= 28 ? "good" : v >= 25 ? "mid" : "low");

export function Ashtakavarga({ natal }: { natal: Natal }) {
  const { bav, sav, sav_total } = natal.ashtakavarga;
  const order = Array.from({ length: 12 }, (_, i) => (natal.lagna.sign_index + i) % 12);
  const max = Math.max(...sav);
  const best = order.reduce((b, s) => (sav[s] > sav[b] ? s : b), order[0]);
  const bestHouse = order.indexOf(best) + 1;
  return (
    <div className="card reveal akv">
      <div className="toolbar">
        <div>
          <h3>Ashtakavarga</h3>
          <p className="muted">The 8-fold strength map: how much support each house gets when planets pass through it.</p>
        </div>
        <div className="sav-total" title="Sarvashtakavarga total is always 337">
          <b>{sav_total}</b><span>SAV total</span>
        </div>
      </div>

      <h4 className="akv-h">Sarvashtakavarga by house</h4>
      <div className="sav-strip">
        {order.map((s, i) => (
          <div key={s} className={`sav-col ${band(sav[s])}`} title={`${ord(i + 1)} house · ${FULL[s]} · ${sav[s]} bindus: ${HOUSE[i + 1]}`}>
            <span className="v">{sav[s]}</span>
            <div className="sbar"><i style={{ height: `${Math.round((sav[s] / max) * 100)}%`, animationDelay: `${150 + i * 60}ms` }} /></div>
            <span className="h">H{i + 1}</span><span className="s">{SIGNS[s]}</span>
          </div>
        ))}
      </div>
      <div className="legend">
        <span><i className="good" />28+ supportive</span><span><i className="mid" />25–27 steady</span><span><i className="low" />under 25 needs care</span>
        <span className="muted">Strongest: {ord(bestHouse)} house ({FULL[best]}) with {sav[best]}</span>
      </div>

      <h4 className="akv-h">Bhinnashtakavarga (each planet's bindus)</h4>
      <div className="scroll">
        <div className="bav" style={{ gridTemplateColumns: `78px repeat(12, minmax(34px, 1fr))` }}>
          <span />
          {order.map((s, i) => <span key={s} className="bh">{SIGNS[s]}<small>H{i + 1}</small></span>)}
          {Object.entries(bav).map(([p, row]) => (
            <Row key={p} p={p} r={Object.keys(bav).indexOf(p)} cells={order.map((s) => row[s])} />
          ))}
        </div>
      </div>
      <p className="muted">A planet scores best when it transits a sign where it holds 4 or more of its own bindus.</p>
    </div>
  );
}

function Row({ p, r, cells }: { p: string; r: number; cells: number[] }) {
  return (
    <>
      <span className="bp">{p}</span>
      {cells.map((v, i) => <span key={i} className="bt" style={{ ...tile(v), animationDelay: `${(r + i) * 35}ms` }}>{v}</span>)}
    </>
  );
}
