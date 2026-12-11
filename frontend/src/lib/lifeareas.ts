/** Career and love readings computed from the natal chart, current Dasha and transits. */
import { Blueprint, Natal } from "./api";
import { ord } from "./insights";

export const SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
export const SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"];
const SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"];

export const CAREER_FIELDS: Record<string, string[]> = {
  Sun: ["government and public administration", "leadership and management", "medicine", "politics", "positions of authority"],
  Moon: ["hospitality and food", "nursing and care", "public-facing roles", "travel and shipping", "psychology and counselling"],
  Mars: ["engineering", "defence, police and security", "sports and fitness", "surgery", "real estate and construction"],
  Mercury: ["business and trade", "IT and software", "writing, media and communication", "accounting and analysis", "teaching and languages"],
  Jupiter: ["teaching and education", "law and justice", "banking, finance and advisory", "consulting and mentoring", "spiritual and religious work"],
  Venus: ["arts, music and entertainment", "fashion, design and beauty", "luxury goods and hospitality", "diplomacy and relationships", "media and creative industries"],
  Saturn: ["large organisations and operations", "manufacturing, mining and infrastructure", "agriculture and land", "law, labour and social service", "long-term research and administration"],
  Rahu: ["technology and innovation", "foreign or multinational companies", "aviation and electronics", "research and the unconventional", "media, marketing and politics"],
  Ketu: ["research and investigation", "coding and technical detail", "healing and alternative medicine", "spirituality and occult sciences", "work done behind the scenes"],
};

export const PARTNER_BY_SIGN: Record<string, string> = {
  Aries: "energetic, direct and independent; someone who keeps life exciting",
  Taurus: "steady, loyal and sensual; someone who builds a comfortable life with you",
  Gemini: "witty, curious and talkative; a partner who is also a best friend",
  Cancer: "caring, protective and home-loving; deeply devoted to family",
  Leo: "warm, proud and generous; someone with presence who loves to celebrate you",
  Virgo: "thoughtful, practical and helpful; shows love through care and detail",
  Libra: "charming, fair and romantic; values harmony and partnership",
  Scorpio: "intense, loyal and private; a deep, transformative bond",
  Sagittarius: "optimistic, adventurous and principled; a fellow explorer",
  Capricorn: "responsible, ambitious and mature; love that grows stronger with time",
  Aquarius: "original, friendly and independent; a partner who gives you space",
  Pisces: "gentle, intuitive and compassionate; a soulful, romantic connection",
};

const KARAKA_TEXT: Record<string, string> = {
  Sun: "confident, dignified and leadership-minded", Moon: "nurturing, emotional and caring", Mars: "energetic, bold and protective",
  Mercury: "youthful, clever and communicative", Jupiter: "wise, ethical and generous", Venus: "attractive, artistic and affectionate",
  Saturn: "mature, dependable and hard-working",
};

function houseOf(natal: Natal, sign: number) { return ((sign - natal.lagna.sign_index + 12) % 12) + 1; }
function occupants(natal: Natal, house: number) { return Object.entries(natal.planets).filter(([, v]) => v.house === house).map(([p]) => p); }
function dignityText(d: string) {
  return ({ exalted: "exalted (very strong)", own: "in its own sign (strong)", moolatrikona: "in Moolatrikona (strong)", friend: "in a friendly sign", enemy: "in an enemy sign (works harder)", neutral: "in a neutral sign", debilitated: "debilitated (needs support)" } as Record<string, string>)[d] ?? d;
}
function karakas(natal: Natal) {
  const order = SEVEN.map((p) => [p, (natal.planets[p] as any).degree_in_sign as number] as const).sort((a, b) => b[1] - a[1]);
  return { amk: order[1][0], dk: order[order.length - 1][0] };
}
/** Does a transit planet in `fromHouse` cast a full aspect on `toHouse`? (7th for all; 4/8 Mars, 5/9 Jupiter, 3/10 Saturn) */
function aspects(planet: string, fromHouse: number, toHouse: number) {
  const d = ((toHouse - fromHouse + 12) % 12) + 1;
  if (d === 7) return true;
  return (planet === "Mars" && (d === 4 || d === 8)) || (planet === "Jupiter" && (d === 5 || d === 9)) || (planet === "Saturn" && (d === 3 || d === 10));
}

export interface Reading { headline: string; basic: string[]; fields?: string[]; detail: { title: string; items: string[] }[]; now: string[] }

