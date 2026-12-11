/** Uplifting, chart-specific text. Every line is derived from the person's real chart data. */
import { Blueprint, Natal } from "./api";

const SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];

export const LAGNA: Record<string, { gift: string; path: string }> = {
  Aries: { gift: "a pioneer's courage and the instinct to start what others only talk about", path: "lead from the front and turn bold ideas into action" },
  Taurus: { gift: "steady patience, an eye for beauty and a talent for building lasting value", path: "grow things slowly and beautifully until they cannot be shaken" },
  Gemini: { gift: "a quick, curious mind and a natural gift with words and people", path: "connect ideas and people, and learn something new every season" },
  Cancer: { gift: "deep emotional intelligence and the power to make anyone feel at home", path: "nurture people and projects until they flourish" },
  Leo: { gift: "warmth, dignity and a presence that lights up a room", path: "create, lead generously and let your heart be seen" },
  Virgo: { gift: "precision, practical wisdom and a quiet drive to make things better", path: "refine, heal and serve with skill" },
  Libra: { gift: "grace, fairness and a gift for partnership and harmony", path: "bring people and ideas into balance" },
  Scorpio: { gift: "remarkable depth, resilience and the power to transform", path: "go deep, master what others avoid and rise renewed" },
  Sagittarius: { gift: "optimism, faith and a hunger for meaning and adventure", path: "explore, teach and aim your arrow at the highest truth" },
  Capricorn: { gift: "discipline, ambition and the patience to climb any mountain", path: "build structures that outlast you" },
  Aquarius: { gift: "original thinking and a heart for the collective good", path: "innovate and lift whole communities" },
  Pisces: { gift: "compassion, imagination and a strong intuitive connection", path: "dream, heal and create from a place of spirit" },
};

export const NAKSHATRA: Record<string, string> = {
  Ashwini: "the healer's speed: you bring quick help and fresh starts",
  Bharani: "the power to carry big responsibilities and bring things to birth",
  Krittika: "a sharp, purifying fire that cuts through confusion",
  Rohini: "the Moon's favourite home: charm, creativity and the ability to make things grow",
  Mrigashira: "a gentle, searching mind that is always finding something beautiful",
  Ardra: "the storm that clears the air: brilliance born from intensity",
  Punarvasu: "the gift of renewal: you always find your way back to the light",
  Pushya: "the most nourishing nakshatra: you strengthen everyone you care for",
  Ashlesha: "deep perception and a mystic's grasp of hidden currents",
  Magha: "royal dignity and a strong link to your ancestors' blessings",
  "Purva Phalguni": "joy, creativity and a talent for enjoying and sharing life",
  "Uttara Phalguni": "loyalty and generosity: you are the friend people rely on",
  Hasta: "skilful hands and a clever, resourceful mind",
  Chitra: "the cosmic architect: you make beautiful, well-crafted things",
  Swati: "independence and adaptability, like a young shoot bending in the wind",
  Vishakha: "single-minded determination to reach your goal",
  Anuradha: "devotion and the gift of friendship across all boundaries",
  Jyeshtha: "the protector's strength and seniority beyond your years",
  Mula: "the root-seeker: you get to the truth of everything",
  "Purva Ashadha": "invincible enthusiasm that refreshes everyone around you",
  "Uttara Ashadha": "lasting victory: what you win, you keep",
  Shravana: "the great listener: you learn and connect through hearing deeply",
  Dhanishta: "rhythm, abundance and a talent for music and wealth",
  Shatabhisha: "the hundred healers: a scientific, healing and independent mind",
  "Purva Bhadrapada": "fierce idealism and the courage to transform yourself",
  "Uttara Bhadrapada": "calm depth and wisdom that steadies others",
  Revati: "the guardian of journeys: kindness, protection and safe passage",
};

const PLANET_GIFT: Record<string, string> = {
  Sun: "confidence, leadership and recognition", Moon: "emotional strength, popularity and peace of mind",
  Mars: "courage, energy and winning drive", Mercury: "intelligence, communication and business sense",
  Jupiter: "wisdom, fortune and grace", Venus: "love, art, comfort and charm", Saturn: "endurance, discipline and lasting success",
  Rahu: "ambition and the ability to break new ground", Ketu: "intuition and spiritual insight",
};

const DASHA_THEME: Record<string, string> = {
  Sun: "a period for stepping into your authority and being seen",
  Moon: "a period of emotional growth, home and public connection",
  Mars: "a period of action, courage and getting things done",
  Mercury: "a period of learning, communication, trade and clever moves",
  Jupiter: "a period of expansion, wisdom, blessings and good counsel",
  Venus: "a period of love, comfort, creativity and enjoying life's gifts",
  Saturn: "a period of building solid foundations that last for decades",
  Rahu: "a period of bold ambition, new worlds and unconventional success",
  Ketu: "a period of inner clarity, letting go and spiritual depth",
};

export interface Insight { icon: string; title: string; text: string }

const strongDignities = ["exalted", "moolatrikona", "own"];

export function strongestPlanets(natal: Natal): string[] {
  return Object.entries(natal.planets)
    .filter(([p, v]) => !["Rahu", "Ketu"].includes(p) && (strongDignities.includes(v.dignity) || v.vargottama))
    .map(([p]) => p);
}

export function atmakaraka(natal: Natal): string {
  return Object.entries(natal.planets).filter(([p]) => !["Rahu", "Ketu"].includes(p))
    .sort((a, b) => (b[1] as any).degree_in_sign - (a[1] as any).degree_in_sign)[0][0];
}

