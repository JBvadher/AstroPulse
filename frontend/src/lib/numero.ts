/**
 * Full numerology engine, computed in the browser.
 *
 * - Pythagorean (Western) core numbers: Life Path, Expression, Soul Urge, Personality, Birthday,
 *   Attitude, Maturity, with master numbers 11/22/33 and karmic debt 13/14/16/19.
 * - Timing: Pinnacles and Challenges (36 minus Life Path rule), Period cycles (first Personal Year 1
 *   on or after the 27th birthday, then 27 years), Personal Year/Month/Day, Universal Year, and
 *   Transit letters with the Essence number.
 * - Name deep-dive: Inclusion chart, Hidden Passion, Karmic Lessons, Subconscious Self, Balance,
 *   Cornerstone/Capstone/First vowel, Planes of Expression and Bridge numbers.
 * - Indian / Chaldean: Mulank, Bhagyank, Cheiro compound name numbers, and number relationships from
 *   the classical planetary friendships (Rahu read like Saturn, Ketu like Mars), scored like Graha Maitri.
 * - Feng Shui Kua number with the Eight Mansions directions.
 */

export const PYTH: Record<string, number> = {
  A: 1, J: 1, S: 1, B: 2, K: 2, T: 2, C: 3, L: 3, U: 3, D: 4, M: 4, V: 4, E: 5, N: 5, W: 5,
  F: 6, O: 6, X: 6, G: 7, P: 7, Y: 7, H: 8, Q: 8, Z: 8, I: 9, R: 9,
};
export const CHALD: Record<string, number> = {
  A: 1, I: 1, J: 1, Q: 1, Y: 1, B: 2, K: 2, R: 2, C: 3, G: 3, L: 3, S: 3, D: 4, M: 4, T: 4,
  E: 5, H: 5, N: 5, X: 5, U: 6, V: 6, W: 6, O: 7, Z: 7, F: 8, P: 8,
};

const MASTER = new Set([11, 22, 33]);
const DEBT = new Set([13, 14, 16, 19]);
export const digitSum = (n: number) => String(Math.abs(Math.trunc(n))).split("").reduce((a, d) => a + Number(d), 0);
/** Reduce to 1-9, keeping 11, 22 and 33 when keepMaster is true. */
export function reduceN(n: number, keepMaster = true): number {
  while (n > 9 && !(keepMaster && MASTER.has(n))) n = digitSum(n);
  return n;
}
export const single = (n: number) => reduceN(n, false);

/** A number with the total it came from, e.g. 29/11, and any karmic debt seen on the way down. */
export interface Num { value: number; compound: number; chain: number[]; debt?: number }
export function make(total: number, keepMaster = true): Num {
  const chain = [total];
  let n = total;
  while (n > 9 && !(keepMaster && MASTER.has(n))) { n = digitSum(n); chain.push(n); }
  return { value: n, compound: total, chain, debt: chain.find((x) => DEBT.has(x)) };
}
/** "29/11", "13/4" or "7". */
export const fmt = (n: Num) => (n.compound !== n.value ? `${n.compound}/${n.value}` : `${n.value}`);
export const isMaster = (n: number) => MASTER.has(n);

