/** What to do with an exceptionally strong (40+) or very weak (18 or less) house in Sarvashtakavarga.
 * Classical basis: houses with many bindus deliver when planets transit them; houses with few bindus are protected by
 * timing (begin matters when benefics or the planets that give most bindus there transit) and by strengthening the
 * house lord. Remedies are the traditional ones for each planet. */

export const PEAK = 40;
export const WEAK = 18;

export const extreme = (v: number): "peak" | "weak" | null => (v >= PEAK ? "peak" : v <= WEAK ? "weak" : null);

/** Short topic for sentences like "start important ___ actions". */
export const TOPIC: Record<number, string> = {
  1: "personal and health", 2: "money and family", 3: "skill, writing and travel", 4: "home, property and study",
  5: "study, creative and investment", 6: "work, health and competition", 7: "partnership and marriage",
  8: "research, insurance and joint-money", 9: "study, travel and spiritual", 10: "career", 11: "income and networking",
  12: "foreign, spiritual and spending",
};

/** How to use an exceptionally strong house. */
export const USE: Record<number, string> = {
  1: "Put yourself forward: lead, start things in your own name and take visible roles. Health and confidence bounce back fast here, so build on them with regular exercise.",
  2: "Grow savings and family assets steadily. Your words carry weight, so negotiate, teach or sell through speech. Food, finance and family businesses suit you.",
  3: "Back yourself with initiative. Writing, media, sales, sport, short trips and skills of the hands pay off, and the effort compounds over time.",
  4: "Invest in home, land, vehicles and education. A calm home is a real source of strength for you, so make it one.",
  5: "Use your intelligence and creativity: study, teach, advise, create. Children's matters go well, and so do measured investments. Mantra and devotion respond quickly.",
  6: "You beat competition, illness and debt more easily than most. Service work, law, medicine and competitive exams suit you. Take on challenges: you tend to win.",
  7: "Partners, clients and the public support you. Grow through collaborations, contracts and trade. Choose partners well and they multiply your results.",
  8: "You have strong resilience and can gain from joint money, insurance, inheritance or research. Deep study, investigation and astrology suit you.",
  9: "Luck and mentors favour you. Higher studies, long journeys, teaching, law, publishing and spiritual practice all pay off. Seek out a guru or mentor.",
  10: "Career is your engine. Go for promotions, leadership and public roles; career moves made in strong periods tend to stick.",
  11: "Gains flow: income, networks, elder siblings and large organisations help you. Ask for what you want, because wishes in this area tend to come true. Keep building your network.",
  12: "Foreign links, spiritual practice, rest and charity reward you. Work abroad, hospitals, research retreats and meditation suit you, and money spent here tends to go to good causes.",
};

/** How to protect a very weak house. */
export const CARE: Record<number, string> = {
  1: "Guard your health and energy with regular sleep, exercise and check-ups. Avoid impulsive decisions and ego clashes.",
  2: "Save before you spend, avoid lending money, and keep family disagreements small. Watch your words and your food habits.",
  3: "Don't overcommit. Build skills patiently, prefer steady effort over bold gambles, and take extra care on short journeys.",
  4: "Check property papers twice and don't buy land or vehicles in a hurry. Protect peace at home and your mother's health.",
  5: "Go slow with speculation and the stock market, give children patience, and study with a clear structure.",
  6: "Keep a strict health routine and diet, avoid loans and lawsuits where you can, and keep a written record of work issues.",
  7: "Choose partners slowly, read contracts closely, and give your marriage extra time and honest conversation.",
  8: "Keep insurance and paperwork up to date, avoid risky or secretive deals, and drive with extra care.",
  9: "Don't lean on luck: plan properly, respect teachers and father figures, and double-check legal matters and long journeys.",
  10: "Build your career on documented results, avoid clashes with bosses and authorities, and change jobs in strong periods, not on impulse.",
  11: "Don't count gains before they arrive. Spread your income across sources, choose friends carefully, and avoid lending to them.",
  12: "Track expenses, protect your sleep, plan foreign travel carefully, and give to charity within your means.",
};

/** Traditional remedies that strengthen a house lord. */
export const REMEDY: Record<string, string> = {
  Sun: "on Sundays, offer water to the rising Sun and recite the Aditya Hridayam or \"Om Suryaya Namah\"; respect your father and seniors; donate wheat or jaggery",
  Moon: "on Mondays, worship Shiva or chant \"Om Chandraya Namah\"; care for your mother; donate rice or milk; protect your sleep",
  Mars: "on Tuesdays, read the Hanuman Chalisa; donate red lentils (masoor); exercise regularly and channel anger into sport",
  Mercury: "on Wednesdays, chant \"Om Budhaya Namah\" or the Vishnu Sahasranama; donate green moong; feed cows greens; keep your accounts clean",
  Jupiter: "on Thursdays, chant \"Om Gurave Namah\"; respect teachers; donate turmeric, chana dal or yellow cloth",
  Venus: "on Fridays, worship Lakshmi or chant \"Om Shukraya Namah\"; donate white sweets, rice or curd; keep relationships honest",
  Saturn: "on Saturdays, read the Hanuman Chalisa or chant \"Om Shanaishcharaya Namah\"; donate black sesame or mustard oil; serve elders and workers",
};

export const BENEFICS = ["Jupiter", "Venus", "Moon", "Mercury"];
export const MALEFICS = ["Saturn", "Mars", "Rahu", "Ketu", "Sun"];
