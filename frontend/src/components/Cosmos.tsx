import { ReactNode, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

const reduced = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/**
 * Full-screen galaxy: a slowly turning Milky Way band with nebulae and dust lanes, thousands of
 * twinkling stars in three parallax layers, drifting cosmic dust and frequent shooting stars.
 */
export function Starfield() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current!;
    const ctx = c.getContext("2d")!;
    let w = 0, h = 0, raf = 0, mx = 0, my = 0, tx = 0, ty = 0, diag = 0;
    const touch = !!window.matchMedia?.("(pointer: coarse)").matches;
    // Full device resolution keeps stars pin-sharp on phones; star counts are lower there to compensate.
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    type Star = { x: number; y: number; z: number; r: number; p: number; hue: number; sat: number; bright: boolean };
    type Shooter = { x: number; y: number; vx: number; vy: number; life: number; len: number };
    type Dust = { x: number; y: number; vx: number; vy: number; r: number; hue: number; p: number };
    let stars: Star[] = [], dust: Dust[] = [], shooters: Shooter[] = [];
    let galaxy: HTMLCanvasElement | null = null;
    const paintGalaxy = () => {
      diag = Math.ceil(Math.hypot(w, h));
      galaxy = document.createElement("canvas");
      galaxy.width = galaxy.height = diag;
      const g = galaxy.getContext("2d")!;
      const cx = diag / 2, cy = diag / 2, ang = -0.48, ca = Math.cos(ang), sa = Math.sin(ang);
      const band = diag * 0.075;
      const gauss = () => (Math.random() + Math.random() + Math.random() + Math.random() - 2) / 2;
      const at = (t: number, off: number) => [cx + ca * t - sa * off, cy + sa * t + ca * off];
      g.globalCompositeOperation = "lighter";
      // Diffuse glow and nebulae along the band
      for (let i = 0; i < 70; i++) {
        const t = (Math.random() - 0.5) * diag, [x, y] = at(t, gauss() * band * 1.2);
        const r = band * (0.6 + Math.random() * 1.8);
        const hue = [265, 220, 300, 195, 30][Math.floor(Math.random() * 5)];
        const grd = g.createRadialGradient(x, y, 0, x, y, r);
        grd.addColorStop(0, `hsla(${hue}, 80%, 62%, ${0.05 + Math.random() * 0.06})`);
        grd.addColorStop(1, "hsla(0,0%,0%,0)");
        g.fillStyle = grd; g.fillRect(x - r, y - r, r * 2, r * 2);
      }
      // Galactic core glow
      const [kx, ky] = at(diag * 0.12, 0);
      const core = g.createRadialGradient(kx, ky, 0, kx, ky, band * 3.2);
      core.addColorStop(0, "rgba(255,226,180,.20)"); core.addColorStop(0.4, "rgba(255,170,120,.07)"); core.addColorStop(1, "rgba(0,0,0,0)");
      g.fillStyle = core; g.fillRect(kx - band * 4, ky - band * 4, band * 8, band * 8);
      // Unresolved star clouds: thousands of faint points concentrated on the band
      const n = Math.round(diag * (touch ? 3.5 : 9));
      for (let i = 0; i < n; i++) {
        const t = (Math.random() - 0.5) * diag, off = gauss() * band * (Math.random() < 0.15 ? 3 : 1);
        const [x, y] = at(t, off);
        const a = 0.15 + Math.random() * 0.5, warm = Math.random() < 0.35;
        g.fillStyle = warm ? `rgba(255,225,190,${a})` : `rgba(205,215,255,${a})`;
        const s = Math.random() < 0.97 ? dpr * 0.7 : dpr * 1.4;
        g.fillRect(x, y, s, s);
      }
      // Dark dust lanes through the middle of the band
      g.globalCompositeOperation = "destination-out";
      for (let i = 0; i < 46; i++) {
        const t = (Math.random() - 0.5) * diag, [x, y] = at(t, gauss() * band * 0.35);
        const r = band * (0.25 + Math.random() * 0.6);
        const grd = g.createRadialGradient(x, y, 0, x, y, r);
        grd.addColorStop(0, "rgba(0,0,0,.45)"); grd.addColorStop(1, "rgba(0,0,0,0)");
        g.fillStyle = grd; g.fillRect(x - r, y - r, r * 2, r * 2);
      }
    };
    // Phones resize the viewport whenever the address bar shows or hides. Size the canvas to the
    // largest height up front and only rebuild when the width really changes, so the sky never jumps.
    let builtW = 0;
    const resize = () => {
      const vw = innerWidth, vh = touch ? Math.max(innerHeight, screen.height || 0) : innerHeight;
      if (touch && Math.abs(vw - builtW) < 2 && stars.length) return;
      builtW = vw;
      w = c.width = Math.round(vw * dpr); h = c.height = Math.round(vh * dpr);
      c.style.width = `${vw}px`; c.style.height = `${vh}px`;
      const n = Math.min(touch ? 1400 : 4200, Math.round((vw * vh) / (touch ? 600 : 650)));
      stars = Array.from({ length: n }, () => {
        const z = Math.pow(Math.random(), 2.2) * 0.95 + 0.05;
        return {
          x: Math.random() * w, y: Math.random() * h, z, r: (Math.random() * 0.9 + 0.35) * dpr * (0.5 + z),
          p: Math.random() * Math.PI * 2, hue: [220, 210, 260, 45, 30, 190][Math.floor(Math.random() * 6)], sat: 40 + Math.random() * 60,
          bright: Math.random() < 0.012,
        };
      });
      dust = Array.from({ length: touch ? 12 : 26 }, () => ({
        x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - 0.5) * 0.18 * dpr, vy: (Math.random() - 0.5) * 0.12 * dpr,
        r: (30 + Math.random() * 90) * dpr, hue: [265, 200, 320][Math.floor(Math.random() * 3)], p: Math.random() * 6,
      }));
      paintGalaxy();
    };
    const move = (e: PointerEvent) => { if (e.pointerType === "mouse") { tx = e.clientX / innerWidth - 0.5; ty = e.clientY / innerHeight - 0.5; } };
    // Phones: the sky leans with the device (gyroscope), like looking through a window.
    const tilt = (e: DeviceOrientationEvent) => {
      if (e.gamma == null || e.beta == null) return;
      tx = Math.max(-1, Math.min(1, e.gamma / 35)) * 0.6;
      ty = Math.max(-1, Math.min(1, (e.beta - 45) / 35)) * 0.6;
    };
    const askMotion = () => {
      const D = window.DeviceOrientationEvent as unknown as { requestPermission?: () => Promise<string> };
      D?.requestPermission?.().catch(() => undefined);
      removeEventListener("touchend", askMotion);
    };
    if (touch) { addEventListener("deviceorientation", tilt); addEventListener("touchend", askMotion); }
    const still = reduced();
    let t = 0;
    const frame = () => {
      t += 1;
      mx += (tx - mx) * 0.06; my += (ty - my) * 0.06;
      ctx.clearRect(0, 0, w, h);
      if (galaxy) {
        ctx.save();
        ctx.translate(w / 2 + mx * 36 * dpr, h / 2 + my * 36 * dpr);
        ctx.rotate(still ? 0 : t * 0.00011);
        if (!still) { const k = 1.04 + 0.04 * Math.sin(t * 0.002); ctx.scale(k, k); }
        ctx.globalAlpha = 0.95;
        ctx.drawImage(galaxy, -diag / 2, -diag / 2);
        ctx.restore();
      }
      // Drifting nebula dust
      ctx.globalCompositeOperation = "lighter";
      for (const d of dust) {
        if (!still) { d.x += d.vx; d.y += d.vy; if (d.x < -d.r) d.x = w + d.r; if (d.x > w + d.r) d.x = -d.r; if (d.y < -d.r) d.y = h + d.r; if (d.y > h + d.r) d.y = -d.r; }
        const a = 0.025 + 0.02 * Math.sin(t * 0.01 + d.p);
        const grd = ctx.createRadialGradient(d.x, d.y, 0, d.x, d.y, d.r);
        grd.addColorStop(0, `hsla(${d.hue}, 80%, 65%, ${a})`); grd.addColorStop(1, "hsla(0,0%,0%,0)");
        ctx.fillStyle = grd; ctx.fillRect(d.x - d.r, d.y - d.r, d.r * 2, d.r * 2);
      }
      ctx.globalCompositeOperation = "source-over";
      for (const s of stars) {
        if (!still) { s.x -= s.z * 0.14 * dpr; s.y += s.z * 0.03 * dpr; if (s.x < 0) s.x = w; if (s.y > h) s.y = 0; }
        const tw = still ? 0.8 : 0.5 + 0.5 * Math.sin(t * 0.03 * (0.3 + s.z) + s.p);
        const x = s.x + mx * 70 * s.z * dpr, y = s.y + my * 70 * s.z * dpr;
        const a = tw * (0.35 + s.z * 0.65);
        ctx.fillStyle = `hsla(${s.hue}, ${s.sat}%, 88%, ${a})`;
        if (s.r < 1.3 * dpr && !s.bright) { const z = Math.max(1, Math.round(s.r)); ctx.fillRect(Math.round(x), Math.round(y), z, z); continue; }
        ctx.beginPath(); ctx.arc(x, y, s.r, 0, Math.PI * 2); ctx.fill();
        if (s.bright) {
          const L = s.r * (5 + 4 * tw);
          ctx.strokeStyle = `hsla(${s.hue}, 90%, 90%, ${a * 0.55})`; ctx.lineWidth = 0.6 * dpr;
          ctx.beginPath(); ctx.moveTo(x - L, y); ctx.lineTo(x + L, y); ctx.moveTo(x, y - L); ctx.lineTo(x, y + L); ctx.stroke();
          const grd = ctx.createRadialGradient(x, y, 0, x, y, s.r * 5);
          grd.addColorStop(0, `hsla(${s.hue}, 90%, 85%, ${a * 0.35})`); grd.addColorStop(1, "hsla(0,0%,0%,0)");
          ctx.fillStyle = grd; ctx.fillRect(x - s.r * 5, y - s.r * 5, s.r * 10, s.r * 10);
        }
      }
      if (!still) {
        if (shooters.length < 3 && Math.random() < 0.012) {
          const dir = Math.random() < 0.7 ? 1 : -1;
          shooters.push({ x: dir > 0 ? Math.random() * w * 0.6 : w * (0.4 + Math.random() * 0.6), y: Math.random() * h * 0.45,
            vx: dir * (7 + Math.random() * 8) * dpr, vy: (2 + Math.random() * 4) * dpr, life: 1, len: 10 + Math.random() * 12 });
        }
        shooters = shooters.filter((sh) => {
          const tx = sh.x - sh.vx * sh.len, ty = sh.y - sh.vy * sh.len;
          const g = ctx.createLinearGradient(sh.x, sh.y, tx, ty);
          g.addColorStop(0, `rgba(255,255,255,${sh.life})`); g.addColorStop(0.3, `rgba(190,170,255,${sh.life * 0.5})`); g.addColorStop(1, "rgba(160,140,255,0)");
          ctx.strokeStyle = g; ctx.lineWidth = 1.6 * dpr; ctx.beginPath(); ctx.moveTo(sh.x, sh.y); ctx.lineTo(tx, ty); ctx.stroke();
          ctx.fillStyle = `rgba(255,255,255,${sh.life})`; ctx.beginPath(); ctx.arc(sh.x, sh.y, 1.4 * dpr, 0, Math.PI * 2); ctx.fill();
          sh.x += sh.vx; sh.y += sh.vy; sh.life -= 0.013;
          return sh.life > 0 && sh.x > -50 && sh.x < w + 50 && sh.y < h + 50;
        });
        raf = requestAnimationFrame(frame);
      }
    };
    resize(); frame();
    let rt = 0;
    const onResize = () => { clearTimeout(rt); rt = window.setTimeout(resize, 200); };
    addEventListener("resize", onResize); addEventListener("pointermove", move);
    const vis = () => { cancelAnimationFrame(raf); if (!document.hidden && !still) raf = requestAnimationFrame(frame); };
    document.addEventListener("visibilitychange", vis);
    return () => {
      cancelAnimationFrame(raf); clearTimeout(rt); removeEventListener("resize", onResize); removeEventListener("pointermove", move);
      removeEventListener("deviceorientation", tilt); removeEventListener("touchend", askMotion); document.removeEventListener("visibilitychange", vis);
    };
  }, []);
  return (
    <div className="cosmos" aria-hidden="true">
      <div className="aurora a1" /><div className="aurora a2" /><div className="aurora a3" />
      <canvas ref={ref} />
      <div className="planet-bg" />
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

/**
 * Plays the fade-up on every `.reveal` element each time it scrolls into view, in either direction.
 * State lives in a data attribute (not a class) so React re-renders never wipe it. New elements are
 * picked up automatically through a MutationObserver.
 */
export function useRevealAll() {
  useEffect(() => {
    const still = reduced();
    const show = (el: Element, on: boolean) => { const h = el as HTMLElement; if (on) h.dataset.shown = ""; else delete h.dataset.shown; };
    if (!("IntersectionObserver" in window) || still) {
      const all = () => document.querySelectorAll(".reveal, .anim").forEach((e) => show(e, true));
      all();
      const mo = new MutationObserver(all);
      mo.observe(document.body, { childList: true, subtree: true });
      return () => mo.disconnect();
    }
    const io = new IntersectionObserver((entries) => entries.forEach((en) => show(en.target, en.isIntersecting)), { rootMargin: "0px 0px -6% 0px" });
    const watch = (root: ParentNode) => root.querySelectorAll(".reveal, .anim").forEach((e) => io.observe(e));
    watch(document);
    const mo = new MutationObserver((muts) => muts.forEach((m) => m.addedNodes.forEach((n) => {
      if (!(n instanceof HTMLElement)) return;
      if (n.classList.contains("reveal") || n.classList.contains("anim")) io.observe(n);
      watch(n);
    })));
    mo.observe(document.body, { childList: true, subtree: true });
    return () => { io.disconnect(); mo.disconnect(); };
  }, []);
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

/** Accessible popup: Esc and backdrop close it, page scroll is locked while open, focus moves inside. */
export function Modal({ open, onClose, label, children }: { open: boolean; onClose: () => void; label: string; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") close.current(); };
    addEventListener("keydown", key);
    setTimeout(() => box.current?.querySelector<HTMLElement>("input, select, button")?.focus(), 60);
    return () => { document.body.style.overflow = prev; removeEventListener("keydown", key); };
  }, [open]);
  if (!open) return null;
  // Rendered into <body>, outside <main>: inside it the modal shared main's stacking layer, so the page footer (which
  // comes after main) painted its links over the bottom of the form.
  return createPortal(
    <div className="modal-back" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={label} ref={box}>
        <button className="modal-x" onClick={onClose} aria-label="Close">×</button>
        {children}
      </div>
    </div>,
    document.body,
  );
}

/** Slowly cycling "did you know" line of real astronomy and Jyotish facts. */
export function FactTicker({ items }: { items: string[] }) {
  const [i, setI] = useState(() => Math.floor(Math.random() * items.length));
  useEffect(() => {
    if (reduced()) return;
    const t = setInterval(() => setI((x) => (x + 1) % items.length), 7000);
    return () => clearInterval(t);
  }, [items]);
  // Every fact sits in the same grid cell and only one is visible, so the box is always as tall as the longest fact
  // and the page below never jumps when the fact changes (on phones that read as the text moving while you read).
  return (
    <div className="fact">
      <span className="fact-tag">Did you know</span>
      <span className="fact-stack" aria-live="polite">
        {items.map((t, j) => <span key={j} className={`fact-text ${j === i ? "on" : ""}`} aria-hidden={j !== i}>{t}</span>)}
      </span>
    </div>
  );
}
