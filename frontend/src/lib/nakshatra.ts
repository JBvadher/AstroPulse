/** Nakshatra lore and KP-style sub-divisions (Vimshottari proportions). */

export interface NakInfo { lord: string; deity: string; symbol: string; gana: "Deva" | "Manushya" | "Rakshasa"; nature: string; power: string }

// Classical attributes: ruling planet, presiding deity, symbol, gana (temperament) and nature (activity type).
export const NAK: Record<string, NakInfo> = {
  Ashwini: { lord: "Ketu", deity: "the Ashwini Kumaras, divine physicians", symbol: "a horse's head", gana: "Deva", nature: "Swift (Laghu)", power: "to reach and heal quickly" },
  Bharani: { lord: "Venus", deity: "Yama, lord of dharma", symbol: "the yoni, womb of creation", gana: "Manushya", nature: "Fierce (Ugra)", power: "to carry and bring things to birth" },
  Krittika: { lord: "Sun", deity: "Agni, the sacred fire", symbol: "a razor or flame", gana: "Rakshasa", nature: "Mixed (Mishra)", power: "to burn away and purify" },
  Rohini: { lord: "Moon", deity: "Brahma, the creator", symbol: "an ox cart or chariot", gana: "Manushya", nature: "Fixed (Dhruva)", power: "to make things grow" },
  Mrigashira: { lord: "Mars", deity: "Soma, the nectar of the Moon", symbol: "a deer's head", gana: "Deva", nature: "Soft (Mridu)", power: "to seek and find fulfilment" },
  Ardra: { lord: "Rahu", deity: "Rudra, the storm", symbol: "a teardrop", gana: "Manushya", nature: "Sharp (Tikshna)", power: "to clear the air and bring effort to fruit" },
  Punarvasu: { lord: "Jupiter", deity: "Aditi, the boundless mother", symbol: "a quiver of arrows", gana: "Deva", nature: "Movable (Chara)", power: "to renew and restore" },
  Pushya: { lord: "Saturn", deity: "Brihaspati, teacher of the gods", symbol: "a cow's udder or flower", gana: "Deva", nature: "Swift (Laghu)", power: "to nourish and create spiritual merit" },
  Ashlesha: { lord: "Mercury", deity: "the Nagas, serpent wisdom", symbol: "a coiled serpent", gana: "Rakshasa", nature: "Sharp (Tikshna)", power: "to hold, hypnotise and see hidden currents" },
  Magha: { lord: "Ketu", deity: "the Pitris, the ancestors", symbol: "a royal throne", gana: "Rakshasa", nature: "Fierce (Ugra)", power: "to carry the ancestors' blessing and authority" },
  "Purva Phalguni": { lord: "Venus", deity: "Bhaga, god of delight and fortune", symbol: "the front legs of a bed", gana: "Manushya", nature: "Fierce (Ugra)", power: "to create joy, pleasure and procreation" },
  "Uttara Phalguni": { lord: "Sun", deity: "Aryaman, god of contracts and friendship", symbol: "the back legs of a bed", gana: "Manushya", nature: "Fixed (Dhruva)", power: "to give prosperity through union and loyalty" },
  Hasta: { lord: "Moon", deity: "Savitar, the inspiring Sun", symbol: "an open hand", gana: "Deva", nature: "Swift (Laghu)", power: "to put what you seek into your hands" },
  Chitra: { lord: "Mars", deity: "Tvashtar, the celestial architect", symbol: "a bright jewel", gana: "Rakshasa", nature: "Soft (Mridu)", power: "to build beauty and gather merit" },
  Swati: { lord: "Rahu", deity: "Vayu, the wind", symbol: "a young sprout swaying in the wind", gana: "Deva", nature: "Movable (Chara)", power: "to scatter, spread and become independent" },
  Vishakha: { lord: "Jupiter", deity: "Indra and Agni together", symbol: "a triumphal arch", gana: "Rakshasa", nature: "Mixed (Mishra)", power: "to achieve many goals through focus" },
  Anuradha: { lord: "Saturn", deity: "Mitra, god of friendship", symbol: "a lotus", gana: "Deva", nature: "Soft (Mridu)", power: "to worship, befriend and succeed far from home" },
  Jyeshtha: { lord: "Mercury", deity: "Indra, king of the gods", symbol: "a protective earring or umbrella", gana: "Rakshasa", nature: "Sharp (Tikshna)", power: "to rise, conquer and protect" },
  Mula: { lord: "Ketu", deity: "Nirriti, goddess of dissolution", symbol: "a bunch of roots", gana: "Rakshasa", nature: "Sharp (Tikshna)", power: "to uproot and reach the core truth" },
  "Purva Ashadha": { lord: "Venus", deity: "Apas, the cosmic waters", symbol: "a winnowing fan", gana: "Manushya", nature: "Fierce (Ugra)", power: "to invigorate and win" },
  "Uttara Ashadha": { lord: "Sun", deity: "the Vishvedevas, universal gods", symbol: "an elephant's tusk", gana: "Manushya", nature: "Fixed (Dhruva)", power: "to grant lasting, unchallengeable victory" },
  Shravana: { lord: "Moon", deity: "Vishnu, the preserver", symbol: "an ear and three footprints", gana: "Deva", nature: "Movable (Chara)", power: "to listen, learn and connect" },
  Dhanishta: { lord: "Mars", deity: "the eight Vasus, gods of abundance", symbol: "a drum", gana: "Rakshasa", nature: "Movable (Chara)", power: "to give abundance and fame" },
  Shatabhisha: { lord: "Rahu", deity: "Varuna, lord of the cosmic waters", symbol: "an empty circle", gana: "Rakshasa", nature: "Movable (Chara)", power: "to heal and bring hidden things to light" },
  "Purva Bhadrapada": { lord: "Jupiter", deity: "Aja Ekapada, the one-footed goat", symbol: "a sword or the front of a funeral cot", gana: "Manushya", nature: "Fierce (Ugra)", power: "to raise one up spiritually" },
  "Uttara Bhadrapada": { lord: "Saturn", deity: "Ahir Budhnya, serpent of the deep", symbol: "twins or the back of a funeral cot", gana: "Manushya", nature: "Fixed (Dhruva)", power: "to bring the rain of grace and steadiness" },
  Revati: { lord: "Mercury", deity: "Pushan, guardian of journeys", symbol: "a fish or a drum", gana: "Deva", nature: "Soft (Mridu)", power: "to nourish and guide safely home" },
};
export const NAK_ORDER = Object.keys(NAK);

