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

// ---------------------------------------------------------------- current period guide
const DO: Record<string, string> = {
  Sun: "Step up and take visible responsibility: lead a project, ask for the role, show your work.",
  Moon: "Prioritise rest, home and emotional connection; keep a steady daily rhythm.",
  Mars: "Pick one bold goal and act on it daily; exercise to channel the extra energy.",
  Mercury: "Learn a skill, write, network and negotiate; paperwork and trade go well.",
  Jupiter: "Study, teach, seek mentors and make long-term plans; generosity comes back to you.",
  Venus: "Invest in relationships, beauty, art and comfort; partnerships flourish.",
  Saturn: "Commit to slow, steady work and discipline; what you build now lasts decades.",
  Rahu: "Try the unconventional, explore new fields or places; stay ethical as you climb.",
  Ketu: "Simplify, finish old business and go inward; meditation and research pay off.",
};
const AVOID: Record<string, string> = {
  Sun: "ego clashes with bosses or father figures",
  Moon: "decisions made in an emotional rush",
  Mars: "arguments, rash driving and impulsive risks",
  Mercury: "signing anything without reading the fine print",
  Jupiter: "over-promising, over-spending or over-confidence",
  Venus: "overindulgence and avoiding hard conversations in love",
  Saturn: "shortcuts and cutting corners; delays are part of the plan",
  Rahu: "get-rich-quick schemes and obsessive chasing",
  Ketu: "isolation and suddenly dropping commitments",
};
const REMEDY: Record<string, string> = {
  Sun: "offer water to the rising Sun on Sundays", Moon: "spend time near water and honour your mother on Mondays",
  Mars: "recite the Hanuman Chalisa on Tuesdays", Mercury: "feed green gram to birds or donate books on Wednesdays",
  Jupiter: "respect teachers and donate yellow items on Thursdays", Venus: "keep your space beautiful and donate white sweets on Fridays",
  Saturn: "serve the elderly or workers and light a sesame oil lamp on Saturdays", Rahu: "chant to Durga and keep your environment clean",
  Ketu: "worship Ganesha and support animals, especially dogs",
};

export interface PeriodGuide { headline: string; tone: "bright" | "steady" | "careful"; summary: string; todo: string[]; avoid: string[]; focus: string[] }

export function periodGuide(data: Blueprint): PeriodGuide {
  const n = data.natal, t = data.transits;
  const md = t.active_dasha.mahadasha?.lord, ad = t.active_dasha.antardasha?.lord;
  const fn = (p?: string) => (p ? n.functional_nature[p]?.nature ?? "" : "");
  const good = (p?: string) => /Benefic|Yogakaraka/i.test(fn(p));
  const hard = (p?: string) => /Malefic/i.test(fn(p));
  let score = 0;
  if (good(md)) score++; if (hard(md)) score--;
  if (good(ad)) score++; if (hard(ad)) score--;
  if (t.sade_sati) score--;
  const jup = t.planets.Jupiter, sat = t.planets.Saturn;
  if (jup?.gochara_from_moon === "favourable") score++;
  if (sat?.gochara_from_moon === "favourable") score++;
  const tone = score >= 2 ? "bright" : score <= -1 ? "careful" : "steady";
  const houses = (p?: string) => (p && p !== "Rahu" && p !== "Ketu" ? n.functional_nature[p]?.houses_owned ?? [] : []);
  const placed = (p?: string) => (p ? n.planets[p]?.house : undefined);
  const focusHouses = Array.from(new Set([placed(ad), ...houses(ad), placed(md)].filter((h): h is number => !!h))).slice(0, 4);
  const focus = focusHouses.map((h) => `${ord(h)} house: ${HOUSE[h]}`);

  const todo: string[] = [];
  if (ad) todo.push(DO[ad]);
  if (md && md !== ad) todo.push(DO[md]);
  if (jup) todo.push(jup.gochara_from_moon === "favourable"
    ? `Jupiter is favourable from your Moon (${ord(jup.house_from_moon)}): say yes to growth in ${HOUSE[jup.house_from_lagna].split(",")[0]}.`
    : `Jupiter is in the ${ord(jup.house_from_moon)} from your Moon: grow slowly and verify advice before acting on it.`);
  if (t.sade_sati) todo.push(`You are in ${t.sade_sati.phase}: keep routines tight, save money and be patient; Saturn rewards steady effort.`);
  else if (sat?.gochara_from_moon === "favourable") todo.push(`Saturn supports you from the ${ord(sat.house_from_moon)} house from your Moon: a good time for long-term commitments.`);
  if (ad) todo.push(`Simple remedy for ${ad}: ${REMEDY[ad]}.`);

  const avoid = Array.from(new Set([ad, md].filter((p): p is string => !!p).map((p) => AVOID[p])));
  const weakest = Object.entries(t.planets).filter(([p, r]) => r.bav != null && !["Moon"].includes(p)).sort((a, b) => (a[1].bav ?? 9) - (b[1].bav ?? 9))[0];
  if (weakest && (weakest[1].bav ?? 9) <= 2) avoid.push(`pushing hard on ${HOUSE[weakest[1].house_from_lagna].split(",")[0]} right now (${weakest[0]} is weak there with ${weakest[1].bav} bindu${weakest[1].bav === 1 ? "" : "s"})`);

  const headline = md && ad ? `${md}–${ad} period: ${tone === "bright" ? "a season of momentum" : tone === "careful" ? "a season to build patiently" : "a season of steady progress"}` : "Your current period";
  const summary = md && ad
    ? `You are in ${md} Mahadasha with ${ad} Antardasha until ${new Date(t.active_dasha.antardasha.end).toLocaleDateString(undefined, { month: "long", year: "numeric" })}. ${md} sets the big theme (${DASHA_THEME[md]}), while ${ad} decides what is active right now (${DASHA_THEME[ad]}).`
    : "";
  return { headline, tone, summary, todo, avoid, focus };
}
