/**
 * Planets speaking to you (AP-22, DECISIONS D-021, owner feedback 2026-12-15): each planet that is active for a person
 * speaks directly to them, in its own voice and energy, about THEIR life: the years it rules for them (with ages), the
 * period before and the one coming next, Sade Sati, its own moves in the coming weeks, the life area it works on, their
 * stage of life, and what they told us about work and relationships. The spoken words never mention houses, signs or
 * degrees; those reasons stay in `why`.
 *
 * Nothing is claimed to have happened: past periods are described by what such years tend to bring.
 */
import { Blueprint } from "./api";
import { Context, Interest, Relationship, Work } from "./context";
import { Graha } from "./planetVoice";

export type Stage = "student" | "builder" | "householder" | "elder";
export type Area = "work" | "money" | "love" | "home" | "health" | "inner";
export type Role = "main" | "sub" | "sadesati" | "guest";
export type Tense = "past" | "now" | "future";
export const STAGES: Stage[] = ["student", "builder", "householder", "elder"];
export const AREAS: Area[] = ["work", "money", "love", "home", "health", "inner"];
export const ROLES: Role[] = ["main", "sub", "sadesati", "guest"];

/** One planet's voice: every line is written in its own energy and spoken to the person. */
export interface Kit {
  /** How the voice sounds, shown above the words. */
  manner: string;
  sound: string;
  open: Record<"main" | "sub" | "guest", string> & { sadesati?: string };
  stage: Record<Stage, string>;
  /** Its own years in the person's life, with ages. */
  years: (tense: Tense, from: Age, to: Age) => string;
  /** It runs the main period and another planet runs the current stretch inside it. */
  inside: (lord: string, essence: string, until: string) => string;
  /** It runs the current stretch inside another planet's main period. */
  sub: (until: string, mainLord: string, mainEssence: string) => string;
  /** The main period before the current one. */
  before: (lord: string, essence: string, from: Age, to: Age) => string;
  /** The stretch that comes next. */
  next: (lord: string, essence: string, when: string) => string;
  strong?: string;
  weak?: string;
  sadesati?: Record<"rising" | "peak" | "setting", string>;
  area: Record<Area, string>;
  warn: Record<Area, string>;
  work: Record<Exclude<Work, "other">, string>;
  bond: Record<"single" | "together" | "apart", string>;
  move: { ingress: (when: string, where: string) => string; station: (when: string) => string; contact: (when: string, natal: string) => string };
  practice: string;
  close: string;
  /** The planet's core teaching: the law it stands for, told like a sage, so the talk carries real knowledge. */
  wisdom: string;
  /** Spoken links that carry the talk from one thought to the next. */
  bridge: Record<"years" | "push" | "heed" | "go", string>;
}
export type Kits = Partial<Record<Graha, Kit>>;
/** An age as spoken: a number of years, or "birth" for a period that was already running when the person was born. */
export type Age = number | "birth";

export type MovementKind = "call" | "years" | "push" | "heed" | "go";
export interface Movement { kind: MovementKind; title: string; text: string }
export interface Encounter {
  planet: Graha;
  role: Role;
  stage: Stage;
  area: Area;
  age: number;
  manner: string;
  sound: string;
  movements: Movement[];
  /** The astrology behind this message, for people who want it. */
  why: string[];
  /** The whole talk as one flow of paragraphs, in speaking order. */
  speech: string[];
}

/** What each planet's period is about, in plain words, when another planet mentions it. */
export const ESSENCE: Record<string, string> = {
  Sun: "authority, recognition and your own direction",
  Moon: "feelings, home and the tides of the mind",
  Mars: "drive, courage and conflict",
  Mercury: "words, deals, skills and learning",
  Jupiter: "growth, teachers, children and faith",
  Venus: "love, comfort, art and beauty",
  Saturn: "duty, slow work and responsibility",
  Rahu: "hunger, ambition and sudden change",
  Ketu: "letting go, inner work and detachment",
};

const YEAR = 365.2425 * 86400_000;
const DAY = 86400_000;