const SEQ = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"];
const YEARS: Record<string, number> = { Ketu: 7, Venus: 20, Sun: 6, Moon: 10, Mars: 7, Rahu: 18, Jupiter: 16, Saturn: 19, Mercury: 17 };
const SPAN = 40 / 3;

/** Divide `span` degrees starting with `start` lord in Vimshottari proportion; return the lord covering `pos`. */
function divide(start: string, span: number, pos: number) {
  let i = SEQ.indexOf(start), acc = 0;
  for (let k = 0; k < 9; k++) {
    const lord = SEQ[(i + k) % 9], len = (span * YEARS[lord]) / 120;
    if (pos < acc + len || k === 8) return { lord, from: acc, len };
    acc += len;
  }
  return { lord: start, from: 0, len: span };
}

export interface NakDetail {
  index: number; name: string; pada: number; lord: string; sub: string; subSub: string;
  degIn: number; pct: number; info: NakInfo;
}

export function nakDetail(longitude: number): NakDetail {
  const lon = ((longitude % 360) + 360) % 360;
  const index = Math.floor(lon / SPAN);
  const within = lon - index * SPAN;
  const name = NAK_ORDER[index];
  const lord = SEQ[index % 9];
  const sub = divide(lord, SPAN, within);
  const subSub = divide(sub.lord, sub.len, within - sub.from);
  return { index, name, pada: Math.floor(within / (SPAN / 4)) + 1, lord, sub: sub.lord, subSub: subSub.lord, degIn: within, pct: within / SPAN, info: NAK[name] };
}

/** Pada aim follows the element of its navamsa sign: fire = Dharma, earth = Artha, air = Kama, water = Moksha. */
export function padaAim(d9Index: number) {
  return [
    { aim: "Dharma", text: "purpose, principle and right action" },
    { aim: "Artha", text: "practical achievement and resources" },
    { aim: "Kama", text: "desire, relationships and enjoyment" },
    { aim: "Moksha", text: "inner freedom and spiritual depth" },
  ][d9Index % 4];
}

export const GANA_TEXT: Record<string, string> = {
  Deva: "gentle, generous and idealistic",
  Manushya: "balanced, practical and people-minded",
  Rakshasa: "intense, independent and fiercely protective",
};
