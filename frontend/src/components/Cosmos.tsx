import { useEffect, useRef } from "react";

const reduced = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/** Full-screen animated starfield: twinkling, slowly drifting stars, mouse parallax and the odd shooting star. */
export function Starfield() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current!;
    const ctx = c.getContext("2d")!;
    let w = 0, h = 0, raf = 0, mx = 0, my = 0;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    type Star = { x: number; y: number; z: number; r: number; p: number; hue: number };
    let stars: Star[] = [];
    let shooter: { x: number; y: number; vx: number; vy: number; life: number } | null = null;
    const resize = () => {
      w = c.width = innerWidth * dpr; h = c.height = innerHeight * dpr;
      c.style.width = `${innerWidth}px`; c.style.height = `${innerHeight}px`;
      const n = Math.round((innerWidth * innerHeight) / 4200);
      stars = Array.from({ length: n }, () => ({
        x: Math.random() * w, y: Math.random() * h, z: Math.random() * 0.9 + 0.1,
        r: (Math.random() * 1.2 + 0.3) * dpr, p: Math.random() * Math.PI * 2, hue: [220, 260, 45, 190][Math.floor(Math.random() * 4)],
      }));
    };
    const move = (e: PointerEvent) => { mx = e.clientX / innerWidth - 0.5; my = e.clientY / innerHeight - 0.5; };
    const still = reduced();
    let t = 0;
    const frame = () => {
      t += 1;
      ctx.clearRect(0, 0, w, h);
      for (const s of stars) {
        if (!still) { s.y -= s.z * 0.06 * dpr; if (s.y < 0) s.y = h; }
        const tw = still ? 0.8 : 0.55 + 0.45 * Math.sin(t * 0.02 * s.z + s.p);
        const x = s.x + mx * 30 * s.z * dpr, y = s.y + my * 30 * s.z * dpr;
        ctx.beginPath();
        ctx.fillStyle = `hsla(${s.hue}, 90%, 85%, ${tw * s.z})`;
        ctx.arc(x, y, s.r * (0.6 + s.z * 0.6), 0, Math.PI * 2);
        ctx.fill();
      }
      if (!still) {
        if (!shooter && Math.random() < 0.004) {
          shooter = { x: Math.random() * w * 0.7, y: Math.random() * h * 0.3, vx: (6 + Math.random() * 6) * dpr, vy: (2 + Math.random() * 3) * dpr, life: 1 };
        }
        if (shooter) {
          const g = ctx.createLinearGradient(shooter.x, shooter.y, shooter.x - shooter.vx * 14, shooter.y - shooter.vy * 14);
          g.addColorStop(0, `rgba(255,255,255,${shooter.life})`); g.addColorStop(1, "rgba(160,140,255,0)");
          ctx.strokeStyle = g; ctx.lineWidth = 1.6 * dpr; ctx.beginPath();
          ctx.moveTo(shooter.x, shooter.y); ctx.lineTo(shooter.x - shooter.vx * 14, shooter.y - shooter.vy * 14); ctx.stroke();
          shooter.x += shooter.vx; shooter.y += shooter.vy; shooter.life -= 0.015;
          if (shooter.life <= 0 || shooter.x > w || shooter.y > h) shooter = null;
        }
        raf = requestAnimationFrame(frame);
      }
    };
    resize(); frame();
    addEventListener("resize", resize); addEventListener("pointermove", move);
    const vis = () => { cancelAnimationFrame(raf); if (!document.hidden && !still) raf = requestAnimationFrame(frame); };
    document.addEventListener("visibilitychange", vis);
    return () => { cancelAnimationFrame(raf); removeEventListener("resize", resize); removeEventListener("pointermove", move); document.removeEventListener("visibilitychange", vis); };
  }, []);
  return (
    <div className="cosmos" aria-hidden="true">
      <div className="aurora a1" /><div className="aurora a2" /><div className="aurora a3" />
      <canvas ref={ref} />
      <div className="grain" />
    </div>
  );
}

// U+FE0E asks for the plain text glyph instead of the colour emoji.
const GLYPHS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"].map((g) => g + "\uFE0E");
const Spin = ({ dur, reverse = false }: { dur: number; reverse?: boolean }) =>
  reduced() ? null : <animateTransform attributeName="transform" type="rotate" from={`${reverse ? 360 : 0} 0 0`} to={`${reverse ? 0 : 360} 0 0`} dur={`${dur}s`} repeatCount="indefinite" />;
const PLANETS = [
  { r: 62, d: 9, s: 14, c: "#ffd27a" }, { r: 84, d: 6, s: 22, c: "#9ad7ff" },
  { r: 104, d: 7, s: 34, c: "#ff8f6b" }, { r: 124, d: 5, s: 50, c: "#c6a8ff" },
];