export function ageAt(birthIso: string, now = new Date()): number {
  const b = new Date(birthIso.slice(0, 10) + "T00:00:00Z");
  return Math.floor((now.getTime() - b.getTime()) / YEAR);
}
const ageOn = (birthIso: string, iso: string) => Math.max(0, ageAt(birthIso, new Date(iso)));
/** Start ages are spoken as "birth" when the period began before the person was born. */
const fromAge = (birthIso: string, iso: string): Age => (iso <= birthIso.slice(0, 10) ? "birth" : ageOn(birthIso, iso));

/** Life stage from age, nudged by what the person told us (a 28-year-old student is still a student). */
export function stageFor(age: number, ctx?: Context | null): Stage {
  if (ctx?.work === "studying" && age < 32) return "student";
  if (ctx?.work === "retired" && age >= 50) return "elder";
  if (age < 25) return "student";
  if (age < 40) return "builder";
  if (age < 60) return "householder";
  return "elder";
}

/** Whole-sign house → the human life area it is spoken of as. */
export const HOUSE_AREA: Record<number, Area> = {
  1: "health", 2: "money", 3: "work", 4: "home", 5: "inner", 6: "health",
  7: "love", 8: "inner", 9: "inner", 10: "work", 11: "money", 12: "inner",
};
/** How a house is spoken of when a planet moves into it. */
const HOUSE_PLAIN: Record<number, string> = {
  1: "you yourself, your body and your direction", 2: "your money, your family and your words", 3: "your effort, your skills and your courage",
  4: "your home and your peace of mind", 5: "your ideas, your children and your studies", 6: "your daily work, your health and your rivals",
  7: "your partner and your partnerships", 8: "change, shared money and what lies hidden", 9: "your luck, your teachers and your beliefs",
  10: "your work and your name in the world", 11: "your income, your friends and your wishes", 12: "rest, expenses and letting go",
};
const INTEREST_AREA: Record<Interest, Area> = {
  career: "work", money: "money", love: "love", health: "health", family: "home", learning: "inner",
};
const AREA_WORDS: Record<Area, string> = {
  work: "work and standing", money: "money and security", love: "love and partnership", home: "home and family",
  health: "health and energy", inner: "inner life and learning",
};
const BOND: Partial<Record<Relationship, "single" | "together" | "apart">> = {
  single: "single", partnered: "together", married: "together", separated: "apart", widowed: "apart",
};
const STRONG = new Set(["exalted", "own", "moolatrikona"]);

function housesOf(data: Blueprint, p: string): number[] {
  const n = data.natal;
  const placed = n.planets[p]?.house;
  const owned = p === "Rahu" || p === "Ketu" ? [] : n.functional_nature[p]?.houses_owned ?? [];
  return Array.from(new Set([placed, ...owned].filter((h): h is number => !!h)));
}

/** The life area the planet works on: the houses it occupies and rules, preferring what the person cares about. */
export function areaFor(data: Blueprint, p: Graha, ctx?: Context | null): { area: Area; houses: number[] } {
  const houses = housesOf(data, p);
  const areas = houses.map((h) => HOUSE_AREA[h]);
  const wanted = (ctx?.interests ?? []).map((i) => INTEREST_AREA[i]);
  const area = wanted.find((a) => areas.includes(a)) ?? areas[0] ?? "inner";
  return { area, houses };
}

/** Which planets come to this person now, and in which role. Saturn comes first during Sade Sati. */
export function visitors(data: Blueprint): { planet: Graha; role: Role }[] {
  const d = data.transits.active_dasha;
  const out: { planet: Graha; role: Role }[] = [];
  const add = (p: string | undefined, role: Role) => {
    if (p && !out.some((x) => x.planet === p)) out.push({ planet: p as Graha, role });
  };
  if (data.transits.sade_sati?.phase && !/ends/i.test(data.transits.sade_sati.phase)) add("Saturn", "sadesati");
  add(d.antardasha?.lord, "sub");
  add(d.mahadasha?.lord, "main");
  return out;
}

