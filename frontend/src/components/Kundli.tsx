import { useState } from "react";
import { useMemo } from "react";
import { Natal, TransitRow } from "../lib/api";
import { nextIngress } from "../lib/ephem";
import { Tone, natalTone, transitTone } from "../lib/strength";

export interface Mark { t: string; tone: Tone; title: string }
const FULL_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];

const ABBR: Record<string, string> = { Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju", Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke" };
const SIGNS = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"];
// South Indian layout: fixed signs in a 4x4 ring (row, col).
const SOUTH_POS: [number, number][] = [[0, 1], [0, 2], [0, 3], [1, 3], [2, 3], [3, 3], [3, 2], [3, 1], [3, 0], [2, 0], [1, 0], [0, 0]];

type Div = "D1" | "D9" | "D10";

function placements(natal: Natal, div: Div): { lagna: number; bySign: Mark[][] } {
  const key = div === "D1" ? "sign_index" : div === "D9" ? "d9_sign_index" : "d10_sign_index";
  const bySign: Mark[][] = Array.from({ length: 12 }, () => []);
  for (const [p, v] of Object.entries(natal.planets)) {
    const idx = (v as any)[key] as number;
    const s = div === "D1" ? natalTone(v) : { tone: "" as Tone, why: "" };
    bySign[idx].push({ t: ABBR[p] + (v.retrograde && p !== "Rahu" && p !== "Ketu" ? "ᴿ" : ""), tone: s.tone, title: `${p}: ${s.why || v.dignity}` });
  }
  const lagna = div === "D1" ? natal.lagna.sign_index : div === "D9" ? natal.lagna.d9_sign_index : natal.lagna.d10_sign_index;
  return { lagna, bySign };
}

const Marks = ({ m }: { m: Mark[] }) => <>{m.map((x) => <span key={x.t} className={`pm ${x.tone}`} title={x.title}>{x.t}</span>)}</>;

function South({ lagna, bySign }: { lagna: number; bySign: Mark[][] }) {
  return (
    <div className="south">
      {SOUTH_POS.map(([r, c], sign) => (
        <div key={sign} className={`cell ${sign === lagna ? "lagna" : ""}`} style={{ gridRow: r + 1, gridColumn: c + 1 }}>
          <span className="sg">{SIGNS[sign]}</span>
          {sign === lagna && <span className="asc">Asc</span>}
          <div className="pms"><Marks m={bySign[sign]} /></div>
        </div>
      ))}
      <div className="center" />
    </div>
  );
}

// North Indian: houses fixed, signs rotate. Label positions in a 300x300 box.
const NORTH_LABELS: [number, number][] = [[150, 80], [75, 35], [35, 75], [80, 150], [35, 225], [75, 265], [150, 220], [225, 265], [265, 225], [220, 150], [265, 75], [225, 35]];

function North({ lagna, bySign }: { lagna: number; bySign: Mark[][] }) {
  return (
    <svg viewBox="0 0 300 300" className="north">
      <rect x="1" y="1" width="298" height="298" fill="none" stroke="currentColor" />
      <path d="M1 1 L299 299 M299 1 L1 299 M150 1 L1 150 L150 299 L299 150 Z" fill="none" stroke="currentColor" />
      {NORTH_LABELS.map(([x, y], h) => {
        const sign = (lagna + h) % 12;
        return (
          <g key={h}>
            <text x={x} y={y - 12} className="num">{sign + 1}</text>
            <text x={x} y={y + 4} className="pl">
              {bySign[sign].map((m, i) => <tspan key={m.t} className={m.tone} dx={i ? 4 : 0}><title>{m.title}</title>{m.t}</tspan>)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export type ChartStyle = "south" | "north";

export function ChartFrame({ style, lagna, bySign }: { style: ChartStyle; lagna: number; bySign: Mark[][] }) {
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
      {div === "D1" && <Legend good="Strong" mid="Mixed" bad="Weak" />}
    </div>
  );
}

const Legend = ({ good, mid, bad }: { good: string; mid: string; bad: string }) => (
  <div className="chart-legend"><span className="good">{good}</span><span className="mid">{mid}</span><span className="bad">{bad}</span></div>
);

/** Today's planets (Gochara) drawn on the natal Lagna, coloured by how well each is working for you, plus what moves next. */
export function TransitKundli({ natal, transits, style }: { natal: Natal; transits: Record<string, TransitRow>; style: ChartStyle }) {
  const lagna = natal.lagna.sign_index;
  const bySign: Mark[][] = Array.from({ length: 12 }, () => []);
  for (const [p, t] of Object.entries(transits)) {
    const sign = (lagna + t.house_from_lagna - 1) % 12;
    const s = transitTone(p, t);
    bySign[sign].push({ t: (ABBR[p] ?? p.slice(0, 2)) + (t.retrograde && p !== "Rahu" && p !== "Ketu" ? "ᴿ" : ""), tone: s.tone, title: `${p}: ${s.why}` });
  }
  const next = useMemo(() => Object.entries(transits)
    .filter(([, t]) => typeof (t as any).longitude === "number")
    .map(([p, t]) => nextIngress(p, (t as any).longitude as number))
    .filter((x): x is NonNullable<typeof x> => !!x)
    .sort((a, b) => a.ms - b.ms), [transits]);
  const when = (ms: number) => new Date(ms).toLocaleString(undefined, ms - Date.now() < 3 * 86400000
    ? { weekday: "short", hour: "numeric", minute: "2-digit" } : { day: "numeric", month: "short", year: ms - Date.now() > 300 * 86400000 ? "numeric" : undefined });
  return (
    <div className="card reveal chart-card transit">
      <div className="toolbar">
        <h3>Transit chart (today)</h3>
        <span className="live-dot">Live</span>
      </div>
      <p className="muted chart-note">Where the planets are right now, placed in your houses.</p>
      <ChartFrame style={style} lagna={lagna} bySign={bySign} />
      <Legend good="Working well for you" mid="Mixed" bad="Testing you" />
      {next.length > 0 && (
        <div className="next-moves">
          <h4>What moves next</h4>
          <ul>
            {next.map((n) => {
              const house = ((n.to - lagna + 12) % 12) + 1;
              return (
                <li key={n.planet}>
                  <b>{n.planet}</b> {n.backward && n.planet !== "Rahu" && n.planet !== "Ketu" ? "slips back into" : "enters"} {FULL_SIGNS[n.to]} <span className="muted">· your {ordinal(house)} house</span>
                  <time>{when(n.ms)}</time>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}

function ordinal(n: number) { const s = ["th", "st", "nd", "rd"], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
