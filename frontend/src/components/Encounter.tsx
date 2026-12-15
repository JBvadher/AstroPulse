import { useEffect, useRef, useState } from "react";
import { Encounter, Role } from "../lib/encounter";
import { VOICES } from "../lib/planetVoice";
import { Collapse } from "./Collapse";

const ROLE_LINE: Record<Role, string> = {
  main: "has walked beside you for some years",
  sub: "is with you this season",
  sadesati: "is passing close to you these years",
  guest: "came because you called",
};

/**
 * A planet encounter (AP-22, D-021), read one movement at a time like a conversation, or all at once. Recorded voices
 * come once the owner has chosen a studio voice; until then the words are on screen only (the device voice was
 * rejected as too robotic).
 */
export function EncounterCard({ e, start = false }: { e: Encounter; start?: boolean }) {
  const v = VOICES[e.planet];
  const [step, setStep] = useState(start ? 0 : -1);
  const [all, setAll] = useState(false);
  useEffect(() => { setStep(start ? 0 : -1); setAll(false); }, [e.planet, e.role, e.area, e.stage, start]);
  const last = e.movements.length - 1;
  const lastShown = useRef<HTMLElement>(null);
  // after "Continue", bring the new part into view (on a phone it opens below the fold)
  useEffect(() => { if (step > 0 && !all) lastShown.current?.scrollIntoView({ block: "start", behavior: "smooth" }); }, [step, all]);
  const shown = all ? e.movements : step >= 0 ? e.movements.slice(0, step + 1) : [];
  return (
    <div className="card planet-voice encounter" data-planet={e.planet}>
      <div className="pv-head">
        <span className="pv-glyph" aria-hidden="true">{v.glyph}</span>
        <div>
          <h3>{v.sanskrit} <small className="muted">· {e.planet}</small></h3>
          <p className="pv-now small">{v.sanskrit} {ROLE_LINE[e.role]}.</p>
        </div>
      </div>
      {step < 0 && !all ? (
        <>
          <p className="enc-teaser">{e.movements[0].text}</p>
          <div className="enc-actions">
            <button type="button" className="pv-play" onClick={() => setStep(0)}>Sit with {v.sanskrit}</button>
            <button type="button" className="link" onClick={() => setAll(true)}>Read it all</button>
          </div>
        </>
      ) : (
        <>
          <ol className="enc-steps" aria-label="Parts of this encounter">
            {e.movements.map((m, i) => (
              <li key={m.kind} className={all || i <= step ? "on" : ""} aria-current={!all && i === step ? "step" : undefined}>
                <span className="sr">{m.title}</span>
              </li>
            ))}
          </ol>
          <div className="enc-body" aria-live="polite">
            {shown.map((m, i) => (
              <section key={m.kind} ref={i === shown.length - 1 ? lastShown : undefined} className={`enc-move enc-${m.kind}`}>
                <h4>{m.title}</h4>
                {m.text.split("\n\n").map((p) => <p key={p}>{p}</p>)}
              </section>
            ))}
          </div>
          <div className="enc-actions">
            {!all && step < last && <button type="button" className="pv-play" onClick={() => setStep(step + 1)}>Continue</button>}
            {!all && step < last && <button type="button" className="link" onClick={() => setAll(true)}>Read it all</button>}
            {(all || step === last) && <button type="button" className="link" onClick={() => { setAll(false); setStep(-1); }}>Close</button>}
          </div>
        </>
      )}
      <p className="small muted enc-voice-note">A recorded voice for {v.sanskrit} is being prepared.</p>
      <Collapse label="why this planet">
        {e.why.map((w) => <p key={w} className="small">{w}</p>)}
      </Collapse>
    </div>
  );
}