const month = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
const day = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
const ord = (n: number) => `${n}${n % 10 === 1 && n !== 11 ? "st" : n % 10 === 2 && n !== 12 ? "nd" : n % 10 === 3 && n !== 13 ? "rd" : "th"}`;

/** The planet's own move in the coming weeks, if the transit scanner found one. */
function nextMove(data: Blueprint, p: Graha, kit: Kit, now: Date): { text: string; why: string } | null {
  const t = now.getTime();
  const e = data.upcoming
    .filter((x) => x.title.startsWith(`${p} `) && ["ingress", "station", "conjunction", "aspect"].includes(x.type))
    .filter((x) => { const at = new Date(x.exact_utc).getTime(); return at >= t - DAY && at - t <= 75 * DAY; })
    .sort((a, b) => a.exact_utc.localeCompare(b.exact_utc))[0];
  if (!e) return null;
  const when = day(e.exact_utc);
  let text = "";
  if (e.type === "ingress") {
    const h = Number(/your (\d+)(st|nd|rd|th) house/.exec(e.title)?.[1]);
    if (!h || !HOUSE_PLAIN[h]) return null;
    text = kit.move.ingress(when, HOUSE_PLAIN[h]);
  } else if (e.type === "station") text = kit.move.station(when);
  else {
    const natal = /natal (\w+)/.exec(e.title)?.[1];
    if (!natal) return null;
    text = kit.move.contact(when, natal === p ? "I myself" : natal);
  }
  return { text, why: `${e.title} (${e.exact_utc.slice(0, 10)}).` };
}