export function careerReading(data: Blueprint): Reading {
  const n = data.natal, t = data.transits;
  const tenthSign = (n.lagna.sign_index + 9) % 12, lord = SIGN_LORD[tenthSign], lp = n.planets[lord];
  const inTenth = occupants(n, 10);
  const { amk } = karakas(n);
  const sav10 = n.ashtakavarga.sav[tenthSign], sav11 = n.ashtakavarga.sav[(n.lagna.sign_index + 10) % 12];
  const sources = Array.from(new Set([lord, ...inTenth, amk]));
  const fields = Array.from(new Set(sources.flatMap((p) => CAREER_FIELDS[p]?.slice(0, 3) ?? []))).slice(0, 8);
  const d10Strong = Object.entries(n.planets).filter(([, v]) => [1, 10, 11].includes((v as any).d10_house)).map(([p]) => p);
  const basic = [
    `Your 10th house of career is ${SIGNS[tenthSign]}, ruled by ${lord}. ${lord} sits in your ${ord(lp.house)} house, ${dignityText(lp.dignity)}, so your work life is closely linked to ${HOUSE_SHORT[lp.house]}.`,
    inTenth.length ? `${inTenth.join(" and ")} ${inTenth.length > 1 ? "sit" : "sits"} in your 10th house, adding ${inTenth.map((p) => CAREER_FIELDS[p]?.[0]).filter(Boolean).join(" and ")} flavour to your career.` : "No planet occupies your 10th house, so its lord and the Dasha periods do most of the talking.",
    `Your Amatyakaraka (the planet of profession in Jaimini astrology) is ${amk}.`,
  ];
  const detail = [
    { title: "Strength of your career houses", items: [
      `10th house SAV: ${sav10} bindus (${sav10 >= 28 ? "strong, career transits tend to deliver" : sav10 >= 25 ? "average, steady effort pays" : "below average, build skills patiently and success comes later"}).`,
      `11th house (gains) SAV: ${sav11} bindus (${sav11 >= 28 ? "income and networks grow well" : "gains come through persistence"}).`,
      `10th lord ${lord} in D9: ${lp.d9_sign}${lp.vargottama ? " (vargottama, very reliable)" : ""}; in D10 (career chart): ${lp.d10_sign}.`,
      d10Strong.length ? `In your Dasamsa (D10), ${d10Strong.join(", ")} ${d10Strong.length > 1 ? "are" : "is"} placed in the 1st, 10th or 11th: these planets' periods are big career chapters.` : "No planet is in the 1st, 10th or 11th of your D10, so the 10th lord's periods matter most.",
    ] },
    { title: "Planets that shape your work", items: sources.map((p) => `${p}: ${CAREER_FIELDS[p]?.join(", ")}.`) },
    { title: "Your working style", items: [
      `Sun ${dignityText(n.planets.Sun.dignity)} in the ${ord(n.planets.Sun.house)}: ${["exalted", "own", "moolatrikona"].includes(n.planets.Sun.dignity) ? "natural authority; you do well when trusted to lead" : "authority grows with experience; seek mentors early"}.`,
      `Saturn ${dignityText(n.planets.Saturn.dignity)} in the ${ord(n.planets.Saturn.house)}: ${["exalted", "own", "moolatrikona"].includes(n.planets.Saturn.dignity) ? "outstanding staying power and discipline" : "consistency is your secret weapon; slow builds win"}.`,
      `Mercury ${dignityText(n.planets.Mercury.dignity)} in the ${ord(n.planets.Mercury.house)}: ${["exalted", "own", "moolatrikona"].includes(n.planets.Mercury.dignity) ? "sharp business and communication skills" : "skills sharpen through practice and learning"}.`,
    ] },
  ];
  const now: string[] = [];
  const md = t.active_dasha.mahadasha?.lord, ad = t.active_dasha.antardasha?.lord;
  for (const [lvl, p] of [["Mahadasha", md], ["Antardasha", ad]] as const) {
    if (!p) continue;
    if (p === lord || inTenth.includes(p) || p === amk) now.push(`Your ${lvl} lord ${p} is directly tied to your career, so professional matters are in focus in this period.`);
  }
  const jup = t.planets.Jupiter, sat = t.planets.Saturn;
  if (jup && (jup.house_from_lagna === 10 || aspects("Jupiter", jup.house_from_lagna, 10))) now.push(`Jupiter is ${jup.house_from_lagna === 10 ? "moving through" : "aspecting"} your 10th house: a classic window for growth, promotions and recognition.`);
  if (sat && (sat.house_from_lagna === 10 || aspects("Saturn", sat.house_from_lagna, 10))) now.push(`Saturn is ${sat.house_from_lagna === 10 ? "in" : "aspecting"} your 10th house: more responsibility and hard work now, building something that lasts.`);
  if (!now.length) now.push("No major career trigger right now: a good time to build skills quietly for the next opening.");
  return { headline: `Built for ${fields.slice(0, 2).join(" or ")}`, basic, fields, detail, now };
}