/** Slowly turning zodiac wheel with orbiting grahas, used in the hero. */
export function ZodiacWheel({ size = 300 }: { size?: number }) {
  return (
    <svg className="wheel" viewBox="-150 -150 300 300" width={size} height={size} aria-hidden="true">
      <defs>
        <radialGradient id="core"><stop offset="0" stopColor="#fff6d8" /><stop offset=".35" stopColor="#ffb347" /><stop offset="1" stopColor="#ff7a18" stopOpacity="0" /></radialGradient>
        <linearGradient id="ring" x1="0" x2="1"><stop offset="0" stopColor="#7c5cff" /><stop offset=".5" stopColor="#22d3ee" /><stop offset="1" stopColor="#f472b6" /></linearGradient>
      </defs>
      <g>
        <Spin dur={120} />
        <circle r="142" fill="none" stroke="url(#ring)" strokeWidth="1.2" opacity=".8" />
        <circle r="118" fill="none" stroke="url(#ring)" strokeWidth=".6" opacity=".45" strokeDasharray="2 6" />
        {GLYPHS.map((g, i) => {
          const a = (i * 30 - 90) * (Math.PI / 180);
          return (
            <g key={g}>
              <line x1={Math.cos(a + Math.PI / 12) * 118} y1={Math.sin(a + Math.PI / 12) * 118} x2={Math.cos(a + Math.PI / 12) * 142} y2={Math.sin(a + Math.PI / 12) * 142} stroke="#8b7dff" strokeOpacity=".5" />
              <text x={Math.cos(a) * 130} y={Math.sin(a) * 130 + 5} textAnchor="middle" className="glyph">{g}</text>
            </g>
          );
        })}
      </g>
      {PLANETS.map((p, i) => (
        <g key={i}>
          <Spin dur={p.s} reverse={i % 2 === 1} />
          <circle r={p.r} fill="none" stroke="#ffffff" strokeOpacity=".07" />
          <circle cx={p.r} r={p.d / 2} fill={p.c} className="planet" style={{ filter: `drop-shadow(0 0 6px ${p.c})` }} />
        </g>
      ))}
      <circle r="34" fill="url(#core)">
        {!reduced() && <animate attributeName="r" values="30;38;30" dur="4s" repeatCount="indefinite" />}
      </circle>
    </svg>
  );
}

/** Loader: three grahas orbiting a pulsing core. */
export function OrbitLoader({ label }: { label: string }) {
  return (
    <div className="orbit-loader" role="status">
      <div className="ol"><i /><i /><i /><b /></div>
      <span>{label}</span>
    </div>
  );
}

/** Rotating tagline with a typing caret. */
export function Rotator({ items }: { items: string[] }) {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (reduced()) { ref.current!.textContent = items[0]; return; }
    let i = 0, n = 0, dir = 1, timer = 0;
    const tick = () => {
      const word = items[i];
      n += dir;
      ref.current!.textContent = word.slice(0, n);
      if (dir === 1 && n === word.length) { dir = -1; timer = window.setTimeout(tick, 1800); return; }
      if (dir === -1 && n === 0) { dir = 1; i = (i + 1) % items.length; }
      timer = window.setTimeout(tick, dir === 1 ? 55 : 25);
    };
    tick();
    return () => clearTimeout(timer);
  }, [items]);
  return <span className="rotator"><span ref={ref} /><i className="caret" /></span>;
}

/** Adds .in to elements with .reveal as they scroll into view (staggered fade-up). */
export function useReveal(dep: unknown) {
  useEffect(() => {
    const els = Array.from(document.querySelectorAll<HTMLElement>(".reveal:not(.in)"));
    if (!("IntersectionObserver" in window) || reduced()) { els.forEach((e) => e.classList.add("in")); return; }
    const io = new IntersectionObserver((entries) => entries.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
    }), { rootMargin: "0px 0px -6% 0px" });
    els.forEach((e, i) => { e.style.transitionDelay = `${Math.min(i, 6) * 60}ms`; io.observe(e); });
    return () => io.disconnect();
  }, [dep]);
}

/** Pointer-following glow on cards and buttons (sets --mx/--my). */
export function useSpotlight() {
  useEffect(() => {
    const on = (e: PointerEvent) => {
      const el = (e.target as HTMLElement)?.closest?.<HTMLElement>(".card, button, .kpi");
      if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty("--mx", `${e.clientX - r.left}px`);
      el.style.setProperty("--my", `${e.clientY - r.top}px`);
    };
    addEventListener("pointermove", on, { passive: true });
    return () => removeEventListener("pointermove", on);
  }, []);
}
