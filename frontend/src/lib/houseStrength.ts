/**
 * Strengths across the 12 life areas (AP-12): transparent traditional indicators, shown as qualitative labels, never a
 * ranking of a person's worth or destiny and never a single score.
 *
 * Method (Parashari, whole-sign houses from the Lagna; documented in DECISIONS D-020):
 *   1. Sarvashtakavarga bindus of the house's sign: 30 or more counts as support, below 25 as a challenge (28 is the
 *      average of 337 / 12; the same thresholds the transit tables use).
 *   2. The house lord's dignity: exalted, moolatrikona or own sign supports; debilitated without cancellation, or
 *      combust, challenges.
 *   3. Where the house lord sits: in an angle (1, 4, 7, 10) or trine (5, 9) supports; in 6, 8 or 12 challenges, except
 *      when the house is itself 6, 8 or 12 (the classical Viparita idea), which is left neutral.
 *   4. Planets in the house: a natural benefic (Jupiter, Venus, Mercury, Moon) supports; a natural malefic (Saturn, Mars,
 *      Rahu, Ketu, Sun) challenges, except in the growth houses 3, 6, 10 and 11 where tradition counts it as support.
 * Two or more net supports read "well supported", two or more net challenges "asks for more effort", anything else
 * "mixed". Aspects, divisional charts and dashas are not included; the label says what the birth chart offers by
 * itself, and timing lives on the Now tab.
 */
import { Natal } from "./api";
import { ord } from "./insights";

export const SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"];
const BENEFIC = new Set(["Jupiter", "Venus", "Mercury", "Moon"]);
const GROWTH = new Set([3, 6, 10, 11]);
const DUSTHANA = new Set([6, 8, 12]);
const GOOD_SEAT = new Set([1, 4, 5, 7, 9, 10]);

export const AREA_NAME: Record<number, string> = {
  1: "You and your health", 2: "Money and family", 3: "Effort and skills", 4: "Home and peace of mind",
  5: "Ideas, children and studies", 6: "Daily work and health habits", 7: "Partnerships", 8: "Change and shared money",
  9: "Luck, learning and travel", 10: "Career and reputation", 11: "Income and friends", 12: "Rest, expenses and abroad",
};

export type HouseLabel = "supported" | "mixed" | "effort";
export interface Signal { good: boolean; text: string }
export interface HouseStrength { house: number; area: string; sign: string; sav: number; lord: string; label: HouseLabel; signals: Signal[] }

export const LABEL_TEXT: Record<HouseLabel, string> = { supported: "Well supported", mixed: "Mixed", effort: "Asks for more effort" };

export function houseStrengths(natal: Natal): HouseStrength[] {
  const out: HouseStrength[] = [];
  for (let h = 1; h <= 12; h++) {
    const sign = (natal.lagna.sign_index + h - 1) % 12;
    const sav = natal.ashtakavarga.sav[sign];
    const lord = SIGN_LORD[sign];
    const lp = natal.planets[lord];
    const signals: Signal[] = [];
    if (sav >= 30) signals.push({ good: true, text: `${sav} Ashtakavarga bindus (28 is average)` });
    else if (sav < 25) signals.push({ good: false, text: `${sav} Ashtakavarga bindus (28 is average)` });
    if (lp) {
      if (["exalted", "moolatrikona", "own"].includes(lp.dignity)) signals.push({ good: true, text: `its lord ${lord} is ${lp.dignity === "own" ? "in its own sign" : lp.dignity}` });
      else if (lp.dignity === "debilitated" && !lp.neechabhanga?.length) signals.push({ good: false, text: `its lord ${lord} is debilitated` });
      if (lp.combust) signals.push({ good: false, text: `its lord ${lord} is combust (very close to the Sun)` });
      if (GOOD_SEAT.has(lp.house)) signals.push({ good: true, text: `its lord ${lord} sits in the ${ord(lp.house)} house, an angle or trine` });
      else if (DUSTHANA.has(lp.house) && !DUSTHANA.has(h)) signals.push({ good: false, text: `its lord ${lord} sits in the ${ord(lp.house)} house, a difficult house` });
    }
    for (const [p, v] of Object.entries(natal.planets)) {
      if (v.house !== h) continue;
      if (BENEFIC.has(p)) signals.push({ good: true, text: `${p}, a natural benefic, sits here` });
      else if (GROWTH.has(h)) signals.push({ good: true, text: `${p} sits here; tradition counts a hard planet in a growth house as strength` });
      else signals.push({ good: false, text: `${p}, a natural malefic, sits here` });
    }
    const net = signals.reduce((a, s) => a + (s.good ? 1 : -1), 0);
    const label: HouseLabel = net >= 2 ? "supported" : net <= -2 ? "effort" : "mixed";
    out.push({ house: h, area: AREA_NAME[h], sign: ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"][sign], sav, lord, label, signals });
  }
  return out;
}
