/**
 * Rules for planet encounters (AP-22, D-021), checked for every planet, role, life stage and life area we have
 * scripts for: no chart jargon in the spoken words, no guarantees or fear, no life-stage slips, and sources present.
 * Run with `npm test` (bundled by esbuild, run by node:test). Made-up charts only.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { AREAS, HOUSE_AREA, ROLES, STAGES, ageAt, areaFor, buildEncounter, encounterText, stageFor, visitors } from "../src/lib/encounter";
import { EN } from "../src/lib/encounters/en";
import type { Blueprint } from "../src/lib/api";
import type { Graha } from "../src/lib/planetVoice";

function chart(birth: string, placements: Partial<Record<Graha, number>>, owned: Partial<Record<Graha, number[]>> = {}, sade = false): Blueprint {
  const planets: Record<string, { house: number }> = {};
  const fn: Record<string, { nature: string; houses_owned: number[]; tags: string[] }> = {};
  for (const [p, h] of Object.entries(placements)) planets[p] = { house: h! };
  for (const [p, hs] of Object.entries(owned)) fn[p] = { nature: "Neutral", houses_owned: hs!, tags: [] };
  return {
    natal: { birth: { local_iso: birth, timezone: "Asia/Kolkata", place: null, latitude: 0, longitude: 0 }, planets, functional_nature: fn } as never,
    transits: {
      as_of: "2026-12-15", planets: {}, sade_sati: sade ? { phase: "peak" } : null,
      active_dasha: { mahadasha: { lord: "Sun", start: "2022-01-01", end: "2028-01-01" }, antardasha: { lord: "Saturn", start: "2026-06-01", end: "2027-06-01" } },
    },
    upcoming: [],
  } as Blueprint;
}

const NOW = new Date("2026-12-15T12:00:00Z");
const JARGON = /\b(house|houses|rashi|lagna|ascendant|dasha|mahadasha|antardasha|nakshatra|degree|degrees|retrograde|combust|exalted|debilitated|conjunct|aspect|transit)\b|\b\d+(st|nd|rd|th)\b/i;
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
});

test("life area follows the planet's houses and prefers the person's interests", () => {
  const c = chart("1990-01-01T06:00:00", { Saturn: 10 }, { Saturn: [7, 8] });
  assert.equal(areaFor(c, "Saturn").area, "work");
  assert.equal(areaFor(c, "Saturn", { interests: ["love"] }).area, "love");
  assert.equal(areaFor(c, "Saturn", { interests: ["health"] }).area, "work");
  for (let h = 1; h <= 12; h++) assert.ok(AREAS.includes(HOUSE_AREA[h]));
});

test("visitors: Saturn first in Sade Sati, then sub-period, then main period", () => {
  assert.deepEqual(visitors(chart("1990-01-01T06:00:00", {}, {}, true)).map((v) => [v.planet, v.role]), [["Saturn", "sadesati"], ["Sun", "main"]]);
  assert.deepEqual(visitors(chart("1990-01-01T06:00:00", {})).map((v) => v.role), ["sub", "main"]);
});

test("every script holds the rules for every role, stage and area", () => {
  const births: Record<string, string> = { student: "2006-05-01T06:00:00", builder: "1994-05-01T06:00:00", householder: "1979-05-01T06:00:00", elder: "1950-05-01T06:00:00" };
  const houseOf: Record<string, number> = { work: 10, money: 2, love: 7, home: 4, health: 1, inner: 9 };
  for (const [planet, s] of Object.entries(EN) as [Graha, NonNullable<(typeof EN)[Graha]>][]) {
    assert.ok(s.stories.length > 0, `${planet} has a story`);
    for (const st of s.stories) assert.ok(st.source.length > 10, `${planet}/${st.id} names its source`);
    for (const stage of STAGES) for (const area of AREAS) for (const role of ROLES) {
      const c = chart(births[stage], { [planet]: houseOf[area] }, {});
      const e = buildEncounter(EN, c, planet, role, null, NOW)!;
      assert.equal(e.stage, stage);
      assert.equal(e.area, area);
      assert.equal(e.movements.length, 5);
      const text = encounterText(e);
      const where = `${planet} ${role} ${stage} ${area}`;
      assert.doesNotMatch(text, JARGON, `chart jargon in ${where}`);
      assert.doesNotMatch(text, PROMISE, `a promise in ${where}`);
      assert.doesNotMatch(text, FEAR, `fear words in ${where}`);
      if (stage === "student") assert.doesNotMatch(text, /grandchild|retire|your children/i, `stage slip in ${where}`);
      if (role === "sadesati" && planet !== "Saturn") assert.ok(text.startsWith(s.arrival.sub), "non-Saturn falls back to sub");
      assert.ok(e.why.some((w) => w.startsWith("Story:")), `why names the source in ${where}`);
      assert.ok(text.length > 1200 && text.length < 4200, `length ${text.length} in ${where}`);
    }
  }
});
