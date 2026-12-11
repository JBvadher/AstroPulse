/**
 * Live 3D solar system. Planet positions come from JPL's Keplerian elements (Standish, valid 1800–2050),
 * so where you see a planet is where it really is today, viewed from above the ecliptic.
 * Distances and sizes are compressed (planets would be invisible dots at true scale), but the
 * relative speeds, eccentric orbit shapes and inclinations are real. The zodiac ring is sidereal (Lahiri).
 */
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { ZodiacWheel } from "./Cosmos";

const D2R = Math.PI / 180;
type El = [number, number, number, number, number, number];
interface Body { name: string; vedic: string; el: El; rate: El; km: number; color: string; tex: TexKind; rings?: boolean; tilt: number; dayHours: number }
type TexKind = "rock" | "venus" | "earth" | "mars" | "jupiter" | "saturn";

// a (AU), e, I, L, long. perihelion, long. node (deg) at J2000, and rates per Julian century.
const BODIES: Body[] = [
  { name: "Mercury", vedic: "Budha", el: [0.38709927, 0.20563593, 7.00497902, 252.2503235, 77.45779628, 48.33076593], rate: [0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081], km: 2440, color: "#b7aea3", tex: "rock", tilt: 0.03, dayHours: 1407.5 },
  { name: "Venus", vedic: "Shukra", el: [0.72333566, 0.00677672, 3.39467605, 181.9790995, 131.60246718, 76.67984255], rate: [0.0000039, -0.00004107, -0.0007889, 58517.81538729, 0.00268329, -0.27769418], km: 6052, color: "#f3d9a4", tex: "venus", tilt: 177.4, dayHours: -5832.5 },
  { name: "Earth", vedic: "Prithvi", el: [1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0], rate: [0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0], km: 6371, color: "#5fa8ff", tex: "earth", tilt: 23.44, dayHours: 23.93 },
  { name: "Mars", vedic: "Mangal", el: [1.52371034, 0.0933941, 1.84969142, -4.55343205, -23.94362959, 49.55953891], rate: [0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343], km: 3390, color: "#e2724a", tex: "mars", tilt: 25.19, dayHours: 24.62 },
  { name: "Jupiter", vedic: "Guru", el: [5.202887, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909], rate: [-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106], km: 69911, color: "#e0b98c", tex: "jupiter", tilt: 3.13, dayHours: 9.93 },
  { name: "Saturn", vedic: "Shani", el: [9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448], rate: [-0.0012506, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794], km: 58232, color: "#e8d3a0", tex: "saturn", rings: true, tilt: 26.73, dayHours: 10.66 },
];

const julian = (ms: number) => ms / 86400000 + 2440587.5;

function kepler(M: number, e: number) {
  let E = M + e * Math.sin(M);
  for (let i = 0; i < 8; i++) E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
  return E;
}

/** Heliocentric ecliptic (J2000) position in AU. */
function helio(b: Body, ms: number, Eoverride?: number): THREE.Vector3 {
  const T = (julian(ms) - 2451545) / 36525;
  const [a, e, I, L, wbar, O] = b.el.map((v, i) => v + b.rate[i] * T);
  const w = (wbar - O) * D2R, Om = O * D2R, inc = I * D2R;
  let M = ((L - wbar) % 360) * D2R;
  if (M > Math.PI) M -= 2 * Math.PI;
  const E = Eoverride ?? kepler(M, e);
  const xp = a * (Math.cos(E) - e), yp = a * Math.sqrt(1 - e * e) * Math.sin(E);
  const cw = Math.cos(w), sw = Math.sin(w), cO = Math.cos(Om), sO = Math.sin(Om), ci = Math.cos(inc), si = Math.sin(inc);
  const x = (cw * cO - sw * sO * ci) * xp + (-sw * cO - cw * sO * ci) * yp;
  const y = (cw * sO + sw * cO * ci) * xp + (-sw * sO + cw * cO * ci) * yp;
  const z = sw * si * xp + cw * si * yp;
  return new THREE.Vector3(x, y, z);
}

/** AU → scene units: keep direction, compress radius so Mercury and Saturn both fit. Ecliptic z becomes scene y. */
function toScene(v: THREE.Vector3) {
  const r = v.length() || 1e-9;
  const k = (9 * Math.sqrt(r) + 3) / r;
  return new THREE.Vector3(v.x * k, v.z * k * 2.2, -v.y * k);
}
const sizeOf = (km: number) => 0.55 * Math.pow(km / 6371, 0.45);

function rand(seed: number) { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }

function planetTexture(kind: TexKind, base: string) {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 256;
  const g = c.getContext("2d")!;
  const r = rand(kind.length * 9973 + base.length);
  g.fillStyle = base; g.fillRect(0, 0, 512, 256);
  if (kind === "jupiter" || kind === "saturn") {
    const bands = kind === "jupiter" ? ["#c99b6d", "#f1dcc0", "#b9835a", "#efe3cf", "#a8714c", "#f5e7d0", "#d4a77c"] : ["#e9d6a8", "#d8bd86", "#f2e4bf", "#cdb27a", "#efdcb0"];
    let y = 0;
    while (y < 256) { const h = 6 + r() * 22; g.fillStyle = bands[Math.floor(r() * bands.length)]; g.globalAlpha = 0.85; g.fillRect(0, y, 512, h); y += h; }
    g.globalAlpha = 1;
    if (kind === "jupiter") { g.fillStyle = "#c0603e"; g.beginPath(); g.ellipse(330, 160, 30, 14, 0, 0, Math.PI * 2); g.fill(); }
  } else {
    const spots = kind === "earth" ? ["#2f7d4a", "#3f8f53", "#c9b37e", "#ffffff"] : kind === "mars" ? ["#9c3f22", "#c8603a", "#7a2e18", "#f0e6e0"] : kind === "venus" ? ["#f7e7c0", "#e6c88e", "#fff3d6"] : ["#8d867f", "#a39b92", "#6f6962", "#c2bab0"];
    for (let i = 0; i < (kind === "earth" ? 70 : 220); i++) {
      g.fillStyle = spots[Math.floor(r() * spots.length)]; g.globalAlpha = kind === "venus" ? 0.25 : 0.55;
      g.beginPath(); g.ellipse(r() * 512, 30 + r() * 196, 4 + r() * (kind === "earth" ? 46 : 18), 3 + r() * (kind === "earth" ? 26 : 12), r() * 3, 0, Math.PI * 2); g.fill();
    }
    if (kind === "earth" || kind === "mars") { g.globalAlpha = 0.9; g.fillStyle = "#f4f8ff"; g.fillRect(0, 0, 512, 12); g.fillRect(0, 244, 512, 12); }
    g.globalAlpha = 1;
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function textSprite(text: string, color: string, size = 1, font = "600 44px Inter, system-ui, sans-serif") {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 96;
  const g = c.getContext("2d")!;
  g.font = font; g.textAlign = "center"; g.textBaseline = "middle";
  g.shadowColor = "rgba(0,0,0,.9)"; g.shadowBlur = 10;
  g.fillStyle = color; g.fillText(text, 128, 48);
  const tex = new THREE.CanvasTexture(c);
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  s.scale.set(2.8 * size, 1.05 * size, 1);
  return s;
}

function glowTexture(inner: string, outer: string) {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d")!;
  const grd = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  grd.addColorStop(0, inner); grd.addColorStop(0.25, outer); grd.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = grd; g.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(c);
}

const SPEEDS = [
  { label: "Live", days: 1 / 86400 },
  { label: "1 day/s", days: 1 },
  { label: "1 week/s", days: 7 },
  { label: "1 month/s", days: 30.44 },
];
const GLYPHS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"].map((g) => g + "︎");
const RASHI = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"];

export default function SolarSystem3D() {
  const host = useRef<HTMLDivElement>(null);
  const [speed, setSpeed] = useState(2);
  const [stamp, setStamp] = useState(() => new Date());
  const state = useRef({ speed: 2, simMs: Date.now(), reset: false });
  state.current.speed = speed;
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const el = host.current!;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    } catch {
      setFailed(true);
      return;
    }
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    renderer.setClearColor(0x000000, 0);
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 500);
    camera.position.set(0, 34, 52);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true; controls.enableZoom = false; controls.enablePan = false;
    controls.autoRotate = !reduced; controls.autoRotateSpeed = 0.25;
    controls.minPolarAngle = 0.15; controls.maxPolarAngle = 1.45;

    scene.add(new THREE.AmbientLight(0x2a2850, 1.3));
    const sunLight = new THREE.PointLight(0xfff1d6, 900, 0, 1.6);
    scene.add(sunLight);

    // Sun
    const sunTex = planetTexture("venus", "#ffb347");
    const sun = new THREE.Mesh(new THREE.SphereGeometry(2.6, 48, 48), new THREE.MeshBasicMaterial({ map: sunTex, color: 0xffd27a }));
    scene.add(sun);
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture("rgba(255,240,200,1)", "rgba(255,150,40,.55)"), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    glow.scale.set(15, 15, 1); scene.add(glow);
    const corona = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture("rgba(255,180,90,.5)", "rgba(244,114,182,.12)"), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    corona.scale.set(30, 30, 1); scene.add(corona);

    // Sidereal zodiac ring (Lahiri ayanamsa ≈ 24.2° in the 2020s, drifting ~50″ a year)
    const ayan = 23.853 + (new Date().getUTCFullYear() - 2000) * 0.01397;
    const R = 38;
    const ring = new THREE.Group();
    const ringMat = new THREE.LineBasicMaterial({ color: 0x8b7dff, transparent: true, opacity: 0.35 });
    const circle = (rad: number, op: number) => {
      const pts = Array.from({ length: 241 }, (_, i) => { const a = (i / 240) * Math.PI * 2; return new THREE.Vector3(Math.cos(a) * rad, 0, -Math.sin(a) * rad); });
      const m = ringMat.clone(); m.opacity = op;
      ring.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), m));
    };
    circle(R - 2, 0.35); circle(R + 2, 0.5);
    for (let i = 0; i < 12; i++) {
      const a = (ayan + i * 30) * D2R;
      ring.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(Math.cos(a) * (R - 2), 0, -Math.sin(a) * (R - 2)), new THREE.Vector3(Math.cos(a) * (R + 2), 0, -Math.sin(a) * (R + 2)),
      ]), ringMat));
      const c = (ayan + i * 30 + 15) * D2R;
      const glyph = textSprite(GLYPHS[i], "#e4dcff", 4.4, "400 64px 'Segoe UI Symbol', 'Noto Sans Symbols', sans-serif");
      glyph.position.set(Math.cos(c) * R, 0.6, -Math.sin(c) * R); ring.add(glyph);
      const nm = textSprite(RASHI[i], "rgba(255,207,107,.95)", 3);
      nm.position.set(Math.cos(c) * (R + 7), 0, -Math.sin(c) * (R + 7)); ring.add(nm);
    }
    scene.add(ring);

    // Planets with true elliptical orbits
    const now = Date.now();
    const items = BODIES.map((b) => {
      const pts = Array.from({ length: 361 }, (_, i) => toScene(helio(b, now, (i / 360) * Math.PI * 2)));
      const orbit = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),
        new THREE.LineBasicMaterial({ color: new THREE.Color(b.color), transparent: true, opacity: 0.28 }));
      scene.add(orbit);
      const r = sizeOf(b.km);
      const holder = new THREE.Group();
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(r, 40, 40), new THREE.MeshStandardMaterial({ map: planetTexture(b.tex, b.color), roughness: 0.85, metalness: 0 }));
      holder.rotation.z = b.tilt * D2R;
      holder.add(mesh);
      if (b.rings) {
        const rg = new THREE.RingGeometry(r * 1.35, r * 2.3, 96);
        const pos = rg.attributes.position as THREE.BufferAttribute;
        const uv = rg.attributes.uv as THREE.BufferAttribute;
        for (let i = 0; i < pos.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(pos, i); uv.setXY(i, (v.length() - r * 1.35) / (r * 0.95), 0.5); }
        const rc = document.createElement("canvas"); rc.width = 256; rc.height = 4;
        const g = rc.getContext("2d")!; const rr = rand(7);
        for (let x = 0; x < 256; x++) { const a = x > 150 && x < 165 ? 0.05 : 0.25 + rr() * 0.6; g.fillStyle = `rgba(232,211,160,${a})`; g.fillRect(x, 0, 1, 4); }
        const ringMesh = new THREE.Mesh(rg, new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(rc), side: THREE.DoubleSide, transparent: true, depthWrite: false }));
        ringMesh.rotation.x = -Math.PI / 2;
        holder.add(ringMesh);
      }
      if (b.name === "Earth") {
        const atm = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture("rgba(120,180,255,.7)", "rgba(80,140,255,.25)"), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
        atm.scale.set(r * 4, r * 4, 1); holder.add(atm);
      }
      const label = textSprite(b.name, "#ece9ff", 1.5);
      label.position.y = r + 1.3;
      const g = new THREE.Group(); g.add(holder); g.add(label);
      scene.add(g);
      return { b, group: g, mesh };
    });

    // Moon around Earth (simple lunar theory, good to ~1°)
    const earth = items.find((i) => i.b.name === "Earth")!;
    const moon = new THREE.Mesh(new THREE.SphereGeometry(0.2, 24, 24), new THREE.MeshStandardMaterial({ map: planetTexture("rock", "#cfcac4"), roughness: 1 }));
    scene.add(moon);
    const moonOrbit = new THREE.Line(new THREE.BufferGeometry().setFromPoints(Array.from({ length: 65 }, (_, i) => { const a = (i / 64) * Math.PI * 2; return new THREE.Vector3(Math.cos(a) * 1.3, 0, Math.sin(a) * 1.3); })),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.18 }));
    scene.add(moonOrbit);

    // Asteroid belt dust between Mars and Jupiter
    const beltN = 1400, bp = new Float32Array(beltN * 3), br = rand(42);
    for (let i = 0; i < beltN; i++) {
      const au = 2.2 + br() * 1.1, a = br() * Math.PI * 2;
      const v = toScene(new THREE.Vector3(Math.cos(a) * au, Math.sin(a) * au, (br() - 0.5) * 0.15));
      bp.set([v.x, v.y, v.z], i * 3);
    }
    const beltGeo = new THREE.BufferGeometry(); beltGeo.setAttribute("position", new THREE.BufferAttribute(bp, 3));
    const belt = new THREE.Points(beltGeo, new THREE.PointsMaterial({ color: 0xb8a98f, size: 0.09, transparent: true, opacity: 0.6, depthWrite: false }));
    scene.add(belt);

    const resize = () => {
      const w = el.clientWidth, h = el.clientHeight;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.position.setLength(w < 520 ? 92 : 74);
      camera.updateProjectionMatrix();
    };
    resize();
    const ro = new ResizeObserver(resize); ro.observe(el);

    let raf = 0, last = performance.now(), visible = true, uiTick = 0;
    const place = (ms: number, dtSim: number) => {
      for (const it of items) {
        it.group.position.copy(toScene(helio(it.b, ms)));
        // Spin each world at its real rate, capped so fast-forward doesn't become a blur.
        const turns = (dtSim * 24) / it.b.dayHours;
        it.mesh.rotation.y += Math.max(-0.08, Math.min(0.08, turns * Math.PI * 2)) || 0.002;
      }
      const d = julian(ms) - 2451545;
      const L = 218.316 + 13.176396 * d, M = (134.963 + 13.064993 * d) * D2R;
      const lam = (L + 6.289 * Math.sin(M)) * D2R;
      const ep = earth.group.position;
      moon.position.set(ep.x + Math.cos(lam) * 1.3, ep.y, ep.z - Math.sin(lam) * 1.3);
      moonOrbit.position.copy(ep);
    };
    const frame = (t: number) => {
      const dt = Math.min(0.1, (t - last) / 1000); last = t;
      const st = state.current;
      if (st.reset) { st.simMs = Date.now(); st.reset = false; }
      const dtSim = reduced ? 0 : dt * SPEEDS[st.speed].days;
      st.simMs += dtSim * 86400000;
      place(st.simMs, dtSim);
      sun.rotation.y += dt * 0.05;
      belt.rotation.y += dt * 0.004;
      controls.update();
      renderer.render(scene, camera);
      if (++uiTick % 15 === 0) setStamp(new Date(st.simMs));
      if (visible && !reduced) raf = requestAnimationFrame(frame);
    };
    place(state.current.simMs, 0);
    renderer.render(scene, camera);
    raf = requestAnimationFrame(frame);
    const io = new IntersectionObserver(([e]) => {
      const was = visible; visible = e.isIntersecting && !document.hidden;
      if (visible && !was && !reduced) { last = performance.now(); raf = requestAnimationFrame(frame); }
    });
    io.observe(el);
    const vis = () => { const was = visible; visible = !document.hidden; if (visible && !was && !reduced) { last = performance.now(); raf = requestAnimationFrame(frame); } };
    document.addEventListener("visibilitychange", vis);
    return () => {
      cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); document.removeEventListener("visibilitychange", vis);
      controls.dispose(); renderer.dispose();
      scene.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose?.(); const mat = m.material as THREE.Material | undefined; mat?.dispose?.(); });
      renderer.domElement.remove();
    };
  }, []);

  if (failed) return <ZodiacWheel size={320} />;
  const live = Math.abs(stamp.getTime() - Date.now()) < 120000;
  return (
    <div className="solar">
      <div className="solar-canvas" ref={host} />
      <div className="solar-ui">
        <div className="solar-date">
          <span className={live ? "live-dot" : "sim-dot"}>{live ? "Live sky" : "Simulated"}</span>
          {stamp.toLocaleDateString(undefined, { dateStyle: "medium" })}
          {!live && <button className="link" onClick={() => { state.current.reset = true; setSpeed(0); }}>Back to now</button>}
        </div>
        <div className="seg small">
          {SPEEDS.map((s, i) => <button key={s.label} className={i === speed ? "on" : ""} onClick={() => setSpeed(i)}>{s.label}</button>)}
        </div>
      </div>
      <p className="solar-note">Real positions from JPL orbital elements · distances and sizes compressed to fit · drag to turn</p>
    </div>
  );
}
