/**
 * Planet encounters (AP-22, DECISIONS D-021). Each planet that is active for a person speaks to them in five movements:
 * arrival, recognition of their life stage and current chapter, a story from its own life, the teaching, and a farewell.
 * The chart only decides which planet comes, in which role, and which life area it speaks to; the spoken words never
 * mention houses, signs, degrees or periods. Those reasons stay in `why`, shown on request.
 *
 * Scripts are fixed text (one file per language) so they can be recorded once with a studio voice and served as static
 * audio: no per-listen cost and nothing about the person is sent anywhere.
 */
import { Blueprint } from "./api";
import { Context, Interest } from "./context";
import { Graha } from "./planetVoice";

export type Stage = "student" | "builder" | "householder" | "elder";
export type Area = "work" | "money" | "love" | "home" | "health" | "inner";
export type Role = "main" | "sub" | "sadesati" | "guest";
export const STAGES: Stage[] = ["student", "builder", "householder", "elder"];
export const AREAS: Area[] = ["work", "money", "love", "home", "health", "inner"];
export const ROLES: Role[] = ["main", "sub", "sadesati", "guest"];

export interface Story {
  id: string;
  title: string;
  /** Told by the planet as its own memory. Paragraphs separated by a blank line. */
  text: string;
  /** What the story teaches, in the planet's voice. */
  lesson: string;
  /** Where the story comes from, labelled honestly (Purana, epic, or folk tradition). */
  source: string;
  /** Life areas this story speaks to best; the first story is the default. */
  fits: Area[];
}

export interface Script {
  /** Ambient sound bed id (see the player). */
  sound: string;
  /** Opening lines by role. Roles without text fall back to "sub". */
  arrival: Partial<Record<Role, string>> & { sub: string; guest: string };
  /** What the planet recognises in someone at this stage of life. */
  stage: Record<Stage, string>;
  /** What the planet sees as the current chapter. */
  area: Record<Area, string>;
  stories: Story[];
  /** What it asks of you, by life area. */
  ask: Record<Area, string>;
  /** One line tuned to the stage of life. */
  stageAsk: Record<Stage, string>;
  question: string;
  practice: string;
  goodbye: string;
}

export type Scripts = Partial<Record<Graha, Script>>;

export type MovementKind = "arrival" | "recognition" | "story" | "teaching" | "farewell";
export interface Movement { kind: MovementKind; title: string; text: string }
export interface Encounter {
  planet: Graha;
  role: Role;
  stage: Stage;
  area: Area;
  sound: string;
  storyId: string;
  movements: Movement[];
  /** The astrology and the sources behind this encounter, for people who want them. */
  why: string[];
}

const YEAR = 365.2425 * 86400_000;

/** Age in whole years from the birth's local date. */
export function ageAt(birthIso: string, now = new Date()): number {
  const b = new Date(birthIso.slice(0, 10) + "T00:00:00Z");
  return Math.floor((now.getTime() - b.getTime()) / YEAR);
}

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
const INTEREST_AREA: Record<Interest, Area> = {
  career: "work", money: "money", love: "love", health: "health", family: "home", learning: "inner",
};
const AREA_WORDS: Record<Area, string> = {
  work: "work and standing", money: "money and security", love: "love and partnership", home: "home and family",
  health: "health and energy", inner: "inner life and learning",
};

function housesOf(data: Blueprint, p: string): number[] {
  const n = data.natal;
  const placed = n.planets[p]?.house;
  const owned = p === "Rahu" || p === "Ketu" ? [] : n.functional_nature[p]?.houses_owned ?? [];
  return Array.from(new Set([placed, ...owned].filter((h): h is number => !!h)));
}

/** The life area the planet speaks to: the houses it occupies and rules, preferring what the person cares about. */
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
  if (data.transits.sade_sati) add("Saturn", "sadesati");
  add(d.antardasha?.lord, "sub");
  add(d.mahadasha?.lord, "main");
  return out;
}

const ord = (n: number) => `${n}${n % 10 === 1 && n !== 11 ? "st" : n % 10 === 2 && n !== 12 ? "nd" : n % 10 === 3 && n !== 13 ? "rd" : "th"}`;

export function buildEncounter(
  scripts: Scripts, data: Blueprint, planet: Graha, role: Role, ctx?: Context | null, now = new Date(),
): Encounter | null {
  const s = scripts[planet];
  if (!s) return null;
  const age = ageAt(data.natal.birth.local_iso, now);
  const stage = stageFor(age, ctx);
  const { area, houses } = areaFor(data, planet, ctx);
  const story = s.stories.find((x) => x.fits.includes(area)) ?? s.stories[0];
  const arrival = s.arrival[role] ?? s.arrival.sub;
  const movements: Movement[] = [
    { kind: "arrival", title: "Arrival", text: arrival },
    { kind: "recognition", title: "What I see", text: `${s.stage[stage]}\n\n${s.area[area]}` },
    { kind: "story", title: story.title, text: story.text },
    { kind: "teaching", title: "What I ask of you", text: `${story.lesson}\n\n${s.ask[area]} ${s.stageAsk[stage]}` },
    { kind: "farewell", title: "Before I go", text: `${s.question}\n\n${s.practice}\n\n${s.goodbye}` },
  ];
  const d = data.transits.active_dasha;
  const roleWhy: Record<Role, string> = {
    main: `${planet} runs your main period (Mahadasha)${d.mahadasha ? ` until ${d.mahadasha.end.slice(0, 10)}` : ""}.`,
    sub: `${planet} runs your current sub-period (Antardasha)${d.antardasha ? ` until ${d.antardasha.end.slice(0, 10)}` : ""}.`,
    sadesati: `Saturn is passing near your natal Moon (Sade Sati${data.transits.sade_sati ? `, ${data.transits.sade_sati.phase}` : ""}).`,
    guest: `You chose to hear from ${planet}.`,
  };
  const why = [
    roleWhy[role],
    houses.length
      ? `It occupies or rules your ${houses.map(ord).join(" and ")} house${houses.length > 1 ? "s" : ""}, read here as ${AREA_WORDS[area]}.`
      : `It is read here through ${AREA_WORDS[area]}.`,
    `Spoken to someone in the "${stage}" stage of life (from your age${ctx?.work ? " and what you told us" : ""}).`,
    `Story: ${story.source}.`,
    "Traditional symbolism, offered for reflection; it does not predict events.",
  ];
  return { planet, role, stage, area, sound: s.sound, storyId: story.id, movements, why };
}

/** Plain text of an encounter, in speaking order (for captions, recording and tests). */
export const encounterText = (e: Encounter) => e.movements.map((m) => m.text).join("\n\n");