// ------------------------------------------------------------------ names
const HONORIFIC = new Set(["MR", "MRS", "MS", "MISS", "DR", "SHRI", "SHREE", "SMT", "KUM", "PROF"]);
/** Latin letters of each part of the name, accents removed; honorifics at the start dropped. */
export function nameParts(name?: string | null): string[] {
  const parts = (name ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/['\u2019`]/g, "").toUpperCase().split(/[^A-Z]+/).filter(Boolean);
  while (parts.length > 1 && HONORIFIC.has(parts[0])) parts.shift();
  return parts;
}

const VOW = new Set(["A", "E", "I", "O", "U"]);
/** A, E, I, O, U are vowels. Y is a vowel when no vowel stands next to it (Mary, Lynn), a consonant otherwise (Yash, Kavya, Ray). */
export function isVowel(word: string, i: number): boolean {
  const c = word[i];
  if (VOW.has(c)) return true;
  if (c !== "Y") return false;
  const prev = word[i - 1], next = word[i + 1];
  return !(prev && VOW.has(prev)) && !(next && VOW.has(next));
}

const sumWord = (w: string, pick: (i: number) => boolean, table = PYTH) =>
  w.split("").reduce((a, c, i) => a + (pick(i) ? table[c] ?? 0 : 0), 0);

/** Each name reduced on its own, then added (the Decoz method), so masters inside a name survive. */
function nameNumber(parts: string[], pick: (w: string, i: number) => boolean): Num | undefined {
  const sums = parts.map((w) => sumWord(w, (i) => pick(w, i)));
  if (!sums.some((s) => s > 0)) return undefined;
  return make(sums.reduce((a, s) => a + (s ? reduceN(s) : 0), 0));
}

// ------------------------------------------------------------------ planets and friendships
export type Planet = "Sun" | "Moon" | "Jupiter" | "Rahu" | "Mercury" | "Venus" | "Ketu" | "Saturn" | "Mars";
export const PLANET: Record<number, Planet> = { 1: "Sun", 2: "Moon", 3: "Jupiter", 4: "Rahu", 5: "Mercury", 6: "Venus", 7: "Ketu", 8: "Saturn", 9: "Mars" };
type Classical = Exclude<Planet, "Rahu" | "Ketu">;
const AS: Record<Planet, Classical> = { Sun: "Sun", Moon: "Moon", Jupiter: "Jupiter", Rahu: "Saturn", Mercury: "Mercury", Venus: "Venus", Ketu: "Mars", Saturn: "Saturn", Mars: "Mars" };
// Natural friendships (Brihat Parashara Hora Shastra). Anything not listed is neutral.
const NAT: Record<Classical, { f: Classical[]; e: Classical[] }> = {
  Sun: { f: ["Moon", "Mars", "Jupiter"], e: ["Venus", "Saturn"] },
  Moon: { f: ["Sun", "Mercury"], e: [] },
  Mars: { f: ["Sun", "Moon", "Jupiter"], e: ["Mercury"] },
  Mercury: { f: ["Sun", "Venus"], e: ["Moon"] },
  Jupiter: { f: ["Sun", "Moon", "Mars"], e: ["Mercury", "Venus"] },
  Venus: { f: ["Mercury", "Saturn"], e: ["Sun", "Moon"] },
  Saturn: { f: ["Mercury", "Venus"], e: ["Sun", "Moon", "Mars"] },
};
export type Rel = "friend" | "neutral" | "enemy";
/** How number a's planet regards number b's planet. */
export function view(a: number, b: number): Rel {
  const pa = AS[PLANET[single(a)]], pb = AS[PLANET[single(b)]];
  if (pa === pb) return "friend";
  return NAT[pa].f.includes(pb) ? "friend" : NAT[pa].e.includes(pb) ? "enemy" : "neutral";
}
export const friendsOf = (n: number) => [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((x) => view(n, x) === "friend");
export const neutralsOf = (n: number) => [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((x) => view(n, x) === "neutral");
export const enemiesOf = (n: number) => [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((x) => view(n, x) === "enemy");

/** Both views combined, scored out of 5 the way Graha Maitri is in Guna Milan. */
export function pair(a: number, b: number): { score: number; label: string; tone: "good" | "ok" | "bad" } {
  const v = [view(a, b), view(b, a)].sort().join("+");
  const t: Record<string, [number, string, "good" | "ok" | "bad"]> = {
    "friend+friend": [5, "Natural friends", "good"], "friend+neutral": [4, "Friendly", "good"],
    "neutral+neutral": [3, "Neutral", "ok"], "enemy+friend": [1, "Uneasy", "bad"],
    "enemy+neutral": [0.5, "Challenging", "bad"], "enemy+enemy": [0, "Opposed", "bad"],
  };
  const [score, label, tone] = t[v];
  return { score, label, tone };
}

// ------------------------------------------------------------------ the full profile
export interface Pinnacle { n: number; num: Num; challenge: number; from: number; to: number | null; fromYear: number; toYear: number | null }
export interface Cycle { name: "Formative" | "Productive" | "Harvest"; num: Num; fromYear: number; toYear: number | null }
export interface YearCell { year: number; py: number; uy: number; essence?: Num; letters?: string[] }
export interface Planes { physical: number; mental: number; emotional: number; intuitive: number; counts: Record<string, number>; creative: number; vacillating: number; grounded: number }

export interface Profile {
  date: string; y: number; m: number; d: number; age: number; today: Date;
  lifePath: Num; lpParts: { month: number; day: number; year: number };
  birthday: Num; attitude: Num; mulank: number; bhagyank: number;
  personalYear: Num; personalMonth: number; personalDay: number; universalYear: number; universalMonth: number; universalDay: number;
  pinnacles: Pinnacle[]; cycles: Cycle[]; years: YearCell[]; months: { month: number; pm: number }[];
  debts: { where: string; n: number }[];
  name?: NameProfile;
}

export interface NameProfile {
  parts: string[]; full: string;
  expression: Num; soul?: Num; personality?: Num; maturity: Num;
  counts: Record<number, number>; letters: number; passion: number[]; lessons: number[]; subconscious: number;
  balance: number; cornerstone: string; capstone: string; firstVowel?: string;
  planes: Planes; bridges: { lifeExpression: number; soulPersonality?: number };
  chaldean: { compound: number; root: number; first: { compound: number; root: number } };
}

/** Age in whole years on a given day. */
export function ageOn(y: number, m: number, d: number, on: Date) {
  let a = on.getFullYear() - y;
  if (on.getMonth() + 1 < m || (on.getMonth() + 1 === m && on.getDate() < d)) a--;
  return a;
}

export const personalYearOf = (m: number, d: number, year: number) => make(single(m) + single(d) + single(digitSum(year)), false);

export function profile(dateIso: string, name?: string | null, today = new Date()): Profile {
  const [y, m, d] = dateIso.slice(0, 10).split("-").map(Number);
  const age = Math.max(0, ageOn(y, m, d, today));
  const mk = reduceN(m), dk = reduceN(d), yk = reduceN(digitSum(y));
  const lifePath = make(mk + dk + yk);
  const birthday = make(d);
  const attitude = make(m + d);
  const mulank = single(d);
  const bhagyank = single(digitSum(Number(`${y}${m}${d}`)));

  const cy = today.getFullYear(), cm = today.getMonth() + 1, cd = today.getDate();
  const personalYear = personalYearOf(m, d, cy);
  const personalMonth = single(personalYear.value + cm);
  const personalDay = single(personalMonth + cd);
  const universalYear = single(digitSum(cy));
  const universalMonth = single(universalYear + cm);
  const universalDay = single(universalMonth + cd);

  // Pinnacles and challenges: the first pinnacle ends at 36 minus the Life Path (master reduced first),
  // the next two last nine years each and the fourth runs for the rest of life.
  const end1 = 36 - single(lifePath.value);
  const p1 = make(mk + dk), p2 = make(dk + yk), p3 = make(p1.value + p2.value), p4 = make(mk + yk);
  const ms = single(m), ds = single(d), ys = single(digitSum(y));
  const c1 = Math.abs(ms - ds), c2 = Math.abs(ds - ys), c3 = Math.abs(c1 - c2), c4 = Math.abs(ms - ys);
  const spans: [number, number | null][] = [[0, end1], [end1, end1 + 9], [end1 + 9, end1 + 18], [end1 + 18, null]];
  const pinnacles: Pinnacle[] = [p1, p2, p3, p4].map((num, i) => ({
    n: i + 1, num, challenge: [c1, c2, c3, c4][i], from: spans[i][0], to: spans[i][1],
    fromYear: y + spans[i][0], toYear: spans[i][1] === null ? null : y + (spans[i][1] as number),
  }));

  // Period cycles: the first lasts until the first Personal Year 1 that starts on or after the 27th
  // birthday (personal years run January to December), the second lasts 27 years, the third for life.
  let switch1 = m === 1 && d === 1 ? y + 27 : y + 28;
  while (personalYearOf(m, d, switch1).value !== 1) switch1++;
  const cycles: Cycle[] = [
    { name: "Formative", num: make(m), fromYear: y, toYear: switch1 },
    { name: "Productive", num: make(d), fromYear: switch1, toYear: switch1 + 27 },
    { name: "Harvest", num: make(digitSum(y)), fromYear: switch1 + 27, toYear: null }, // e.g. 1990 -> 19/1
  ];

  const np = nameProfile(name, lifePath);
  const years: YearCell[] = [];
  for (let yr = cy - 1; yr <= cy + 7; yr++) {
    const ess = np ? essence(np.parts, yr - y) : undefined;
    years.push({ year: yr, py: personalYearOf(m, d, yr).value, uy: single(digitSum(yr)), essence: ess?.num, letters: ess?.letters });
  }
  const months = Array.from({ length: 12 }, (_, i) => ({ month: i + 1, pm: single(personalYear.value + i + 1) }));

  const debts: { where: string; n: number }[] = [];
  const addDebt = (where: string, n?: Num) => { if (n?.debt) debts.push({ where, n: n.debt }); };
  addDebt("Life Path", lifePath);
  if (DEBT.has(d)) debts.push({ where: "Birthday", n: d });
  if (np) { addDebt("Expression", np.expression); addDebt("Soul Urge", np.soul); addDebt("Personality", np.personality); }

  return {
    date: dateIso.slice(0, 10), y, m, d, age, today, lifePath, lpParts: { month: mk, day: dk, year: yk }, birthday, attitude, mulank, bhagyank,
    personalYear, personalMonth, personalDay, universalYear, universalMonth, universalDay,
    pinnacles, cycles, years, months, debts, name: np,
  };
}

const PLANE_OF: Record<string, [keyof Omit<Planes, "counts" | "creative" | "vacillating" | "grounded">, "creative" | "vacillating" | "grounded"]> = {
  E: ["physical", "creative"], W: ["physical", "vacillating"], D: ["physical", "grounded"], M: ["physical", "grounded"],
  A: ["mental", "creative"], H: ["mental", "vacillating"], J: ["mental", "vacillating"], N: ["mental", "vacillating"], P: ["mental", "vacillating"], G: ["mental", "grounded"], L: ["mental", "grounded"],
  I: ["emotional", "creative"], O: ["emotional", "creative"], R: ["emotional", "creative"], Z: ["emotional", "creative"], B: ["emotional", "vacillating"], S: ["emotional", "vacillating"], T: ["emotional", "vacillating"], X: ["emotional", "vacillating"],
  K: ["intuitive", "creative"], F: ["intuitive", "vacillating"], Q: ["intuitive", "vacillating"], U: ["intuitive", "vacillating"], Y: ["intuitive", "vacillating"], C: ["intuitive", "grounded"], V: ["intuitive", "grounded"],
};

export function nameProfile(name: string | null | undefined, lifePath: Num): NameProfile | undefined {
  const parts = nameParts(name);
  if (!parts.length) return undefined;
  const full = parts.join("");
  const expression = nameNumber(parts, () => true)!;
  const soul = nameNumber(parts, (w, i) => isVowel(w, i));
  const personality = nameNumber(parts, (w, i) => !isVowel(w, i));
  const maturity = make(lifePath.value + expression.value);

  const counts: Record<number, number> = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0 };
  full.split("").forEach((c) => counts[PYTH[c]]++);
  const max = Math.max(...Object.values(counts));
  const passion = max >= 2 ? [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((n) => counts[n] === max) : [];
  const lessons = [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((n) => counts[n] === 0);

  const first = parts[0];
  const vi = first.split("").findIndex((_, i) => isVowel(first, i));
  const planes: Planes = { physical: 0, mental: 0, emotional: 0, intuitive: 0, counts: { physical: 0, mental: 0, emotional: 0, intuitive: 0 }, creative: 0, vacillating: 0, grounded: 0 };
  full.split("").forEach((c) => {
    const [plane, kind] = PLANE_OF[c];
    planes[plane] += PYTH[c];
    planes.counts[plane]++;
    planes[kind]++;
  });
  (["physical", "mental", "emotional", "intuitive"] as const).forEach((k) => { planes[k] = planes[k] ? reduceN(planes[k]) : 0; });

  const chaldTotal = (w: string) => w.split("").reduce((a, c) => a + (CHALD[c] ?? 0), 0);
  const cc = chaldTotal(full), fc = chaldTotal(first);
  return {
    parts, full, expression, soul, personality, maturity, counts, letters: full.length, passion, lessons,
    subconscious: 9 - lessons.length,
    balance: single(parts.reduce((a, w) => a + PYTH[w[0]], 0)),
    cornerstone: first[0], capstone: first[first.length - 1], firstVowel: vi >= 0 ? first[vi] : undefined,
    planes,
    bridges: {
      lifeExpression: Math.abs(single(lifePath.value) - single(expression.value)),
      soulPersonality: soul && personality ? Math.abs(single(soul.value) - single(personality.value)) : undefined,
    },
    chaldean: { compound: cc, root: single(cc), first: { compound: fc, root: single(fc) } },
  };
}

/**
 * Transit letters and the Essence number for a year of life (0 = from birth to the first birthday).
 * Each letter rules for as many years as its value, and each name repeats. First name: physical,
 * middle names: mental, last name: spiritual.
 */
export function essence(parts: string[], yearOfLife: number): { num: Num; letters: string[] } | undefined {
  if (!parts.length || yearOfLife < 0) return undefined;
  const rows = parts.length === 1 ? [parts[0]] : parts.length === 2 ? [parts[0], parts[1]] : [parts[0], parts.slice(1, -1).join(""), parts[parts.length - 1]];
  const letters = rows.map((w) => {
    const total = w.split("").reduce((a, c) => a + PYTH[c], 0);
    let pos = yearOfLife % total;
    for (const c of w) { if (pos < PYTH[c]) return c; pos -= PYTH[c]; }
    return w[0];
  });
  return { num: make(letters.reduce((a, c) => a + PYTH[c], 0)), letters };
}

// ------------------------------------------------------------------ Chaldean (Cheiro) name numbers
/** Cheiro read compounds up to 52; bigger totals are reduced by adding their digits (67 -> 13). */
export function cheiroKey(n: number): number {
  while (n > 52) n = digitSum(n);
  return n;
}
export function chaldeanOf(text: string): { compound: number; root: number } {
  const letters = nameParts(text).join("");
  const compound = letters.split("").reduce((a, c) => a + (CHALD[c] ?? 0), 0);
  return { compound, root: single(compound) };
}

// ------------------------------------------------------------------ any number: phone, house, vehicle
export interface NumberCheck { digits: string; total: number; root: number; key: number; fills: number[]; mulank: Rel; bhagyank: Rel; verdict: "great" | "good" | "neutral" | "avoid" }
export function checkNumber(raw: string, p: Profile, missing: number[]): NumberCheck | null {
  const digits = raw.replace(/\D/g, "");
  if (!digits) return null;
  const total = digits.split("").reduce((a, x) => a + Number(x), 0);
  if (!total) return null;
  const root = single(total);
  const mul = view(p.mulank, root), bha = view(p.bhagyank, root);
  const fills = missing.filter((x) => digits.includes(String(x)));
  const verdict = mul === "friend" && bha === "friend" ? "great" : mul === "enemy" && bha === "enemy" ? "avoid"
    : mul === "enemy" || bha === "enemy" ? "neutral" : mul === "friend" || bha === "friend" ? "good" : "neutral";
  return { digits, total, root, key: cheiroKey(total), fills, mulank: mul, bhagyank: bha, verdict };
}

// ------------------------------------------------------------------ compatibility
const GROUP: Record<number, string> = { 1: "A", 5: "A", 7: "A", 2: "B", 4: "B", 8: "B", 3: "C", 6: "C", 9: "C" };
export type Harmony = "mirror" | "natural" | "different";
export const harmony = (a: number, b: number): Harmony => (single(a) === single(b) ? "mirror" : GROUP[single(a)] === GROUP[single(b)] ? "natural" : "different");

export interface Match {
  you: Profile; them: Profile; score: number;
  lp: Harmony; mulank: ReturnType<typeof pair>; bhagyank: ReturnType<typeof pair>; soul?: Harmony; expression?: Harmony;
  yearSync: Harmony;
}
export function match(you: Profile, them: Profile): Match {
  const lp = harmony(you.lifePath.value, them.lifePath.value);
  const mul = pair(you.mulank, them.mulank), bha = pair(you.bhagyank, them.bhagyank);
  const soul = you.name?.soul && them.name?.soul ? harmony(you.name.soul.value, them.name.soul.value) : undefined;
  const expression = you.name && them.name ? harmony(you.name.expression.value, them.name.expression.value) : undefined;
  const h = (x: Harmony) => (x === "natural" ? 1 : x === "mirror" ? 0.85 : 0.5);
  const parts: [number, number][] = [[h(lp), 35], [mul.score / 5, 30], [bha.score / 5, 20]];
  if (soul) parts.push([h(soul), 15]);
  const w = parts.reduce((a, [, k]) => a + k, 0);
  const score = Math.round((parts.reduce((a, [v, k]) => a + v * k, 0) / w) * 100);
  return { you, them, score, lp, mulank: mul, bhagyank: bha, soul, expression, yearSync: harmony(you.personalYear.value, them.personalYear.value) };
}

// ------------------------------------------------------------------ Kua number (Feng Shui)
export type Dir = "N" | "NE" | "E" | "SE" | "S" | "SW" | "W" | "NW";
export const KUA_DIRS: Record<number, { success: Dir; health: Dir; love: Dir; growth: Dir }> = {
  1: { success: "SE", health: "E", love: "S", growth: "N" },
  2: { success: "NE", health: "W", love: "NW", growth: "SW" },
  3: { success: "S", health: "N", love: "SE", growth: "E" },
  4: { success: "N", health: "S", love: "E", growth: "SE" },
  6: { success: "W", health: "NE", love: "SW", growth: "NW" },
  7: { success: "NW", health: "SW", love: "NE", growth: "W" },
  8: { success: "SW", health: "NW", love: "W", growth: "NE" },
  9: { success: "E", health: "SE", love: "N", growth: "S" },
};
/** Uses the solar year, which starts around 4 February. Kua 5 becomes 2 for men and 8 for women. */
export function kua(dateIso: string, sex: "m" | "f"): { kua: number; group: "East" | "West"; solarYear: number } {
  const [yy, m, d] = dateIso.slice(0, 10).split("-").map(Number);
  const y = m < 2 || (m === 2 && d < 4) ? yy - 1 : yy;
  const r = single(digitSum(y));
  let k = sex === "m" ? single(11 - r) : single(r + 4);
  if (k === 5) k = sex === "m" ? 2 : 8;
  return { kua: k, group: [1, 3, 4, 9].includes(k) ? "East" : "West", solarYear: y };
}
