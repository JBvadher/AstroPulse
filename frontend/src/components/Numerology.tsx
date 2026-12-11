import { useState } from "react";
import { NUMBER_INFO, PERSONAL_YEAR, numerology } from "../lib/numerology";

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
        </div>
      )}
    </div>
  );
}
