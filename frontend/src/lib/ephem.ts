/**
 * Lightweight ephemeris for the browser.
 * Planets: JPL Keplerian elements (Standish, valid 1800–2050), good to a few arcminutes.
 * Moon: the main terms of the lunar theory (about 0.3°). Rahu/Ketu: mean node (exact formula).
 * Used for the 3D sky and to look ahead for sign changes. Look-aheads are anchored to the
 * server's Swiss Ephemeris position, so only the small drift over the search window matters.
 */
export type El = [number, number, number, number, number, number];
export const D2R = Math.PI / 180;

// a (AU), e, I, L, long. perihelion, long. node (deg) at J2000, and rates per Julian century.
export const ELEMENTS: Record<string, { el: El; rate: El }> = {
  Mercury: { el: [0.38709927, 0.20563593, 7.00497902, 252.2503235, 77.45779628, 48.33076593], rate: [0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081] },
  Venus: { el: [0.72333566, 0.00677672, 3.39467605, 181.9790995, 131.60246718, 76.67984255], rate: [0.0000039, -0.00004107, -0.0007889, 58517.81538729, 0.00268329, -0.27769418] },
  Earth: { el: [1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0], rate: [0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0] },
  Mars: { el: [1.52371034, 0.0933941, 1.84969142, -4.55343205, -23.94362959, 49.55953891], rate: [0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343] },
  Jupiter: { el: [5.202887, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909], rate: [-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106] },
  Saturn: { el: [9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448], rate: [-0.0012506, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794] },
};

export const julian = (ms: number) => ms / 86400000 + 2440587.5;
const norm = (d: number) => ((d % 360) + 360) % 360;

function kepler(M: number, e: number) {
  let E = M + e * Math.sin(M);
  for (let i = 0; i < 8; i++) E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
  return E;
}

/** Heliocentric ecliptic coordinates (AU). Pass E to sample a point on the orbit instead of the planet's position. */
export function helio(name: string, ms: number, Eoverride?: number): [number, number, number] {
  const b = ELEMENTS[name];
  const T = (julian(ms) - 2451545) / 36525;
  const [a, e, I, L, wbar, O] = b.el.map((v, i) => v + b.rate[i] * T);
  const w = (wbar - O) * D2R, Om = O * D2R, inc = I * D2R;
  let M = ((L - wbar) % 360) * D2R;
  if (M > Math.PI) M -= 2 * Math.PI;
  const E = Eoverride ?? kepler(M, e);
  const xp = a * (Math.cos(E) - e), yp = a * Math.sqrt(1 - e * e) * Math.sin(E);
  const cw = Math.cos(w), sw = Math.sin(w), cO = Math.cos(Om), sO = Math.sin(Om), ci = Math.cos(inc), si = Math.sin(inc);
  return [
    (cw * cO - sw * sO * ci) * xp + (-sw * cO - cw * sO * ci) * yp,
    (cw * sO + sw * cO * ci) * xp + (-sw * sO + cw * cO * ci) * yp,
    sw * si * xp + cw * si * yp,
  ];
}

export function moonLon(ms: number) {
  const d = julian(ms) - 2451545;
  const L = 218.316 + 13.176396 * d, M = (134.963 + 13.064993 * d) * D2R, Ms = (357.529 + 0.98560028 * d) * D2R;
  const D = (297.85 + 12.190749 * d) * D2R, F = (93.272 + 13.22935 * d) * D2R;
  return norm(L + 6.289 * Math.sin(M) + 1.274 * Math.sin(2 * D - M) + 0.658 * Math.sin(2 * D) + 0.214 * Math.sin(2 * M) - 0.186 * Math.sin(Ms) - 0.114 * Math.sin(2 * F));
}

/** Geocentric tropical ecliptic longitude in degrees. */
export function geoLon(name: string, ms: number): number {
  if (name === "Moon") return moonLon(ms);
  const d = julian(ms) - 2451545;
  if (name === "Rahu") return norm(125.0445479 - 0.0529537648 * d);
  if (name === "Ketu") return norm(305.0445479 - 0.0529537648 * d);
  // Elements are referred to the J2000 equinox; add general precession to get longitude of date.
  const prec = 1.396971 * (d / 36525);
  const e = helio("Earth", ms);
  if (name === "Sun") return norm(Math.atan2(-e[1], -e[0]) / D2R + prec);
  const p = helio(name, ms);
  return norm(Math.atan2(p[1] - e[1], p[0] - e[0]) / D2R + prec);
}

/** Lahiri ayanamsa, linear approximation (within about 1′ for 1950–2050). */
export const ayanamsa = (ms: number) => 23.853 + (julian(ms) - 2451545) / 365.25 * 0.013969;
export const siderealLon = (name: string, ms: number) => norm(geoLon(name, ms) - ayanamsa(ms));
export const isRetro = (name: string, ms: number) => {
  if (name === "Rahu" || name === "Ketu") return true;
  const a = geoLon(name, ms), b = geoLon(name, ms + 86400000);
  return ((b - a + 540) % 360) - 180 < 0;
};

const STEP: Record<string, [number, number]> = { // [step days, max days]
  Moon: [0.05, 4], Sun: [0.5, 33], Mercury: [0.25, 140], Venus: [0.5, 260], Mars: [0.5, 300],
  Jupiter: [1, 520], Saturn: [2, 1200], Rahu: [2, 700], Ketu: [2, 700],
};

export interface Ingress { planet: string; from: number; to: number; ms: number; backward: boolean }

/** When does `planet` next change sidereal sign? `nowLon` is today's sidereal longitude from the server. */
export function nextIngress(planet: string, nowLon: number, nowMs = Date.now()): Ingress | null {
  const [step, max] = STEP[planet] ?? [1, 400];
  const offset = nowLon - geoLon(planet, nowMs);
  const lon = (ms: number) => norm(geoLon(planet, ms) + offset);
  const sign = Math.floor(norm(nowLon) / 30);
  let t0 = nowMs;
  for (let d = step; d <= max; d += step) {
    const t1 = nowMs + d * 86400000;
    const s1 = Math.floor(lon(t1) / 30);
    if (s1 !== sign) {
      let lo = t0, hi = t1;
      for (let i = 0; i < 30; i++) { const mid = (lo + hi) / 2; if (Math.floor(lon(mid) / 30) === sign) lo = mid; else hi = mid; }
      return { planet, from: sign, to: s1, ms: hi, backward: (s1 - sign + 12) % 12 === 11 };
    }
    t0 = t1;
  }
  return null;
}
