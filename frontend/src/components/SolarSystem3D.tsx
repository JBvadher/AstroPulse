/**
 * Live 3D solar system. Planet positions come from JPL's Keplerian elements (lib/ephem), so what you
 * see is where each planet really is. Distances and sizes are compressed so everything fits, but
 * orbit shapes, inclinations and relative speeds are real. The zodiac ring is sidereal (Lahiri).
 * Tap or click a planet to fly to it and read about it; get too close to the Sun and mission control steps in.
 */
import { Fragment, useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { D2R, geoLon, helio, isRetro, julian, siderealLon } from "../lib/ephem";
import { ZodiacWheel } from "./Cosmos";

type TexKind = "rock" | "venus" | "earth" | "mars" | "jupiter" | "saturn" | "sun" | "moon";
interface Body { name: string; km: number; color: string; tex: TexKind; rings?: boolean; tilt: number; dayHours: number }

const BODIES: Body[] = [
  { name: "Mercury", km: 2440, color: "#b7aea3", tex: "rock", tilt: 0.03, dayHours: 1407.5 },
  { name: "Venus", km: 6052, color: "#f3d9a4", tex: "venus", tilt: 177.4, dayHours: -5832.5 },
  { name: "Earth", km: 6371, color: "#5fa8ff", tex: "earth", tilt: 23.44, dayHours: 23.93 },
  { name: "Mars", km: 3390, color: "#e2724a", tex: "mars", tilt: 25.19, dayHours: 24.62 },
  { name: "Jupiter", km: 69911, color: "#e0b98c", tex: "jupiter", tilt: 3.13, dayHours: 9.93 },
  { name: "Saturn", km: 58232, color: "#e8d3a0", tex: "saturn", rings: true, tilt: 26.73, dayHours: 10.66 },
];

const FACTS: Record<string, { vedic: string; karaka: string; rows: [string, string][]; fun: string }> = {
  Sun: { vedic: "Surya", karaka: "soul, father, authority and vitality", rows: [["Diameter", "1,391,400 km"], ["Surface", "5,500 °C"], ["Age", "4.6 billion years"], ["Spin", "about 25 days"]], fun: "It holds 99.86% of all the mass in the solar system." },
  Mercury: { vedic: "Budha", karaka: "intellect, speech, trade and learning", rows: [["Diameter", "4,879 km"], ["Year", "88 days"], ["Day", "176 Earth days"], ["Moons", "0"], ["Temperature", "−180 to 430 °C"]], fun: "Its day is longer than its year." },
  Venus: { vedic: "Shukra", karaka: "love, beauty, art and comfort", rows: [["Diameter", "12,104 km"], ["Year", "225 days"], ["Day", "243 Earth days"], ["Moons", "0"], ["Surface", "465 °C"]], fun: "It spins backwards, so the Sun rises in the west there." },
  Earth: { vedic: "Prithvi / Bhumi", karaka: "the ground we stand on", rows: [["Diameter", "12,742 km"], ["Year", "365.25 days"], ["Day", "24 hours"], ["Moons", "1"], ["Average", "15 °C"]], fun: "You are here. Every birth chart is drawn from this point of view." },
  Moon: { vedic: "Chandra", karaka: "mind, mother, emotions and nourishment", rows: [["Diameter", "3,474 km"], ["Orbit", "27.3 days"], ["Phases", "29.5 days"], ["Distance", "384,400 km"]], fun: "It always shows us the same face, and drifts 3.8 cm further away each year." },
  Mars: { vedic: "Mangal", karaka: "courage, energy, siblings and land", rows: [["Diameter", "6,779 km"], ["Year", "687 days"], ["Day", "24 h 37 m"], ["Moons", "2"], ["Average", "−63 °C"]], fun: "Olympus Mons, its giant volcano, is almost three times the height of Everest." },
  Jupiter: { vedic: "Guru / Brihaspati", karaka: "wisdom, fortune, children and teachers", rows: [["Diameter", "139,820 km"], ["Year", "11.86 years"], ["Day", "9 h 56 m"], ["Moons", "95+"], ["Cloud tops", "−110 °C"]], fun: "About 1,300 Earths would fit inside it." },
  Saturn: { vedic: "Shani", karaka: "discipline, karma, longevity and service", rows: [["Diameter", "116,460 km"], ["Year", "29.45 years"], ["Day", "10 h 33 m"], ["Moons", "140+"], ["Cloud tops", "−140 °C"]], fun: "It is less dense than water: it would float in a big enough bathtub." },
};
const SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
const RASHI = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"];
const GLYPHS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"].map((g) => g + "︎");

/** AU → scene units: keep direction, compress the radius so Mercury and Saturn both fit. Ecliptic z becomes scene y. */
function toScene([x, y, z]: [number, number, number]) {
  const r = Math.hypot(x, y, z) || 1e-9;
  const k = (9 * Math.sqrt(r) + 3) / r;
  return new THREE.Vector3(x * k, z * k * 2.2, -y * k);
}
const sizeOf = (km: number) => 0.55 * Math.pow(km / 6371, 0.45);
const SUN_R = 2.6, RING_R = 38;

function rand(seed: number) { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }

function planetTexture(kind: TexKind, base: string) {
  const W = 1024, H = 512;
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d")!;
  const r = rand(kind.length * 9973 + base.length);
  g.fillStyle = base; g.fillRect(0, 0, W, H);
  if (kind === "jupiter" || kind === "saturn") {
    const bands = kind === "jupiter" ? ["#c99b6d", "#f1dcc0", "#b9835a", "#efe3cf", "#a8714c", "#f5e7d0", "#d4a77c"] : ["#e9d6a8", "#d8bd86", "#f2e4bf", "#cdb27a", "#efdcb0"];
    let y = 0;
    while (y < H) { const h = 10 + r() * 40; g.fillStyle = bands[Math.floor(r() * bands.length)]; g.globalAlpha = 0.85; g.fillRect(0, y, W, h); y += h; }
    // soft turbulence along the bands
    g.globalAlpha = 0.18;
    for (let i = 0; i < 400; i++) { g.fillStyle = bands[Math.floor(r() * bands.length)]; g.beginPath(); g.ellipse(r() * W, r() * H, 10 + r() * 40, 2 + r() * 5, 0, 0, Math.PI * 2); g.fill(); }
    g.globalAlpha = 1;
    if (kind === "jupiter") { g.fillStyle = "#c0603e"; g.beginPath(); g.ellipse(660, 320, 60, 28, 0, 0, Math.PI * 2); g.fill(); }
  } else {
    const spots = kind === "earth" ? ["#2f7d4a", "#3f8f53", "#c9b37e", "#ffffff"] : kind === "mars" ? ["#9c3f22", "#c8603a", "#7a2e18", "#f0e6e0"]
      : kind === "venus" ? ["#f7e7c0", "#e6c88e", "#fff3d6"] : kind === "sun" ? ["#ffd27a", "#ff9a2e", "#fff0c0", "#ff7a18"] : ["#8d867f", "#a39b92", "#6f6962", "#c2bab0"];
    for (let i = 0; i < (kind === "earth" ? 140 : 520); i++) {
      g.fillStyle = spots[Math.floor(r() * spots.length)]; g.globalAlpha = kind === "venus" ? 0.25 : kind === "sun" ? 0.35 : 0.55;
      g.beginPath(); g.ellipse(r() * W, 40 + r() * (H - 80), 8 + r() * (kind === "earth" ? 92 : 36), 6 + r() * (kind === "earth" ? 52 : 24), r() * 3, 0, Math.PI * 2); g.fill();
    }
    if (kind === "earth" || kind === "mars") { g.globalAlpha = 0.9; g.fillStyle = "#f4f8ff"; g.fillRect(0, 0, W, 24); g.fillRect(0, H - 24, W, 24); }
    g.globalAlpha = 1;
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

let ANISO = 1;
/** High-resolution text sprite (4x canvas) so labels stay crisp when zoomed in. */
function textSprite(text: string, color: string, size = 1, font = "600 176px Inter, system-ui, sans-serif") {
  const c = document.createElement("canvas");
  c.width = 1024; c.height = 384;
  const g = c.getContext("2d")!;
  g.font = font; g.textAlign = "center"; g.textBaseline = "middle";
  g.shadowColor = "rgba(0,0,0,.9)"; g.shadowBlur = 28;
  g.fillStyle = color; g.fillText(text, 512, 192);
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = ANISO; tex.colorSpace = THREE.SRGBColorSpace;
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

const SPEEDS = [{ label: "Live", days: 1 / 86400 }, { label: "1 week/s", days: 7 }];
type Heat = "" | "warm" | "stop";

export default function SolarSystem3D({ onWide }: { onWide?: (wide: boolean) => void }) {
  const host = useRef<HTMLDivElement>(null);
  const [speed, setSpeed] = useState(1);
  const [stamp, setStamp] = useState(() => new Date());
  const [selected, setSelected] = useState<string | null>(null);
  const [moved, setMoved] = useState(false);
  const [heat, setHeat] = useState<Heat>("");
  const [hint, setHint] = useState(true);
  const [failed, setFailed] = useState(false);
  const api = useRef({ speed: 1, simMs: Date.now(), reset: false, select: (_: string | null) => {}, home: () => {} });
  api.current.speed = speed;
  const touch = typeof window !== "undefined" && !!window.matchMedia?.("(pointer: coarse)").matches;

  useEffect(() => {
    const el = host.current!;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    } catch {
      setFailed(true);
      return;
    }
    const reduced = !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    renderer.setClearColor(0x000000, 0);
    ANISO = renderer.capabilities.getMaxAnisotropy();
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.02, 2000);
    const home = new THREE.Vector3(0, 34, 52).normalize();
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true; controls.enablePan = false; controls.enableZoom = true;
    controls.zoomToCursor = true; controls.zoomSpeed = 1.2; controls.rotateSpeed = 0.7;
    controls.autoRotate = !reduced; controls.autoRotateSpeed = 0.25;
    controls.minPolarAngle = 0.05; controls.maxPolarAngle = 1.55;
    // One finger: turn the sky sideways while vertical swipes still scroll the page. Two fingers: pinch to zoom.
    controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_ROTATE };
    renderer.domElement.style.touchAction = "pan-y";

    let focus: string | null = null;
    let flyT = 0; // seconds left of an automatic camera move
    let fitDist = 80;

    scene.add(new THREE.AmbientLight(0x6a66a8, 1.6));
    scene.add(new THREE.HemisphereLight(0x9fb4ff, 0x20183a, 0.6));
    scene.add(new THREE.PointLight(0xfff1d6, 1100, 0, 1.6));

    // A crisp, far star sphere so the sky has depth when you zoom anywhere.
    const sr = rand(99), starN = touch ? 1600 : 2600, sp = new Float32Array(starN * 3), sc = new Float32Array(starN * 3);
    for (let i = 0; i < starN; i++) {
      const u = sr() * 2 - 1, th = sr() * Math.PI * 2, rr = 700 + sr() * 300, q = Math.sqrt(1 - u * u);
      sp.set([Math.cos(th) * q * rr, u * rr, Math.sin(th) * q * rr], i * 3);
      const warm = sr() < 0.3, k = 0.6 + sr() * 0.4;
      sc.set(warm ? [k, k * 0.9, k * 0.75] : [k * 0.85, k * 0.9, k], i * 3);
    }
    const starGeo = new THREE.BufferGeometry();
    starGeo.setAttribute("position", new THREE.BufferAttribute(sp, 3)); starGeo.setAttribute("color", new THREE.BufferAttribute(sc, 3));
    scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({ size: 1.6, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0.9, depthWrite: false })));

    const sun = new THREE.Mesh(new THREE.SphereGeometry(SUN_R, 64, 64), new THREE.MeshBasicMaterial({ map: planetTexture("sun", "#ffb347"), color: 0xffd27a }));
    sun.name = "Sun";
    scene.add(sun);
    const glowMat = (a: string, b: string) => new THREE.SpriteMaterial({ map: glowTexture(a, b), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true });
    const glow = new THREE.Sprite(glowMat("rgba(255,240,200,1)", "rgba(255,150,40,.55)")); glow.scale.set(15, 15, 1); scene.add(glow);
    const corona = new THREE.Sprite(glowMat("rgba(255,180,90,.5)", "rgba(244,114,182,.12)")); corona.scale.set(30, 30, 1); scene.add(corona);

    // Sidereal zodiac ring
    const ayan = 23.853 + (new Date().getUTCFullYear() - 2000) * 0.01397;
    const ring = new THREE.Group();
    const ringMat = new THREE.LineBasicMaterial({ color: 0x8b7dff, transparent: true, opacity: 0.35 });
    const circle = (rad: number, op: number) => {
      const pts = Array.from({ length: 241 }, (_, i) => { const a = (i / 240) * Math.PI * 2; return new THREE.Vector3(Math.cos(a) * rad, 0, -Math.sin(a) * rad); });
      const m = ringMat.clone(); m.opacity = op;
      ring.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), m));
    };
    circle(RING_R - 2, 0.35); circle(RING_R + 2, 0.5);
    for (let i = 0; i < 12; i++) {
      const a = (ayan + i * 30) * D2R;
      ring.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(Math.cos(a) * (RING_R - 2), 0, -Math.sin(a) * (RING_R - 2)), new THREE.Vector3(Math.cos(a) * (RING_R + 2), 0, -Math.sin(a) * (RING_R + 2)),
      ]), ringMat));
      const c = (ayan + i * 30 + 15) * D2R;
      const glyph = textSprite(GLYPHS[i], "#e4dcff", 4.4, "400 256px 'Segoe UI Symbol', 'Noto Sans Symbols', sans-serif");
      glyph.position.set(Math.cos(c) * RING_R, 0.6, -Math.sin(c) * RING_R); ring.add(glyph);
      const nm = textSprite(RASHI[i], "rgba(255,207,107,.95)", 3);
      nm.position.set(Math.cos(c) * (RING_R + 6.5), 0, -Math.sin(c) * (RING_R + 6.5)); ring.add(nm);
    }
    scene.add(ring);

    const pickable: THREE.Object3D[] = [sun];
    const items = BODIES.map((b) => {
      const now = Date.now();
      const pts = Array.from({ length: 361 }, (_, i) => toScene(helio(b.name, now, (i / 360) * Math.PI * 2)));
      scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: new THREE.Color(b.color), transparent: true, opacity: 0.28 })));
      const r = sizeOf(b.km);
      const holder = new THREE.Group();
      const map = planetTexture(b.tex, b.color); map.anisotropy = ANISO;
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(r, 64, 64), new THREE.MeshStandardMaterial({ map, roughness: 0.8, metalness: 0, emissive: new THREE.Color(b.color), emissiveIntensity: 0.06 }));
      holder.rotation.z = b.tilt * D2R;
      holder.add(mesh);
      // A larger invisible sphere makes small planets easy to tap.
      const hit = new THREE.Mesh(new THREE.SphereGeometry(Math.max(r * 1.8, 1.1), 12, 12), new THREE.MeshBasicMaterial({ visible: false }));
      hit.name = b.name; holder.add(hit); pickable.push(hit);
      if (b.rings) {
        const rg = new THREE.RingGeometry(r * 1.35, r * 2.3, 128);
        const pos = rg.attributes.position as THREE.BufferAttribute, uv = rg.attributes.uv as THREE.BufferAttribute;
        for (let i = 0; i < pos.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(pos, i); uv.setXY(i, (v.length() - r * 1.35) / (r * 0.95), 0.5); }
        const rc = document.createElement("canvas"); rc.width = 512; rc.height = 4;
        const g = rc.getContext("2d")!; const rr = rand(7);
        for (let x = 0; x < 512; x++) { const a = x > 300 && x < 330 ? 0.05 : 0.25 + rr() * 0.6; g.fillStyle = `rgba(232,211,160,${a})`; g.fillRect(x, 0, 1, 4); }
        const ringMesh = new THREE.Mesh(rg, new THREE.MeshStandardMaterial({ map: new THREE.CanvasTexture(rc), side: THREE.DoubleSide, transparent: true, depthWrite: false, roughness: 1 }));
        ringMesh.rotation.x = -Math.PI / 2;
        holder.add(ringMesh);
      }
      if (b.name === "Earth") {
        const atm = new THREE.Sprite(glowMat("rgba(120,180,255,.7)", "rgba(80,140,255,.25)")); atm.scale.set(r * 4, r * 4, 1); holder.add(atm);
      }
      const label = textSprite(b.name, "#ece9ff", 1.5);
      label.position.y = r + 1.3;
      const g = new THREE.Group(); g.add(holder); g.add(label);
      scene.add(g);
      return { b, group: g, mesh, r, label };
    });
    const earth = items.find((i) => i.b.name === "Earth")!;
    const MOON_R = 0.27, MOON_D = 1.7;
    const moonMap = planetTexture("moon", "#cfcac4"); moonMap.anisotropy = ANISO;
    const moon = new THREE.Mesh(new THREE.SphereGeometry(MOON_R, 48, 48), new THREE.MeshStandardMaterial({ map: moonMap, roughness: 1, emissive: 0x777777, emissiveIntensity: 0.05 }));
    scene.add(moon);
    const moonHit = new THREE.Mesh(new THREE.SphereGeometry(0.7, 8, 8), new THREE.MeshBasicMaterial({ visible: false })); moonHit.name = "Moon"; moon.add(moonHit); pickable.push(moonHit);
    const moonLabel = textSprite("Moon", "#d8d4ff", 0.9); moonLabel.position.y = MOON_R + 0.6; moon.add(moonLabel);
    const moonOrbit = new THREE.Line(new THREE.BufferGeometry().setFromPoints(Array.from({ length: 97 }, (_, i) => { const a = (i / 96) * Math.PI * 2; return new THREE.Vector3(Math.cos(a) * MOON_D, 0, Math.sin(a) * MOON_D); })),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.18 }));
    scene.add(moonOrbit);

    const beltN = touch ? 900 : 1500, bp = new Float32Array(beltN * 3), br = rand(42);
    for (let i = 0; i < beltN; i++) {
      const au = 2.2 + br() * 1.1, a = br() * Math.PI * 2;
      const v = toScene([Math.cos(a) * au, Math.sin(a) * au, (br() - 0.5) * 0.15]);
      bp.set([v.x, v.y, v.z], i * 3);
    }
    const beltGeo = new THREE.BufferGeometry(); beltGeo.setAttribute("position", new THREE.BufferAttribute(bp, 3));
    const belt = new THREE.Points(beltGeo, new THREE.PointsMaterial({ color: 0xb8a98f, size: 0.09, transparent: true, opacity: 0.6, depthWrite: false }));
    scene.add(belt);

    // Frame the zodiac ring as large as possible without cutting it: project sample points and search the distance.
    const ringPts = Array.from({ length: 72 }, (_, i) => { const a = (i / 72) * Math.PI * 2; return new THREE.Vector3(Math.cos(a) * (RING_R + 8.5), 0, -Math.sin(a) * (RING_R + 8.5)); });
    const tmp = new THREE.Vector3();
    const fits = (d: number) => {
      camera.position.copy(home).multiplyScalar(d); camera.lookAt(0, 0, 0); camera.updateMatrixWorld(); camera.updateProjectionMatrix();
      return ringPts.every((p) => { tmp.copy(p).project(camera); return Math.abs(tmp.x) <= 0.93 && Math.abs(tmp.y) <= 0.9 && tmp.z < 1; });
    };
    const fit = () => {
      const w = el.clientWidth, h = el.clientHeight;
      if (!w || !h) return;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      const keep = camera.position.clone();
      let lo = 20, hi = 400;
      for (let i = 0; i < 22; i++) { const mid = (lo + hi) / 2; if (fits(mid)) hi = mid; else lo = mid; }
      fitDist = hi;
      controls.maxDistance = fitDist * 1.6;
      if (focus || moved_) camera.position.copy(keep); else camera.position.copy(home).multiplyScalar(fitDist);
      camera.updateProjectionMatrix();
    };
    let moved_ = false;
    let lastW = 0, lastH = 0;
    const ro = new ResizeObserver(() => {
      if (Math.abs(el.clientWidth - lastW) > 2 || Math.abs(el.clientHeight - lastH) > 40) { lastW = el.clientWidth; lastH = el.clientHeight; fit(); }
    });

    const target = new THREE.Vector3(), want = new THREE.Vector3(), prev = new THREE.Vector3(), camWant = new THREE.Vector3(), dir = new THREE.Vector3();
    const radiusOf = (name: string) => (name === "Sun" ? SUN_R : name === "Moon" ? MOON_R : items.find((i) => i.b.name === name)!.r);
    const posOf = (name: string, out: THREE.Vector3) => (name === "Sun" ? out.set(0, 0, 0) : name === "Moon" ? out.copy(moon.position) : out.copy(items.find((i) => i.b.name === name)!.group.position));
    api.current.select = (name) => {
      focus = name;
      controls.autoRotate = !name && !reduced;
      controls.minDistance = name ? radiusOf(name) * 2.2 : 1;
      flyT = 1.8;
    };
    api.current.home = () => { focus = null; moved_ = false; controls.autoRotate = !reduced; controls.minDistance = 1; flyT = 1.8; };
    controls.addEventListener("start", () => { flyT = 0; if (!moved_) { moved_ = true; setMoved(true); } setHint(false); });

    const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
    let down = { x: 0, y: 0, t: 0 };
    const onDown = (e: PointerEvent) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; };
    const onUp = (e: PointerEvent) => {
      if (Math.hypot(e.clientX - down.x, e.clientY - down.y) > 8 || performance.now() - down.t > 450) return;
      const r = renderer.domElement.getBoundingClientRect();
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(ndc, camera);
      const hit = ray.intersectObjects(pickable, false)[0];
      if (hit) { setSelected(hit.object.name); setHint(false); }
    };
    renderer.domElement.addEventListener("pointerdown", onDown);
    renderer.domElement.addEventListener("pointerup", onUp);

    let raf = 0, last = performance.now(), visible = true, uiTick = 0, lastHeat: Heat = "";
    const place = (ms: number, dtSim: number) => {
      for (const it of items) {
        it.group.position.copy(toScene(helio(it.b.name, ms)));
        const turns = (dtSim * 24) / it.b.dayHours;
        it.mesh.rotation.y += Math.max(-0.08, Math.min(0.08, turns * Math.PI * 2)) || 0.002;
      }
      // The scene uses the J2000 frame, so remove precession from the Moon's longitude of date.
      const lam = (geoLon("Moon", ms) - 1.397 * ((julian(ms) - 2451545) / 36525)) * D2R;
      const ep = earth.group.position;
      moon.position.set(ep.x + Math.cos(lam) * MOON_D, ep.y, ep.z - Math.sin(lam) * MOON_D);
      moonOrbit.position.copy(ep);
    };
    const frame = (t: number) => {
      const dt = Math.min(0.1, (t - last) / 1000); last = t;
      const st = api.current;
      if (st.reset) { st.simMs = Date.now(); st.reset = false; }
      const dtSim = reduced ? 0 : dt * SPEEDS[st.speed].days;
      st.simMs += dtSim * 86400000;
      place(st.simMs, dtSim);
      sun.rotation.y += dt * 0.05;
      belt.rotation.y += dt * 0.004;

      // Keep the focused body centred as it moves (camera travels with it).
      if (focus) posOf(focus, want); else want.set(0, 0, 0);
      prev.copy(target);
      if (flyT > 0) target.lerp(want, 0.12); else target.copy(want);
      camera.position.add(dir.copy(target).sub(prev));
      controls.target.copy(target);
      if (flyT > 0) {
        flyT -= dt;
        if (focus && focus !== "Sun") {
          // Approach from the sunlit side, a little above and to the side, so you see the lit face.
          dir.copy(want).multiplyScalar(-1).normalize();
          dir.applyAxisAngle(THREE.Object3D.DEFAULT_UP, 0.55).add(new THREE.Vector3(0, 0.45, 0)).normalize();
          camWant.copy(target).addScaledVector(dir, radiusOf(focus) * 6 + 0.8);
        } else if (focus === "Sun") {
          camWant.copy(home).multiplyScalar(SUN_R * 6);
        } else {
          camWant.copy(home).multiplyScalar(fitDist);
        }
        camera.position.lerp(camWant, 0.07);
      }
      controls.update();
      // Fade the big glow sprites as the camera closes in, so they never fill the frame edge to edge.
      const cd = camera.position.length();
      const fade = Math.max(0.08, Math.min(1, (cd - 6) / 40));
      (glow.material as THREE.SpriteMaterial).opacity = fade;
      (corona.material as THREE.SpriteMaterial).opacity = fade * fade;
      // Mission control: warn as the camera nears the Sun, and refuse to go further.
      if (cd < SUN_R * 2.6) camera.position.setLength(SUN_R * 2.6);
      const h: Heat = cd < SUN_R * 2.9 ? "stop" : cd < SUN_R * 4.5 ? "warm" : "";
      if (h !== lastHeat) { lastHeat = h; setHeat(h); }
      renderer.render(scene, camera);
      if (++uiTick % 30 === 0) setStamp(new Date(st.simMs));
      if (visible) raf = requestAnimationFrame(frame);
    };
    fit();
    ro.observe(el);
    place(api.current.simMs, 0);
    renderer.render(scene, camera);
    raf = requestAnimationFrame(frame);
    const io = new IntersectionObserver(([e]) => {
      const was = visible; visible = e.isIntersecting && !document.hidden;
      if (visible && !was) { last = performance.now(); raf = requestAnimationFrame(frame); }
    });
    io.observe(el);
    const vis = () => { const was = visible; visible = !document.hidden; if (visible && !was) { last = performance.now(); raf = requestAnimationFrame(frame); } };
    document.addEventListener("visibilitychange", vis);
    const hintTimer = window.setTimeout(() => setHint(false), 9000);
    return () => {
      cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); document.removeEventListener("visibilitychange", vis); clearTimeout(hintTimer);
      controls.dispose(); renderer.dispose();
      scene.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose?.(); (m.material as THREE.Material | undefined)?.dispose?.(); });
      renderer.domElement.remove();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { api.current.select(selected); }, [selected]);
  const wide = !!selected || moved;
  useEffect(() => { onWide?.(wide); }, [wide]); // eslint-disable-line react-hooks/exhaustive-deps

  if (failed) return <ZodiacWheel size={320} />;
  const live = speed === 0;
  return (
    <div className="solar">
      <div className="solar-canvas" ref={host} />
      {heat ? (
        <div className={`heat ${heat}`} role="status">
          {heat === "warm" ? "☀️ Getting toasty! The Sun's surface is 5,500 °C." : "🔥 Heat shield at 99%! Mission control won't let you any closer."}
        </div>
      ) : hint && !selected && <p className="solar-hint">{touch ? "Tap a planet · pinch to zoom" : "Click a planet · scroll to zoom · drag to turn"}</p>}
      {selected && <PlanetCard name={selected} ms={stamp.getTime()} onClose={() => setSelected(null)} />}
      <div className="solar-ui">
        <span className={live ? "live-dot" : "sim-dot"}>{live ? "Live" : stamp.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}</span>
        <div className="mini-seg">
          {SPEEDS.map((s, i) => (
            <button key={s.label} className={i === speed ? "on" : ""} onClick={() => { if (i === 0) api.current.reset = true; setSpeed(i); }}>{s.label}</button>
          ))}
        </div>
        {wide && <button className="explore-btn" onClick={() => { setSelected(null); setMoved(false); api.current.home(); }}>↺ Reset view</button>}
      </div>
    </div>
  );
}

