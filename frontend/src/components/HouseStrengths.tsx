import { useMemo, useState } from "react";
import { Natal } from "../lib/api";
import { HouseStrength, LABEL_TEXT, houseStrengths } from "../lib/houseStrength";
import { ord } from "../lib/insights";
import { Collapse } from "./Collapse";

/** AP-12: what the birth chart offers each life area, in plain labels with the reasons one tap away. */
export function HouseStrengths({ natal }: { natal: Natal }) {
  const rows = useMemo(() => houseStrengths(natal), [natal]);
  const [open, setOpen] = useState<number | null>(null);
  const pick = rows.find((r) => r.house === open) ?? null;
  return (
    <div className="card reveal hs">
      <span className="eyebrow">Your 12 life areas</span>
      <h3>Where your chart gives you a tailwind</h3>
      <p className="muted small">Traditional indicators from your birth chart for each area of life. They show where things tend to flow and where effort counts most. They are not a score of you or a verdict on your future.</p>
      <div className="hs-grid">
        {rows.map((r) => (
          <button key={r.house} type="button" className={`hs-tile ${open === r.house ? "on" : ""}`} data-label={r.label}
            aria-pressed={open === r.house} onClick={() => setOpen(open === r.house ? null : r.house)}>
            <small>{ord(r.house)} house</small>
            <b>{r.area}</b>
            <span className="hs-label">{LABEL_TEXT[r.label]}</span>
          </button>
        ))}
      </div>
      {pick && <Detail r={pick} />}
      <Collapse label="how this is worked out">
        <ul className="small">
          <li>Houses are counted whole-sign from your rising sign (Lagna).</li>
          <li>Each area gets a point for support and one against for challenge from four traditional indicators: its Ashtakavarga bindus (30 or more supports, under 25 challenges), its lord's dignity, where its lord sits (angles and trines support, the 6th, 8th and 12th challenge), and which planets sit in it (gentle planets support; hard planets challenge, except in the growth houses 3, 6, 10 and 11).</li>
          <li>Two or more points of support read "well supported", two or more against "asks for more effort", anything else "mixed".</li>
          <li>Aspects, divisional charts and your current periods are left out on purpose. For timing, see the Now tab.</li>
        </ul>
      </Collapse>
    </div>
  );
}

function Detail({ r }: { r: HouseStrength }) {
  return (
    <div className="hs-detail" data-label={r.label}>
      <h4>{r.area} <small className="muted">· {ord(r.house)} house, {r.sign}, lord {r.lord}</small></h4>
      {r.signals.length === 0 && <p className="small">No strong indicator either way: this area follows your choices and timing more than your birth chart.</p>}
      <ul className="hs-signals">
        {r.signals.map((s) => <li key={s.text} className={s.good ? "ok" : "bad"}><span aria-hidden="true">{s.good ? "＋" : "－"}</span> {s.text.charAt(0).toUpperCase() + s.text.slice(1)}</li>)}
      </ul>
      <p className="small muted">
        {r.label === "supported" ? "Effort here tends to go further. It is still effort: support is not a promise." : r.label === "effort" ? "This area may ask for more patience and planning. Many people do their best work in exactly these areas." : "Some indicators help and some ask for care, so results follow timing and choices."}
      </p>
    </div>
  );
}
