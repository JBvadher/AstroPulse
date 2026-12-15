/**
 * Rules for the planets' voices (AP-22, D-021), checked for every planet, role, life stage, life area, work and
 * relationship answer: the spoken words carry no chart jargon, no guarantees and no fear words, use the person's own
 * timeline, and change with the person. Run with `npm test`. Made-up charts only.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { AREAS, HOUSE_AREA, ROLES, STAGES, ageAt, areaFor, buildEncounter, encounterText, stageFor, visitors } from "../src/lib/encounter";
import { EN } from "../src/lib/encounters/en";
import type { Blueprint, UpcomingEvent } from "../src/lib/api";
import type { Context } from "../src/lib/context";
import type { Graha } from "../src/lib/planetVoice";

const NOW = new Date("2026-12-15T12:00:00Z");
const ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"];
const YEARS: Record<string, number> = { Ketu: 7, Venus: 20, Sun: 6, Moon: 10, Mars: 7, Rahu: 18, Jupiter: 16, Saturn: 19, Mercury: 17 };

/** A made-up chart whose current main period is `md` (started `into` years ago), with Vimshottari sub-periods. */
function chart(birth: string, md: Graha, opts: { into?: number; houses?: Partial<Record<Graha, number>>; dignity?: Partial<Record<Graha, string>>; sade?: string | null; upcoming?: Partial<UpcomingEvent>[] } = {}): Blueprint {
  const DAY = 86400_000, Y = 365.2425 * DAY;
  const i0 = ORDER.indexOf(md);
  const start0 = NOW.getTime() - (opts.into ?? 3) * Y;
  const mds = [] as { lord: string; start: string; end: string; sub: { lord: string; start: string; end: string }[] }[];
  // two periods before, the current one, and the rest after
  let s = start0 - YEARS[ORDER[(i0 + 7) % 9]] * Y - YEARS[ORDER[(i0 + 8) % 9]] * Y;
  for (let k = -2; k < 7; k++) {
    const lord = ORDER[(i0 + k + 9) % 9], len = YEARS[lord] * Y;
    const sub = [] as { lord: string; start: string; end: string }[];
    let ss = s;
    for (let j = 0; j < 9; j++) {
      const sl = ORDER[(ORDER.indexOf(lord) + j) % 9], sLen = len * YEARS[sl] / 120;
      sub.push({ lord: sl, start: new Date(ss).toISOString(), end: new Date(ss + sLen).toISOString() });
      ss += sLen;
    }
    mds.push({ lord, start: new Date(s).toISOString(), end: new Date(s + len).toISOString(), sub });
    s += len;
  }
  const t = NOW.toISOString();
  const cur = mds.find((m) => m.start <= t && t < m.end)!;
  const ad = cur.sub.find((x) => x.start <= t && t < x.end)!;
  const planets: Record<string, { house: number; dignity: string; neechabhanga?: string[] }> = {};
  for (const g of ORDER) planets[g] = { house: opts.houses?.[g as Graha] ?? 1, dignity: opts.dignity?.[g as Graha] ?? "neutral" };
  return {
    natal: { birth: { local_iso: birth, timezone: "Asia/Kolkata", place: null, latitude: 0, longitude: 0 }, planets, functional_nature: {}, dashas: { mahadashas: mds } } as never,
    transits: { as_of: t, planets: {}, sade_sati: opts.sade ? { phase: opts.sade } : null, active_dasha: { mahadasha: { lord: cur.lord, start: cur.start, end: cur.end }, antardasha: ad } },
    upcoming: (opts.upcoming ?? []) as UpcomingEvent[],
  } as Blueprint;
}

const JARGON = /\b(house|houses|rashi|lagna|ascendant|dasha|mahadasha|antardasha|nakshatra|degree|degrees|retrograde|combust|exalted|debilitated|conjunct|aspect|transit|kakshya)\b|\b\d+(st|nd|rd|th)\b|undefined|NaN/i;
const PROMISE = /\b(guarantee|guaranteed|definitely|certainly will|for sure|never fail)\b/i;
const FEAR = /\b(disaster|doom|death|die|curse on you|punish you|bad luck|danger)\b/i;

test("age and life stage", () => {
  assert.equal(ageAt("2001-12-16T06:00:00", NOW), 24);
  assert.equal(ageAt("2001-12-15T06:00:00", NOW), 25);
  assert.equal(stageFor(19), "student");
  assert.equal(stageFor(30), "builder");
  assert.equal(stageFor(30, { work: "studying" }), "student");
  assert.equal(stageFor(47), "householder");
  assert.equal(stageFor(55, { work: "retired" }), "elder");
  assert.equal(stageFor(70), "elder");
  for (let h = 1; h <= 12; h++) assert.ok(AREAS.includes(HOUSE_AREA[h]));
});

test("visitors: Saturn first in Sade Sati, then the sub-period, then the main period", () => {
  const c = chart("1990-01-01T06:00:00", "Mars", { into: 1, sade: "Sade Sati – peak phase (2 of 3)" });
  const v = visitors(c).map((x) => `${x.planet}:${x.role}`);
  assert.equal(v[0], "Saturn:sadesati");
  assert.ok(v.includes("Mars:main"));
  assert.ok(!visitors(chart("1990-01-01T06:00:00", "Mars", { sade: "Sade Sati ends" })).some((x) => x.role === "sadesati"));
});

