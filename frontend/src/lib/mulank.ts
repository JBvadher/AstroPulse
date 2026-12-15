/**
 * Mulank in depth (AP-17).
 *
 * Convention (Indian numerology, following the Chaldean school popularised by Cheiro's "birth number", see
 * KNOWLEDGE_REGISTRY S-005, C-10, C-11): Mulank is the day of the month, reduced by adding its digits until one digit
 * remains. Master numbers (11, 22) are NOT kept for Mulank in this school; a person born on the 11th or 22nd has Mulank
 * 2 or 4. Days 1 to 31 give: 1 (1, 10, 19, 28), 2 (2, 11, 20, 29), 3 (3, 12, 21, 30), 4 (4, 13, 22, 31), 5 (5, 14, 23),
 * 6 (6, 15, 24), 7 (7, 16, 25), 8 (8, 17, 26), 9 (9, 18, 27).
 * The ruling planets (1 Sun, 2 Moon, 3 Jupiter, 4 Rahu, 5 Mercury, 6 Venus, 7 Ketu, 8 Saturn, 9 Mars) are this school's
 * convention, not placements in the person's birth chart; numerology is kept separate from astrology here and no
 * combined score is made.
 *
 * Text rules (directive section 0, AP-17): tendencies and reflections, never guarantees; no "unlucky number" fear; no
 * profession is destined; habits are everyday suggestions, not medical advice.
 */
import { ord } from "./insights";

export interface MulankText {
  n: number;
  planet: string;
  essence: string;
  strengths: string[];
  challenges: string[];
  work: string[];
  money: string[];
  relationships: string[];
  habits: string[];
  reflect: string[];
  myth?: string;
}

export const MULANK_DAYS: Record<number, number[]> = {
  1: [1, 10, 19, 28], 2: [2, 11, 20, 29], 3: [3, 12, 21, 30], 4: [4, 13, 22, 31], 5: [5, 14, 23],
  6: [6, 15, 24], 7: [7, 16, 25], 8: [8, 17, 26], 9: [9, 18, 27],
};

/** What each digit adds when it appears inside a two-digit birth day (a common reading of the component digits). */
const DIGIT_FLAVOUR: Record<number, string> = {
  0: "the 0 amplifies the number beside it", 1: "the 1 adds initiative", 2: "the 2 adds tact and sensitivity",
  3: "the 3 adds expression and optimism", 4: "the 4 adds method and a contrarian streak", 5: "the 5 adds versatility",
  6: "the 6 adds care and a sense of beauty", 7: "the 7 adds reflection", 8: "the 8 adds staying power", 9: "the 9 adds drive",
};

