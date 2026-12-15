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
 * A planet speaking to the person (AP-22, D-021): one continuous talk, like sitting before a sage. Each paragraph
 * rises into view as the reader scrolls to it; with reduced motion everything is simply shown.
 */
export function EncounterCard({ e, start = false }: { e: Encounter; start?: boolean }) {
  const v = VOICES[e.planet];
  const [open, setOpen] = useState(start);
  useEffect(() => { setOpen(start); }, [e.planet, e.role, e.area, e.stage, start]);
  const body = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const root = body.current;
    if (!open || !root) return;
    const ps = Array.from(root.querySelectorAll<HTMLElement>(".enc-p"));
    const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (still || typeof IntersectionObserver === "undefined") { ps.forEach((p) => p.setAttribute("data-in", "")); return; }
    const io = new IntersectionObserver((entries) => {
      for (const en of entries) if (en.isIntersecting) { en.target.setAttribute("data-in", ""); io.unobserve(en.target); }
    }, { rootMargin: "0px 0px -12% 0px", threshold: 0.15 });
    ps.forEach((p) => io.observe(p));
    return () => io.disconnect();
  }, [open, e]);
  return (
    <div className="card planet-voice encounter" data-planet={e.planet}>
      <div className="pv-head">
        <span className="pv-glyph" aria-hidden="true">{v.glyph}</span>
        <div>
          <h3>{v.sanskrit} <small className="muted">· {e.planet}</small></h3>
          <p className="pv-now small">{v.sanskrit} {ROLE_LINE[e.role]}.</p>
        </div>
      </div>
      <p className="enc-manner">{e.manner}</p>
      {!open ? (
        <>
          <p className="enc-teaser">{e.speech[0]}</p>
          <button type="button" className="pv-play" onClick={() => setOpen(true)}>Hear {v.sanskrit}</button>
        </>
      ) : (
        <div className="enc-speech" ref={body}>
          {e.speech.map((p, i) => <p key={i} className={`enc-p${i === 0 ? " enc-first" : ""}`} style={{ transitionDelay: i < 2 ? `${i * 180}ms` : undefined }}>{p}</p>)}
          <p className="enc-p enc-sign">{v.sanskrit}</p>
          <button type="button" className="link" onClick={() => setOpen(false)}>Close</button>
        </div>
      )}
      <Collapse label="why this planet">
        {e.why.map((w) => <p key={w} className="small">{w}</p>)}
      </Collapse>
    </div>
  );
}
