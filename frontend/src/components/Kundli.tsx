import { useState } from "react";
import { Natal, TransitRow } from "../lib/api";

const ABBR: Record<string, string> = { Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju", Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke" };
const SIGNS = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"];
// South Indian layout: fixed signs in a 4x4 ring (row, col).
const SOUTH_POS: [number, number][] = [[0, 1], [0, 2], [0, 3], [1, 3], [2, 3], [3, 3], [3, 2], [3, 1], [3, 0], [2, 0], [1, 0], [0, 0]];

type Div = "D1" | "D9" | "D10";

function placements(natal: Natal, div: Div): { lagna: number; bySign: string[][] } {
  const key = div === "D1" ? "sign_index" : div === "D9" ? "d9_sign_index" : "d10_sign_index";
  const bySign: string[][] = Array.from({ length: 12 }, () => []);
  for (const [p, v] of Object.entries(natal.planets)) {
    const idx = (v as any)[key] as number;
    bySign[idx].push(ABBR[p] + (v.retrograde && p !== "Rahu" && p !== "Ketu" ? "ᴿ" : ""));
  }
  const lagna = div === "D1" ? natal.lagna.sign_index : div === "D9" ? natal.lagna.d9_sign_index : natal.lagna.d10_sign_index;
  return { lagna, bySign };
}

function South({ lagna, bySign }: { lagna: number; bySign: string[][] }) {
  return (
    <div className="south">
      {SOUTH_POS.map(([r, c], sign) => (
        <div key={sign} className={`cell ${sign === lagna ? "lagna" : ""}`} style={{ gridRow: r + 1, gridColumn: c + 1 }}>
          <span className="sg">{SIGNS[sign]}</span>
          {sign === lagna && <span className="asc">Asc</span>}
          <div>{bySign[sign].join(" ")}</div>
        </div>
      ))}
      <div className="center" />
    </div>
  );
}

// North Indian: houses fixed, signs rotate. Label positions in a 300x300 box.
const NORTH_LABELS: [number, number][] = [[150, 80], [75, 35], [35, 75], [80, 150], [35, 225], [75, 265], [150, 220], [225, 265], [265, 225], [220, 150], [265, 75], [225, 35]];

function North({ lagna, bySign }: { lagna: number; bySign: string[][] }) {
  return (
    <svg viewBox="0 0 300 300" className="north">
      <rect x="1" y="1" width="298" height="298" fill="none" stroke="currentColor" />
      <path d="M1 1 L299 299 M299 1 L1 299 M150 1 L1 150 L150 299 L299 150 Z" fill="none" stroke="currentColor" />
      {NORTH_LABELS.map(([x, y], h) => {
        const sign = (lagna + h) % 12;
        return (
          <g key={h}>
            <text x={x} y={y - 12} className="num">{sign + 1}</text>
            <text x={x} y={y + 4} className="pl">{bySign[sign].join(" ")}</text>
          </g>
        );
      })}
    </svg>
  );
}

export type ChartStyle = "south" | "north";

export function ChartFrame({ style, lagna, bySign }: { style: ChartStyle; lagna: number; bySign: string[][] }) {
  return style === "north" ? <North lagna={lagna} bySign={bySign} /> : <South lagna={lagna} bySign={bySign} />;
}

export function Kundli({ natal, style, onStyle }: { natal: Natal; style: ChartStyle; onStyle: (s: ChartStyle) => void }) {
  const [div, setDiv] = useState<Div>("D1");
  const data = placements(natal, div);
  return (
    <div className="card reveal chart-card">
      <div className="toolbar">
        <h3>{div === "D1" ? "Rashi chart (D1)" : div === "D9" ? "Navamsa (D9)" : "Dasamsa (D10)"}</h3>
        <div className="seg">
          {(["D1", "D9", "D10"] as Div[]).map((d) => <button key={d} className={d === div ? "on" : ""} onClick={() => setDiv(d)}>{d}</button>)}
          <button onClick={() => onStyle(style === "north" ? "south" : "north")} title="Switch chart style">{style === "north" ? "South" : "North"}</button>
        </div>
      </div>
      <p className="muted chart-note">Your birth sky, frozen at the moment you arrived.</p>
      <ChartFrame style={style} {...data} />
    </div>
  );
}

/** Today's planets (Gochara) drawn on the natal Lagna, so houses line up with the Rashi chart. */
export function TransitKundli({ natal, transits, style }: { natal: Natal; transits: Record<string, TransitRow>; style: ChartStyle }) {
  const lagna = natal.lagna.sign_index;
  const bySign: string[][] = Array.from({ length: 12 }, () => []);
  for (const [p, t] of Object.entries(transits)) {
    const sign = (lagna + t.house_from_lagna - 1) % 12;
    bySign[sign].push((ABBR[p] ?? p.slice(0, 2)) + (t.retrograde && p !== "Rahu" && p !== "Ketu" ? "ᴿ" : ""));
  }
  return (
    <div className="card reveal chart-card transit">
      <div className="toolbar">
        <h3>Transit chart (today)</h3>
        <span className="live-dot">Live</span>
      </div>
      <p className="muted chart-note">Where the planets are right now, placed in your houses.</p>
      <ChartFrame style={style} lagna={lagna} bySign={bySign} />
    </div>
  );
}