export const MULANK: Record<number, MulankText> = {
  1: {
    n: 1, planet: "Sun",
    essence: "The initiator. Mulank 1 is traditionally the number of beginnings: a self-starter who prefers to set the direction rather than follow one.",
    strengths: ["Starts things others only talk about", "Comfortable making decisions and owning them", "Original ideas and a clear personal style", "Recovers quickly from setbacks when there is a goal in sight"],
    challenges: ["Can find it hard to take advice or share credit", "Impatience with slower people and processes", "May take on everything alone rather than ask for help"],
    work: ["Does well with ownership: leading a team, a project or a business line", "Needs visible goals and room to decide", "Benefits from a trusted second person who handles detail and follow-up"],
    money: ["Earns best from initiatives they control", "Can spend on image or status; a simple monthly cap helps"],
    relationships: ["Generous and protective, wants to be admired", "Grows closer when they ask, not only tell", "Partners appreciate it when decisions are shared early"],
    habits: ["Morning routines suit this number: the first hour sets the day", "Regular outdoor light and movement", "Write down three decisions each week and review them on Sunday"],
    reflect: ["Where am I leading out of purpose, and where out of pride?", "Whose help would make this easier if I asked for it?"],
  },
  2: {
    n: 2, planet: "Moon",
    essence: "The diplomat. Mulank 2 is traditionally sensitive, imaginative and cooperative: someone who reads people well and does best in partnership.",
    strengths: ["Reads moods and unspoken needs", "Brings calm and cooperation to groups", "Imaginative, often artistic or musical", "Patient listener people trust with confidences"],
    challenges: ["Moods can swing with surroundings", "Hesitates on decisions to avoid upsetting anyone", "Takes criticism to heart"],
    work: ["Suits roles that need tact: client care, counselling, coordination, design, hospitality", "Works best with a reliable partner or team", "Gives better results with clear deadlines than with open-ended pressure"],
    money: ["Careful with money when calm, impulsive when upset", "Benefits from automatic savings so decisions don't depend on mood"],
    relationships: ["Deeply loyal and caring", "Needs reassurance and gentle honesty", "Should say what they need instead of hoping it is noticed"],
    habits: ["A steady sleep time does a lot for this number", "Time near water or quiet music to reset", "A short evening journal to let the day's feelings settle"],
    reflect: ["What am I feeling, and what is someone else's feeling I've picked up?", "What would I decide if no one could be disappointed?"],
  },
  3: {
    n: 3, planet: "Jupiter",
    essence: "The guide. Mulank 3 is traditionally linked with learning, optimism and teaching: someone who grows by understanding and enjoys passing knowledge on.",
    strengths: ["Learns quickly and explains well", "Optimistic and encouraging", "Principled, with a strong sense of right and wrong", "Often respected as an adviser"],
    challenges: ["Can lecture rather than listen", "Over-commits out of enthusiasm", "May resist taking orders from people they don't respect"],
    work: ["Suits teaching, training, advising, law, finance, publishing or any role that guides others", "Wants to grow in rank and responsibility over time", "Does well when knowledge is valued, not only speed"],
    money: ["Generous, sometimes to a fault", "Long-term planning suits this number better than quick trades"],
    relationships: ["Kind and dependable", "Values respect and shared values", "Should leave room for the partner's own views"],
    habits: ["Read or study something every week", "Keep a short list of commitments and say no to the rest", "Regular, moderate meals: this number tends to enjoy food"],
    reflect: ["Am I advising or listening right now?", "Which promise should I finish before making a new one?"],
  },
  4: {
    n: 4, planet: "Rahu",
    essence: "The reformer. Mulank 4 is traditionally unconventional and hard-working: someone who sees systems differently and questions the usual way of doing things.",
    strengths: ["Hard-working and methodical once committed", "Questions assumptions and spots flaws", "Good with technology, systems and new methods", "Stands by people others overlook"],
    challenges: ["Can feel like an outsider or misunderstood", "Argues for the sake of arguing at times", "Sudden changes of plan can unsettle progress"],
    work: ["Suits technology, engineering, research, reform, analysis and any role that fixes broken systems", "Does best with a clear structure to work within", "Benefits from partners who handle diplomacy"],
    money: ["Gains often come through effort and steady building, not luck", "Avoid unplanned speculation; a written plan helps"],
    relationships: ["Loyal to a few close people", "Values honesty over charm", "Explaining the 'why' behind their views avoids misunderstandings"],
    habits: ["A fixed weekly plan reduces restlessness", "Regular breaks from screens", "Physical work or exercise to clear mental tension"],
    reflect: ["Am I disagreeing because it's wrong, or because it's usual?", "What steady routine would make my ideas easier to carry out?"],
  },
  5: {
    n: 5, planet: "Mercury",
    essence: "The communicator. Mulank 5 is traditionally quick, adaptable and curious: someone who thinks fast, connects easily and thrives on variety.",
    strengths: ["Quick thinking and quick talking", "Adapts easily to people and places", "Commercial sense and a feel for deals", "Makes friends and contacts easily"],
    challenges: ["Gets bored with routine", "Starts many things, finishes fewer", "Nervous energy when under-stimulated"],
    work: ["Suits trade, sales, media, writing, travel, accounts, marketing and any role with variety", "Does well in business and negotiation", "Needs a checklist or partner to close the loose ends"],
    money: ["Can earn from several sources at once", "Benefits from separating business and personal money and tracking both"],
    relationships: ["Fun, lively company", "Needs mental connection and freedom", "Commitment grows when it doesn't feel like a cage"],
    habits: ["Short daily walks or movement to settle restlessness", "A single list for all open tasks", "Limit late-night screen time"],
    reflect: ["Which of my projects deserves to be finished first?", "Am I changing course for a reason, or for novelty?"],
  },
  6: {
    n: 6, planet: "Venus",
    essence: "The harmoniser. Mulank 6 is traditionally linked with love, beauty and responsibility: someone who creates warmth and comfort around them.",
    strengths: ["Creates beauty and comfort", "Responsible towards family and friends", "Charming and easy to like", "A natural host"],
    challenges: ["Can avoid conflict until it grows", "Takes on others' responsibilities", "Enjoys comfort a little too much at times"],
    work: ["Suits design, fashion, arts, hospitality, beauty, luxury goods, care work and client relations", "Does well where taste and people skills matter", "Prefers a pleasant, orderly workplace"],
    money: ["Spends on quality and home", "A budget line for 'comforts' keeps enjoyment guilt-free"],
    relationships: ["Affectionate and devoted", "Values harmony and shared plans", "Raise small issues early, kindly, before they build up"],
    habits: ["Keep one space at home calm and beautiful", "Balance rich food with regular activity", "Time for music, art or creative work each week"],
    reflect: ["What am I avoiding saying to keep the peace?", "Which responsibility is truly mine, and which can I hand back?"],
  },
  7: {
    n: 7, planet: "Ketu",
    essence: "The seeker. Mulank 7 is traditionally reflective, intuitive and independent: someone who looks beneath the surface and values inner understanding.",
    strengths: ["Strong intuition and insight", "Original thinking and research ability", "Calm in a crisis", "Comfortable with their own company"],
    challenges: ["Can seem distant or hard to read", "Doubts or second-guesses plans", "May drift from practical matters"],
    work: ["Suits research, analysis, healing, spiritual or philosophical work, writing and specialist roles", "Does best with independence and quiet time", "Benefits from a practical partner for money and logistics"],
    money: ["Earns well from specialist knowledge", "Simple systems (automatic bills, a fixed savings rule) stop money from being neglected"],
    relationships: ["Deep and sincere once trust is built", "Needs space; partners do best not taking it personally", "Sharing thoughts out loud prevents misunderstandings"],
    habits: ["Daily quiet time or meditation", "Time in nature", "A regular check-in with friends so solitude doesn't become isolation"],
    reflect: ["What do I sense but haven't said?", "What practical step would ground today's insight?"],
  },
  8: {
    n: 8, planet: "Saturn",
    essence: "The builder. Mulank 8 is traditionally the number of discipline, endurance and responsibility: someone whose results tend to come through sustained effort and grow steadily over time.",
    strengths: ["Patient, persistent and serious about commitments", "Manages money, people and resources responsibly", "Handles pressure and long timelines", "Often becomes the dependable person others rely on"],
    challenges: ["Can feel that life demands more effort from them than from others", "May hide feelings behind duty", "Risk of overwork and of seeing setbacks as personal failure"],
    work: ["Suits management, operations, finance, law, property, trade, administration, engineering and any role that builds over years", "Does well with long-term goals and measurable progress", "Gains from mentors who have walked the same road"],
    money: ["Often builds wealth slowly through saving, property or a steady business", "Benefits from long-term plans more than quick gains", "Generosity to workers and helpers is a traditional recommendation for this number"],
    relationships: ["Loyal, protective and serious about commitment", "Shows love through actions and responsibility more than words", "Partners appreciate it when they say the warm things out loud too"],
    habits: ["A fixed daily routine with real rest built in", "Regular stretching or walking for a body that carries tension", "One evening a week with no work at all"],
    reflect: ["Am I working hard because it matters, or because rest feels undeserved?", "What have I already built that I haven't acknowledged?"],
    myth: "Some popular traditions call 8 an unlucky number. This reading does not: in the planetary convention 8 is Saturn's number, associated with effort, patience and lasting results, and nothing about a birth date makes misfortune certain.",
  },
  9: {
    n: 9, planet: "Mars",
    essence: "The warrior. Mulank 9 is traditionally energetic, courageous and big-hearted: someone who acts quickly and stands up for people and causes.",
    strengths: ["Courage and decisiveness", "High energy and drive", "Protective of family and friends", "Finishes what others abandon when they care about it"],
    challenges: ["Quick temper", "Impatience and risk-taking", "Can make enemies by speaking too bluntly"],
    work: ["Suits defence, sport, surgery, engineering, property, emergency work, entrepreneurship and competitive fields", "Does well with challenges and clear targets", "Benefits from a cooling-off rule before big decisions"],
    money: ["Earns through effort and initiative", "Avoid impulsive purchases and risky bets; wait 24 hours on big spends"],
    relationships: ["Passionate and loyal", "Needs a partner who can match their energy", "Learning to pause before reacting changes a lot"],
    habits: ["Daily vigorous exercise to channel energy", "Count to ten (really) before replying when angry", "Enough sleep: this number tends to run on adrenaline"],
    reflect: ["Is this a fight worth having?", "Where could my energy protect someone today?"],
  },
};