export function buildEncounter(
  kits: Kits, data: Blueprint, planet: Graha, role: Role, ctx?: Context | null, now = new Date(),
): Encounter | null {
  const k = kits[planet];
  if (!k) return null;
  const birth = data.natal.birth.local_iso;
  const age = ageAt(birth, now);
  const stage = stageFor(age, ctx);
  const { area, houses } = areaFor(data, planet, ctx);
  const d = data.transits.active_dasha;
  const md = d.mahadasha, ad = d.antardasha;
  const mds = data.natal.dashas?.mahadashas ?? [];
  const t = now.toISOString();
  const curIdx = mds.findIndex((m) => m.start <= t && t < m.end);
  const cur = mds[curIdx];
  const why: string[] = [];

  // 1. The call
  const open = (role === "sadesati" && k.open.sadesati) || k.open[role === "sadesati" ? "sub" : role];
  const name = data.natal.name?.trim().split(/\s+/)[0];
  const call = `${name ? `${name}. ` : ""}${open}\n\n${k.stage[stage]}\n\n${k.wisdom}`;

  // 2. Your years: the timeline from this planet's point of view
  const years: string[] = [];
  const own = mds.find((m) => m.lord === planet && ageOn(birth, m.end) > 0 && ageOn(birth, m.start) < 100);
  if (md?.lord === planet && cur) {
    years.push(k.years("now", fromAge(birth, cur.start), ageOn(birth, cur.end)));
    const prev = mds[curIdx - 1];
    if (prev && ageOn(birth, prev.end) > 0) years.push(k.before(prev.lord, ESSENCE[prev.lord], fromAge(birth, prev.start), ageOn(birth, prev.end)));
    if (ad && ad.lord !== planet) years.push(k.inside(ad.lord, ESSENCE[ad.lord], month(ad.end)));
    why.push(`${planet} Mahadasha from ${cur.start.slice(0, 10)} to ${cur.end.slice(0, 10)} (age ${ageOn(birth, cur.start)} to ${ageOn(birth, cur.end)})${prev ? `, after ${prev.lord} Mahadasha` : ""}.`);
  } else if (ad?.lord === planet && md) {
    years.push(k.sub(month(ad.end), md.lord, ESSENCE[md.lord]));
    why.push(`${planet} Antardasha within ${md.lord} Mahadasha, until ${ad.end.slice(0, 10)}.`);
    if (own && own !== cur) {
      const tense: Tense = own.end <= t ? "past" : "future";
      years.push(k.years(tense, fromAge(birth, own.start), ageOn(birth, own.end)));
    }
  } else if (own) {
    const tense: Tense = own.end <= t ? "past" : own.start > t ? "future" : "now";
    years.push(k.years(tense, fromAge(birth, own.start), ageOn(birth, own.end)));
    why.push(`${planet} Mahadasha: ${own.start.slice(0, 10)} to ${own.end.slice(0, 10)} (age ${ageOn(birth, own.start)} to ${ageOn(birth, own.end)}).`);
  }
  if (planet === "Saturn" && k.sadesati && data.transits.sade_sati?.phase) {
    const ph = data.transits.sade_sati.phase.toLowerCase();
    const key = ph.includes("rising") ? "rising" : ph.includes("peak") ? "peak" : ph.includes("setting") ? "setting" : null;
    if (key) { years.push(k.sadesati[key]); why.push(`${data.transits.sade_sati.phase}.`); }
  }
  // the next stretch, if this planet runs the current main period or sub-period
  if ((md?.lord === planet || ad?.lord === planet) && cur && ad) {
    const subs = cur.sub ?? [];
    const i = subs.findIndex((s) => s.start <= t && t < s.end);
    const nx = i >= 0 ? subs[i + 1] : undefined;
    const after = nx ?? mds[curIdx + 1];
    if (after && after.lord !== planet) years.push(k.next(after.lord, ESSENCE[after.lord], month(after.start)));
    else if (after && nx && subs[i + 2]) years.push(k.next(subs[i + 2].lord, ESSENCE[subs[i + 2].lord], month(subs[i + 2].start)));
  }

  // 3. What it wants from you
  const pl = data.natal.planets[planet];
  const push: string[] = [];
  if (pl && STRONG.has(pl.dignity) && k.strong) { push.push(k.strong); why.push(`${planet} is ${pl.dignity} at birth.`); }
  else if (pl && pl.dignity === "debilitated" && k.weak) { push.push(k.weak); why.push(`${planet} is debilitated at birth${pl.neechabhanga?.length ? " (with cancellation)" : ""}.`); }
  push.push(k.area[area]);
  if (ctx?.work && ctx.work !== "other") push.push(k.work[ctx.work]);
  const bond = ctx?.relationship ? BOND[ctx.relationship] : undefined;
  if (bond && (area === "love" || area === "home" || ctx?.interests?.includes("love"))) push.push(k.bond[bond]);

  // 4. Heed this, and its own next move
  const heed = [k.warn[area]];
  const mv = nextMove(data, planet, k, now);
  if (mv) { heed.push(mv.text); why.push(mv.why); }

  why.push(
    houses.length
      ? `${planet} occupies or rules your ${houses.map(ord).join(" and ")} house${houses.length > 1 ? "s" : ""}, read here as ${AREA_WORDS[area]}.`
      : `Read here through ${AREA_WORDS[area]}.`,
    `Spoken to someone aged ${age} (${stage} stage)${ctx?.work || ctx?.relationship ? ", using what you told us" : ""}.`,
    "Traditional symbolism in the planet's own voice, offered for reflection. It does not predict events.",
  );
  const movements: Movement[] = [
    { kind: "call", title: "Hear me", text: call },
    ...(years.length ? [{ kind: "years" as const, title: "Your years", text: years.join("\n\n") }] : []),
    { kind: "push", title: "What I want from you", text: push.join("\n\n") },
    { kind: "heed", title: "Heed this", text: heed.join("\n\n") },
    { kind: "go", title: "Now go", text: `${k.practice}\n\n${k.close}` },
  ];
  // One continuous talk: each new thought opens with the planet's own spoken link.
  const lead = (kind: MovementKind, text: string) => {
    const b = kind === "years" || kind === "push" || kind === "heed" || kind === "go" ? k.bridge[kind] : "";
    return b ? `${b} ${text}` : text;
  };
  const speech = movements.flatMap((m) => lead(m.kind, m.text).split("\n\n"));
  return { planet, role, stage, area, age, manner: k.manner, sound: k.sound, movements, why, speech };
}

/** Plain text of an encounter, in speaking order (for captions, recording and tests). */
export const encounterText = (e: Encounter) => e.speech.join("\n\n");
