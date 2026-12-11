/** Indian (Chaldean) numerology: Mulank, Bhagyank, Name number and Personal year. */

const CHALDEAN: Record<string, number> = {
  A: 1, I: 1, J: 1, Q: 1, Y: 1, B: 2, K: 2, R: 2, C: 3, G: 3, L: 3, S: 3, D: 4, M: 4, T: 4,
  E: 5, H: 5, N: 5, X: 5, U: 6, V: 6, W: 6, O: 7, Z: 7, F: 8, P: 8,
};

export const NUMBER_INFO: Record<number, { planet: string; keywords: string; gift: string; days: string; colours: string; friends: number[] }> = {
  1: { planet: "Sun", keywords: "leadership, originality, independence", gift: "You are a natural initiator who shines when trusted to lead.", days: "Sunday, Monday", colours: "gold, orange, yellow", friends: [1, 2, 3, 9] },
  2: { planet: "Moon", keywords: "sensitivity, diplomacy, imagination", gift: "You read people beautifully and bring calm and cooperation.", days: "Monday, Friday", colours: "white, cream, light green", friends: [1, 2, 7] },
  3: { planet: "Jupiter", keywords: "wisdom, optimism, teaching", gift: "You inspire and guide; knowledge flows through you to others.", days: "Thursday, Tuesday", colours: "yellow, purple, pink", friends: [1, 3, 6, 9] },
  4: { planet: "Rahu", keywords: "innovation, hard work, unconventional thinking", gift: "You see systems differently and build what others say can't be done.", days: "Sunday, Saturday", colours: "electric blue, grey", friends: [1, 5, 6, 8] },
  5: { planet: "Mercury", keywords: "intelligence, communication, adaptability", gift: "You think fast, connect easily and thrive on variety.", days: "Wednesday, Friday", colours: "green, light grey", friends: [1, 5, 6] },
  6: { planet: "Venus", keywords: "love, beauty, harmony, comfort", gift: "You create beauty and warmth wherever you are.", days: "Friday, Wednesday", colours: "white, pink, light blue", friends: [3, 5, 6, 9] },
  7: { planet: "Ketu", keywords: "intuition, research, spirituality", gift: "You see beneath the surface and find truths others miss.", days: "Monday, Sunday", colours: "white, light green, smoky grey", friends: [1, 2, 4, 6] },
  8: { planet: "Saturn", keywords: "discipline, endurance, mastery", gift: "Your success is built slowly and lasts; you are made for mastery.", days: "Saturday, Friday", colours: "dark blue, black, purple", friends: [4, 5, 6, 8] },
  9: { planet: "Mars", keywords: "courage, energy, compassion", gift: "You are a fighter with a big heart who finishes what others start.", days: "Tuesday, Thursday", colours: "red, coral, pink", friends: [1, 3, 6, 9] },
};

export const reduce = (n: number): number => { while (n > 9) n = String(n).split("").reduce((a, d) => a + Number(d), 0); return n; };
const digitSum = (s: string) => s.replace(/\D/g, "").split("").reduce((a, d) => a + Number(d), 0);

export interface Numerology {
  mulank: number; bhagyank: number; name?: { compound: number; number: number }; personalYear: number; year: number;
}

export function numerology(dateIso: string, name?: string | null, today = new Date()): Numerology {
  const [y, m, d] = dateIso.split("-").map(Number);
  const mulank = reduce(d);
  const bhagyank = reduce(digitSum(dateIso));
  const year = today.getFullYear();
  const personalYear = reduce(digitSum(`${d}${m}${year}`));
  let nm;
  const letters = (name ?? "").toUpperCase().replace(/[^A-Z]/g, "");
  if (letters) {
    const compound = letters.split("").reduce((a, c) => a + (CHALDEAN[c] ?? 0), 0);
    nm = { compound, number: reduce(compound) };
  }
  void y;
  return { mulank, bhagyank, name: nm, personalYear, year };
}

export const PERSONAL_YEAR: Record<number, string> = {
  1: "a year of fresh starts: plant seeds and begin boldly",
  2: "a year of partnership and patience: cooperate and let things ripen",
  3: "a year of expression and joy: create, socialise and share",
  4: "a year of building: work steadily on foundations",
  5: "a year of change and freedom: travel, adapt and explore",
  6: "a year of love and responsibility: home, family and care",
  7: "a year of reflection: study, rest and inner growth",
  8: "a year of power and results: career, money and recognition",
  9: "a year of completion: finish, release and prepare for a new cycle",
};

