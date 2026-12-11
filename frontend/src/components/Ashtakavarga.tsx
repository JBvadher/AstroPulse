import { Natal } from "../lib/api";

const SIGNS = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"];

function heat(v: number, max: number) {
  const t = Math.min(1, v / max);
  return `hsla(${Math.round(t * 140)}, 75%, ${22 + t * 18}%, .85)`;
}

export function Ashtakavarga({ natal }: { natal: Natal }) {
  const { bav, sav, sav_total } = natal.ashtakavarga;
  const order = Array.from({ length: 12 }, (_, i) => (natal.lagna.sign_index + i) % 12);
  return (
    <div className="card reveal">
      <h3>Ashtakavarga (SAV total {sav_total})</h3>
      <div className="scroll">
        <table className="grid">
          <thead><tr><th></th>{order.map((s, i) => <th key={s}>{SIGNS[s]}<br /><small>H{i + 1}</small></th>)}</tr></thead>
          <tbody>
            {Object.entries(bav).map(([p, row]) => (
              <tr key={p}><th>{p}</th>{order.map((s) => <td key={s} style={{ background: heat(row[s], 8) }}>{row[s]}</td>)}</tr>
            ))}
            <tr className="sav"><th>SAV</th>{order.map((s) => <td key={s} style={{ background: heat(sav[s] - 18, 18) }}>{sav[s]}</td>)}</tr>
          </tbody>
        </table>
      </div>
      <p className="muted">Houses with SAV ≥ 28 tend to deliver during transits; below 25 they strain.</p>
    </div>
  );
}