export function loveReading(data: Blueprint): Reading {
  const n = data.natal, t = data.transits;
  const seventh = (n.lagna.sign_index + 6) % 12, lord = SIGN_LORD[seventh], lp = n.planets[lord];
  const inSeventh = occupants(n, 7);
  const { dk } = karakas(n);
  const venus = n.planets.Venus;
  const d9Seventh = (n.lagna.d9_sign_index + 6) % 12, d9Lord = SIGN_LORD[d9Seventh];
  const marsH = n.planets.Mars.house, marsFromMoon = ((n.planets.Mars.sign_index - n.planets.Moon.sign_index + 12) % 12) + 1;
  const manglik = [1, 2, 4, 7, 8, 12].includes(marsH), manglikMoon = [1, 2, 4, 7, 8, 12].includes(marsFromMoon);
  const basic = [
    `Your 7th house of marriage and partnership is ${SIGNS[seventh]}: you are drawn to someone ${PARTNER_BY_SIGN[SIGNS[seventh]]}.`,
    `Its ruler ${lord} sits in your ${ord(lp.house)} house, ${dignityText(lp.dignity)}, so love often connects with ${HOUSE_SHORT[lp.house]}.`,
    `Venus, the planet of love, is ${dignityText(venus.dignity)} in your ${ord(venus.house)} house.`,
  ];
  const detail = [
    { title: "Your partner's nature", items: [
      `Darakaraka (spouse indicator in Jaimini astrology): ${dk}. Your partner is likely to be ${KARAKA_TEXT[dk] ?? "distinctive"}.`,
      inSeventh.length ? `${inSeventh.join(" and ")} in your 7th house colour your relationships: ${inSeventh.map((p) => `${p} brings ${KARAKA_TEXT[p] ?? "intensity and growth"} energy`).join("; ")}.` : "No planet occupies your 7th house, so its lord, Venus and the Navamsa tell the story.",
      `Navamsa (D9, the marriage chart): 7th sign ${SIGNS[d9Seventh]}, ruled by ${d9Lord}. This shows the deeper, long-term quality of marriage: ${PARTNER_BY_SIGN[SIGNS[d9Seventh]]}.`,
      `Venus in D9: ${venus.d9_sign}${venus.vargottama ? " (vargottama: love that stays consistent)" : ""}.`,
    ] },
    { title: "Mangal (Manglik) check", items: [
      manglik || manglikMoon
        ? `Mars is in the ${ord(marsH)} from your Lagna${manglikMoon ? ` and ${ord(marsFromMoon)} from your Moon` : ""}, which is traditionally called Mangal dosha. It mostly means strong passion and energy in relationships; many classical exceptions cancel it (for example Mars in its own or exalted sign, or a partner with a similar placement), so it is something to match, not to fear.`
        : `Mars is in the ${ord(marsH)} from your Lagna and ${ord(marsFromMoon)} from your Moon: no Mangal dosha.`,
    ] },
    { title: "Strength of your relationship houses", items: [
      `7th house SAV: ${n.ashtakavarga.sav[seventh]} bindus (${n.ashtakavarga.sav[seventh] >= 28 ? "relationships tend to support you" : "relationships grow through patience and effort"}).`,
      `5th house (romance) SAV: ${n.ashtakavarga.sav[(n.lagna.sign_index + 4) % 12]} bindus.`,
    ] },
  ];
  const now: string[] = [];
  const md = t.active_dasha.mahadasha?.lord, ad = t.active_dasha.antardasha?.lord;
  for (const [lvl, p] of [["Mahadasha", md], ["Antardasha", ad]] as const) {
    if (p && (p === lord || p === "Venus" || p === dk || inSeventh.includes(p))) now.push(`Your ${lvl} lord ${p} is a relationship planet for you, so love and partnership are highlighted in this period.`);
  }
  const jup = t.planets.Jupiter;
  if (jup && (jup.house_from_lagna === 7 || aspects("Jupiter", jup.house_from_lagna, 7))) now.push(`Jupiter is ${jup.house_from_lagna === 7 ? "moving through" : "aspecting"} your 7th house: one of the classic windows for commitment and marriage.`);
  const ven = t.planets.Venus;
  if (ven && (ven.house_from_lagna === 7 || ven.house_from_lagna === 5 || ven.house_from_lagna === 1)) now.push(`Venus is passing through your ${ord(ven.house_from_lagna)} house: charm and romance are easy right now.`);
  // Next Dasha period of a relationship planet
  const nowMs = Date.now();
  const rel = new Set([lord, "Venus", dk]);
  for (const m of n.dashas.mahadashas) {
    const hit = m.sub.find((s) => Date.parse(s.start) > nowMs && rel.has(s.lord));
    if (hit) { now.push(`Next relationship-focused period: ${m.lord}–${hit.lord}, from ${new Date(hit.start).toLocaleDateString(undefined, { month: "long", year: "numeric" })}.`); break; }
  }
  if (!now.length) now.push("No strong love trigger right now: a calm time to grow existing bonds.");
  return { headline: `Drawn to someone ${PARTNER_BY_SIGN[SIGNS[seventh]].split(";")[0]}`, basic, detail, now };
}

export const HOUSE_SHORT: Record<number, string> = {
  1: "your own personality and health", 2: "family and wealth", 3: "skills, siblings and communication", 4: "home and inner peace",
  5: "creativity, children and studies", 6: "service, work routines and competition", 7: "partners and the public",
  8: "research, transformation and hidden matters", 9: "higher learning, travel and teachers", 10: "career and status",
  11: "gains, friends and networks", 12: "foreign lands, spirituality and rest",
};