// ---------------------------------------------------------------- Lo Shu grid
export const LOSHU_LAYOUT = [[4, 9, 2], [3, 5, 7], [8, 1, 6]];

export const LOSHU_MEANING: Record<number, { theme: string; have: string; miss: string; many: string }> = {
  1: { theme: "expression and career", have: "You can put your thoughts into words and take your first steps confidently.", miss: "Speaking up may take effort; journaling and small public moments build this muscle.", many: "Strong self-expression; balance talking with listening." },
  2: { theme: "intuition and sensitivity", have: "You sense moods and read between the lines.", miss: "Trust your gut a little more and slow down to notice others' feelings.", many: "Very sensitive; protect your energy and set gentle boundaries." },
  3: { theme: "imagination and memory", have: "Ideas, creativity and a good memory come naturally.", miss: "Creative work grows with practice; write ideas down before they fly.", many: "A vivid imagination; ground it with routines so dreams become plans." },
  4: { theme: "order and practicality", have: "You like structure and can organise things well.", miss: "Simple systems (lists, calendars) will save you a lot of stress.", many: "Very methodical; leave room for spontaneity." },
  5: { theme: "balance and willpower", have: "The centre of the grid is lit: you connect ideas, feelings and action.", miss: "The centre is empty, so stability comes from habits: routines are your anchor.", many: "Abundant drive; channel it so it doesn't become restlessness." },
  6: { theme: "home, love and responsibility", have: "You care for family and create a warm home.", miss: "Nurture yourself as kindly as you nurture others.", many: "A big heart that takes on a lot; share the load." },
  7: { theme: "learning and spirituality", have: "You learn deeply from experience; setbacks turn into wisdom.", miss: "Reflection and quiet time will deepen your understanding.", many: "Life teaches through experience; meditation brings peace." },
  8: { theme: "wisdom, detail and money", have: "You notice details and manage resources sensibly.", miss: "Pay a little extra attention to finances and fine print.", many: "Excellent with money and detail; don't let perfectionism slow you." },
  9: { theme: "ambition and idealism", have: "You have big ideals and the energy to chase them.", miss: "Set one meaningful goal at a time and celebrate progress.", many: "Huge ambition and humanitarian spirit; rest so you don't burn out." },
};

export const LOSHU_PLANES: { name: string; cells: number[]; text: string }[] = [
  { name: "Mental plane", cells: [4, 9, 2], text: "a sharp, organised thinker who plans well" },
  { name: "Emotional plane", cells: [3, 5, 7], text: "emotional balance and spiritual sensitivity" },
  { name: "Practical plane", cells: [8, 1, 6], text: "a natural talent for the material world and getting results" },
  { name: "Thought plane", cells: [4, 3, 8], text: "a mind full of ideas and the patience to develop them" },
  { name: "Will plane", cells: [9, 5, 1], text: "strong determination and persistence" },
  { name: "Action plane", cells: [2, 7, 6], text: "the gift of turning ideas into action" },
  { name: "Golden Yoga", cells: [4, 5, 6], text: "the classic sign of prosperity and property" },
  { name: "Silver Yoga", cells: [2, 5, 8], text: "a sign of success and good fortune" },
];

/** Digits of the birth date (zeros ignored), plus Bhagyank, plus Mulank when the birth day has two digits. */
export function loShu(dateIso: string): { counts: Record<number, number>; order: number[]; planes: typeof LOSHU_PLANES } {
  const [, , d] = dateIso.split("-").map(Number);
  const n = numerology(dateIso);
  const digits = dateIso.replace(/\D/g, "").split("").map(Number).filter((x) => x > 0);
  if (d > 9) digits.push(n.mulank);
  digits.push(n.bhagyank);
  const counts: Record<number, number> = {};
  for (let i = 1; i <= 9; i++) counts[i] = 0;
  digits.forEach((x) => counts[x]++);
  return { counts, order: digits, planes: LOSHU_PLANES.filter((p) => p.cells.every((c) => counts[c] > 0)) };
}