function PlanetCard({ name, ms, onClose }: { name: string; ms: number; onClose: () => void }) {
  const f = FACTS[name];
  const sid = name !== "Earth" ? siderealLon(name, ms) : null;
  const retro = ["Mercury", "Venus", "Mars", "Jupiter", "Saturn"].includes(name) && isRetro(name, ms);
  let au: string | null = null;
  if (["Mercury", "Venus", "Earth", "Mars", "Jupiter", "Saturn"].includes(name)) {
    const [x, y, z] = helio(name, ms); au = Math.hypot(x, y, z).toFixed(2);
  }
  return (
    <div className="planet-card" role="dialog" aria-label={name}>
      <button className="modal-x" onClick={onClose} aria-label="Close">×</button>
      <h4>{name} <span>{f.vedic}</span></h4>
      {sid !== null && <p className="pc-now">Now in <b>{SIGNS[Math.floor(sid / 30)]}</b> ({RASHI[Math.floor(sid / 30)]}) {Math.floor(sid % 30)}°{retro && <em> · retrograde</em>}</p>}
      <p className="pc-k">In Jyotish it signifies {f.karaka}.</p>
      <dl>
        {au && <><dt>From the Sun now</dt><dd>{au} AU</dd></>}
        {f.rows.map(([k, v]) => <Fragment key={k}><dt>{k}</dt><dd>{v}</dd></Fragment>)}
      </dl>
      <p className="pc-fun">✨ {f.fun}</p>
    </div>
  );
}