test("the main-period voice speaks the person's own timeline", () => {
  const c = chart("1990-01-01T06:00:00", "Mars", { into: 2 });
  const e = buildEncounter(EN, c, "Mars", "main", null, NOW)!;
  const text = encounterText(e);
  assert.match(text, /I took command of your years at 34\. I hold them until you are 41\./);
  assert.match(text, /Before me, Moon held your years from 24 to 34/);
  assert.match(text, /Inside my years, \w+ holds this stretch until [A-Z][a-z]{2} 20\d\d/);
  assert.match(text, /takes the next stretch/);
});

test("the same planet says different things to different people", () => {
  const a = encounterText(buildEncounter(EN, chart("2005-03-01T06:00:00", "Mars", { houses: { Mars: 10 } }), "Mars", "main", { work: "studying", relationship: "single" }, NOW)!);
  const b = encounterText(buildEncounter(EN, chart("1975-03-01T06:00:00", "Mars", { houses: { Mars: 7 }, dignity: { Mars: "exalted" } }), "Mars", "main", { work: "business", relationship: "married" }, NOW)!);
  assert.notEqual(a, b);
  assert.match(a, /syllabus/);
  assert.match(b, /business/);
  assert.match(b, /stand strong in you/);
  assert.match(b, /shield, not a storm/);
});

test("one continuous talk: the person's name, the planet's teaching, no section titles", () => {
  const c = chart("1990-01-01T06:00:00", "Saturn", { into: 4 });
  (c.natal as { name: string | null }).name = "Asha Rao";
  const e = buildEncounter(EN, c, "Saturn", "main", null, NOW)!;
  assert.ok(e.speech[0].startsWith("Asha. Sit. Be still."));
  const text = encounterText(e);
  assert.match(text, /I am the law that every action returns/);
  assert.match(text, /Now let me open your ledger\. I took your years at/);
  assert.doesNotMatch(text, /Hear me|Your years|What I want from you|Heed this|Now go\n/);
  assert.ok(e.speech.every((p) => p.trim().length > 0));
});

test("Sade Sati phase and the planet's own coming move are spoken", () => {
  const ev = (title: string, type: string, days: number) => ({ id: title, type, title, summary: "", severity: 6, tags: [], exact_utc: new Date(NOW.getTime() + days * 86400_000).toISOString() });
  const c = chart("1980-06-01T06:00:00", "Venus", { sade: "Sade Sati – setting phase (3 of 3)", upcoming: [ev("Saturn enters Aries – your 10th house", "ingress", 20), ev("Saturn casts its 10th aspect on natal Jupiter (1° Leo)", "aspect", 90)] });
  const text = encounterText(buildEncounter(EN, c, "Saturn", "sadesati", null, NOW)!);
  assert.match(text, /last part of my passage/);
  assert.match(text, /my weight shifts onto your work and your name in the world/);
  assert.doesNotMatch(text, /Jupiter stood/, "events beyond 75 days are left out");
});

test("every voice holds the rules for every role, stage, area and answer", () => {
  const births: Record<string, string> = { student: "2006-05-01T06:00:00", builder: "1994-05-01T06:00:00", householder: "1979-05-01T06:00:00", elder: "1950-05-01T06:00:00" };
  const houseOf: Record<string, number> = { work: 10, money: 2, love: 7, home: 4, health: 1, inner: 9 };
  const ctxs: (Context | null)[] = [null, { work: "employed", relationship: "married", interests: ["love"] }, { work: "business", relationship: "single" },
    { work: "seeking", relationship: "separated", interests: ["family"] }, { work: "retired", relationship: "widowed" }, { work: "studying", relationship: "partnered" }];
  let n = 0;
  for (const planet of ORDER as Graha[]) {
    const k = EN[planet];
    assert.ok(k, `${planet} has a voice`);
    for (const stage of STAGES) for (const area of AREAS) for (const role of ROLES) for (const md of [planet, (planet === "Sun" ? "Moon" : "Sun") as Graha]) {
      const ctx = ctxs[n++ % ctxs.length];
      const c = chart(births[stage], md, { houses: { [planet]: houseOf[area] }, dignity: { [planet]: n % 3 === 0 ? "exalted" : n % 3 === 1 ? "debilitated" : "neutral" }, sade: planet === "Saturn" && role === "sadesati" ? "Sade Sati – rising phase (1 of 3)" : null });
      const e = buildEncounter(EN, c, planet, role, ctx, NOW)!;
      const text = encounterText(e);
      const where = `${planet} ${role} ${stage} ${area} md=${md} ctx=${JSON.stringify(ctx)}`;
      if (ctx?.interests?.length) assert.ok(AREAS.includes(e.area)); else assert.equal(e.area, area, where);
      assert.doesNotMatch(text, JARGON, `chart jargon in ${where}`);
      assert.doesNotMatch(text, PROMISE, `a promise in ${where}`);
      assert.doesNotMatch(text, FEAR, `fear words in ${where}`);
      if (e.stage === "student" && ctx?.work !== "retired") assert.doesNotMatch(text, /grandchild|your children|retire/i, `stage slip in ${where}`);
      assert.ok(e.movements.length >= 4, where);
      const d = c.transits.active_dasha;
      if (d.mahadasha.lord === planet || d.antardasha.lord === planet) assert.ok(e.movements.some((m) => m.kind === "years"), `timeline missing in ${where}`);
      assert.ok(text.length > 600 && text.length < 4800, `length ${text.length} in ${where}`);
    }
  }
});
