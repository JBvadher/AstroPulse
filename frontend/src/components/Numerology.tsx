import { useState } from "react";
import { LOSHU_LAYOUT, LOSHU_MEANING, NUMBER_INFO, PERSONAL_YEAR, loShu, numerology } from "../lib/numerology";

/** Collapsible numerology section: Mulank, Bhagyank, Name number and Personal year. */
export function Numerology({ date, name }: { date: string; name?: string | null }) {
  const [open, setOpen] = useState(false);
  const n = numerology(date, name);
  const tiles: { k: string; v: number; sub: string; extra?: string }[] = [
    { k: "Mulank (Psychic number)", v: n.mulank, sub: "How you see yourself, from your birth day" },
    { k: "Bhagyank (Destiny number)", v: n.bhagyank, sub: "Where life is steering you, from your full birth date" },
    ...(n.name ? [{ k: "Name number", v: n.name.number, sub: `How the world meets you (Chaldean total ${n.name.compound})` }] : []),
    { k: `Personal year ${n.year}`, v: n.personalYear, sub: "The theme of this year for you", extra: PERSONAL_YEAR[n.personalYear] },
  ];
  const lucky = NUMBER_INFO[n.mulank];
  return (
    <div className="card reveal numero">
      <button className="numero-head" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="numero-orbs">{[n.mulank, n.bhagyank, n.personalYear].map((v, i) => <i key={i}>{v}</i>)}</span>
        <span className="numero-title"><b>Your numerology</b><small>Mulank {n.mulank} · Bhagyank {n.bhagyank}{n.name ? ` · Name ${n.name.number}` : ""} · Year {n.personalYear}</small></span>
        <span className="chev">{open ? "Close" : "Open"}</span>
      </button>
      {open && (
        <div className="numero-body">
          <div className="numero-grid">
            {tiles.map((t) => {
              const info = NUMBER_INFO[t.v];
              return (
                <div key={t.k} className="ntile">
                  <div className="nnum">{t.v}</div>
                  <div>
                    <h4>{t.k}</h4>
                    <p className="muted">{t.sub}. Ruled by <b>{info.planet}</b>: {info.keywords}.</p>
                    <p>{t.extra ? `This is ${t.extra}.` : info.gift}</p>
                  </div>
                </div>
              );
            })}
          </div>
          <div className="lucky">
            <span>Lucky days <b>{lucky.days}</b></span>
            <span>Colours <b>{lucky.colours}</b></span>
            <span>Friendly numbers <b>{lucky.friends.join(", ")}</b></span>
          </div>
          {n.name && n.name.number !== n.mulank && !lucky.friends.includes(n.name.number) && (
            <p className="muted">Your name number {n.name.number} and birth number {n.mulank} pull in different directions. Many people bring them closer with a small spelling change; it's optional, and your chart matters more.</p>
          )}
          {!n.name && <p className="muted">Add your full name to the chart to see your name number.</p>}
          <LoShu date={date} />
        </div>
      )}
    </div>
  );
}

const CENTER: Record<number, [number, number]> = {};
LOSHU_LAYOUT.forEach((row, r) => row.forEach((n, c) => { CENTER[n] = [50 + c * 100, 50 + r * 100]; }));

function LoShu({ date }: { date: string }) {
  const g = loShu(date);
  const [pick, setPick] = useState<number | null>(null);
  let seq = 0;
  return (
    <div className="loshu-wrap">
      <h4 className="akv-h">Lo Shu grid</h4>
      <p className="muted">The ancient 3×3 magic square: every row, column and diagonal adds up to 15. Your birth date's digits (plus your Bhagyank{Number(date.slice(8, 10)) > 9 ? " and Mulank" : ""}) light up the numbers you carry. Tap any square.</p>
      <div className="loshu-grid-row">
        <div className="loshu">
          {LOSHU_LAYOUT.flat().map((num) => {
            const c = g.counts[num];
            return (
              <button key={num} className={`ls ${c ? "on" : "off"} ${pick === num ? "pick" : ""}`} onClick={() => setPick(pick === num ? null : num)}>
                <span className="ls-ghost">{num}</span>
                <span className="ls-digits">{Array.from({ length: c }, () => <i key={seq} style={{ animationDelay: `${0.15 + seq++ * 0.12}s` }}>{num}</i>)}</span>
              </button>
            );
          })}
          <svg viewBox="0 0 300 300" className="ls-lines" aria-hidden="true">
            {g.planes.map((p, i) => {
              const [a, , b] = p.cells.map((n) => CENTER[n]);
              return <line key={p.name} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} style={{ animationDelay: `${1.2 + i * 0.25}s` }} />;
            })}
          </svg>
        </div>
        <div className="loshu-text">
          {pick ? (
            <div className="ls-detail">
              <b>{pick}: {LOSHU_MEANING[pick].theme}</b>
              <p>{g.counts[pick] === 0 ? LOSHU_MEANING[pick].miss : g.counts[pick] >= 3 ? LOSHU_MEANING[pick].many : LOSHU_MEANING[pick].have}</p>
              <small className="muted">{g.counts[pick] === 0 ? "Missing in your grid" : `Appears ${g.counts[pick]}× in your grid`}</small>
            </div>
          ) : (
            <>
              {g.planes.length > 0 ? (
                <ul className="planes">{g.planes.map((p) => <li key={p.name}><b>{p.name}</b> ({p.cells.join("-")}) complete: {p.text}.</li>)}</ul>
              ) : <p>No complete line yet, which means your strengths are spread out: each number you carry is a separate gift to develop.</p>}
              <p className="muted">Missing: {[1, 2, 3, 4, 5, 6, 7, 8, 9].filter((x) => !g.counts[x]).join(", ") || "none, a rare complete grid"}. Missing numbers are not flaws, just qualities you build through experience.</p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