/** How the day itself was reduced, e.g. "26 → 2 + 6 = 8". */
export function mulankWorking(day: number): string {
  if (day < 10) return `${day} (already a single digit)`;
  const steps: string[] = [];
  let n = day;
  while (n > 9) {
    const digits = String(n).split("").map(Number);
    const sum = digits.reduce((a, d) => a + d, 0);
    steps.push(`${digits.join(" + ")} = ${sum}`);
    n = sum;
  }
  return `${day} → ${steps.join(" → ")}`;
}

/** The flavour each digit of a two-digit birth day adds (a common practice; stated as such). */
export function dayFlavour(day: number): string | null {
  if (day < 10) return null;
  const [a, b] = String(day).split("").map(Number);
  return `Born on the ${ord(day)}, the two digits add their own shades: ${DIGIT_FLAVOUR[a]}, and ${DIGIT_FLAVOUR[b]}. This is a common way of reading the day, not a separate number.`;
}

/** The current personal year seen through the Mulank: a timing note, not a forecast. */
export function yearForMulank(mulank: number, personalYear: number): string {
  const same = mulank === personalYear;
  const effort = [4, 8].includes(personalYear);
  const people = [2, 6].includes(personalYear);
  const start = personalYear === 1, end = personalYear === 9, inward = personalYear === 7;
  const t = MULANK[mulank];
  if (same) return `Your personal year matches your Mulank (${mulank}). Years like this tend to feel natural: ${t.strengths[0].toLowerCase()} comes easily, and so does ${t.challenges[0].toLowerCase()}. Lean on the first and watch the second.`;
  if (start) return `A personal year 1 is a year of beginnings. For a Mulank ${mulank}, the best start is the one that uses your strength: ${t.strengths[0].toLowerCase()}.`;
  if (end) return `A personal year 9 is a year of finishing and clearing. For a Mulank ${mulank}, that may mean letting go of what feeds the challenge: ${t.challenges[0].toLowerCase()}.`;
  if (inward) return `A personal year 7 asks for reflection. Mulank ${mulank} can use it well by returning to these questions: ${t.reflect[0]}`;
  if (effort) return `A personal year ${personalYear} is about building. Mulank ${mulank}'s habit to rely on: ${t.habits[0].charAt(0).toLowerCase() + t.habits[0].slice(1)}.`;
  if (people) return `A personal year ${personalYear} brings people and responsibilities to the front. For Mulank ${mulank}: ${t.relationships[2].charAt(0).toLowerCase() + t.relationships[2].slice(1)}.`;
  return `A personal year ${personalYear} brings variety and movement. Mulank ${mulank} does best keeping one anchor: ${t.habits[0].charAt(0).toLowerCase() + t.habits[0].slice(1)}.`;
}