export function welcome(data: Blueprint): { title: string; text: string } {
  const n = data.natal;
  const name = n.name?.split(" ")[0];
  const lagna = LAGNA[n.lagna.sign];
  const moonNak = n.planets.Moon.nakshatra.name;
  const strong = strongestPlanets(n);
  const md = data.transits.active_dasha.mahadasha?.lord;
  let text = `You were born with ${n.lagna.sign} rising, which gives you ${lagna?.gift ?? "a unique gift"}. ` +
    `Your Moon in ${moonNak} adds ${NAKSHATRA[moonNak] ?? "its own special gift"}.`;
  if (strong.length) text += ` ${strong.slice(0, 2).join(" and ")} ${strong.length > 1 ? "are" : "is"} strong in your chart, bringing ${strong.slice(0, 2).map((p) => PLANET_GIFT[p]).join(", and ")}.`;
  if (md) text += ` Right now you are in your ${md} Mahadasha: ${DASHA_THEME[md]}.`;
  return { title: name ? `Welcome, ${name}. Your sky is beautiful.` : "Welcome. Your sky is beautiful.", text };
}

export function insights(data: Blueprint): Insight[] {
  const n = data.natal;
  const out: Insight[] = [];
  const lagna = LAGNA[n.lagna.sign];
  if (lagna) out.push({ icon: "🌅", title: `Your path as a ${n.lagna.sign} rising`, text: `Your chart is built to ${lagna.path}. ${n.lagna.lord}, your chart ruler, sits in your ${ord(n.planets[n.lagna.lord]?.house)} house, so that is where your life force naturally flows.` });
  const ak = atmakaraka(n);
  out.push({ icon: "👑", title: `${ak} is your soul's guide (Atmakaraka)`, text: `In Jaimini astrology the planet with the highest degree in its sign is the Atmakaraka, the "soul indicator". Yours is ${ak}, so your deepest growth comes through ${PLANET_GIFT[ak]}.` });
  const varg = Object.entries(n.planets).filter(([, v]) => v.vargottama).map(([p]) => p);
  if (varg.length) out.push({ icon: "💎", title: `Vargottama ${varg.join(", ")}`, text: `${varg.join(" and ")} ${varg.length > 1 ? "occupy" : "occupies"} the same sign in your D1 and D9 charts. This is a classic mark of strength and consistency: what ${varg.length > 1 ? "they promise" : "it promises"}, ${varg.length > 1 ? "they deliver" : "it delivers"}.` });
  const pushkara = Object.entries(n.planets).filter(([, v]) => (v as any).pushkara_navamsa || (v as any).pushkara_bhaga).map(([p]) => p);
  if (pushkara.length) out.push({ icon: "🌸", title: `Pushkara blessing on ${pushkara.join(", ")}`, text: `${pushkara.join(" and ")} ${pushkara.length > 1 ? "sit" : "sits"} in a Pushkara (nourishing) zone, which is said to protect and enrich that planet's results.` });
  const nb = Object.entries(n.planets).filter(([, v]) => v.neechabhanga?.length).map(([p]) => p);
  if (nb.length) out.push({ icon: "🔥", title: `Neechabhanga: ${nb.join(", ")} rises from a low point`, text: `A debilitated planet whose weakness is cancelled can give extraordinary results after early struggle. ${nb.join(" and ")} ${nb.length > 1 ? "carry" : "carries"} this "rags to riches" signature.` });
  const sav = n.ashtakavarga.sav;
  const best = sav.map((v, s) => ({ v, h: ((s - n.lagna.sign_index + 12) % 12) + 1, s })).sort((a, b) => b.v - a.v)[0];
  out.push({ icon: "✨", title: `Your luckiest house is the ${ord(best.h)}`, text: `With ${best.v} bindus, ${SIGNS[best.s]} is the strongest sign in your Ashtakavarga. Whenever planets transit it, life tends to support you in ${HOUSE[best.h]}.` });
  const md = data.transits.active_dasha.mahadasha;
  if (md) out.push({ icon: "⏳", title: `${md.lord} Mahadasha until ${new Date(md.end).getFullYear()}`, text: `${DASHA_THEME[md.lord][0].toUpperCase()}${DASHA_THEME[md.lord].slice(1)}. Transits that touch ${md.lord} or the houses it rules hit hardest now.` });
  const jup = data.transits.planets.Jupiter;
  if (jup) out.push({ icon: "🪐", title: `Jupiter is blessing your ${ord(jup.house_from_lagna)} house`, text: `Jupiter now moves through your ${ord(jup.house_from_lagna)} house, the area of ${HOUSE[jup.house_from_lagna]}. Wherever Jupiter goes, it widens doors: lean into this area this year.` });
  out.push({ icon: "🌙", title: `Born under ${n.planets.Moon.nakshatra.name}`, text: `Your Janma nakshatra is ${n.planets.Moon.nakshatra.name} (pada ${n.planets.Moon.nakshatra.pada}), ruled by ${n.planets.Moon.nakshatra.lord}. It gives you ${NAKSHATRA[n.planets.Moon.nakshatra.name] ?? "a unique gift"}. It also decided your whole Dasha sequence, starting with ${n.planets.Moon.nakshatra.lord}.` });
  return out;
}

export const HOUSE: Record<number, string> = {
  1: "self, health and personal direction", 2: "wealth, family and speech", 3: "courage, skills and communication",
  4: "home, mother, property and inner peace", 5: "creativity, children, studies and investments", 6: "work, health routines and beating competition",
  7: "marriage, partnerships and contracts", 8: "transformation, research and hidden resources", 9: "fortune, teachers, travel and faith",
  10: "career, status and achievements", 11: "gains, friendships and fulfilled wishes", 12: "rest, spirituality, foreign lands and letting go",
};

export function ord(n?: number): string {
  if (!n) return "";
  const s = ["th", "st", "nd", "rd"], v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
}

export function transitSignIndex(position: string): number {
  return SIGNS.findIndex((s) => position.includes(s));
}
