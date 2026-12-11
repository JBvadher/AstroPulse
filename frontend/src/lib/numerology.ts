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
