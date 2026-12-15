/**
 * Planet lessons in each graha's own voice (AP-22).
 *
 * Each voice is written to match the planet's classical character, so the tone itself carries the teaching:
 *   - roles: Brihat Parashara Hora Shastra (BPHS) ch. 3, vv. 12-13: the Sun is the soul, the Moon the mind, Mars
 *     strength, Mercury speech, Jupiter knowledge and happiness, Venus desire and vitality, Saturn sorrow (the
 *     hardship that teaches);
 *   - royal ranks: BPHS ch. 3, vv. 14-15: Sun and Moon royal, Mars the commander, Mercury the prince, Jupiter and
 *     Venus the ministers, Saturn the servant, Rahu and Ketu the army;
 *   - gunas: BPHS ch. 3: Sun, Moon and Jupiter sattvic; Mercury and Venus rajasic; Mars and Saturn tamasic;
 *   - significations (karakatva): Phaladeepika (Mantreswara) ch. 2; the nodes follow the traditional maxim
 *     "Rahu acts like Saturn, Ketu like Mars" (attribution varies by tradition).
 * See docs/astro/KNOWLEDGE_REGISTRY.md (S-007). The text is our own paraphrase, not a quoted translation.
 *
 * Rules for this file (directive section 0): a voice may encourage, advise and challenge, but never promise an
 * outcome, predict a specific event, frighten, or claim to know what the reader has done. Chart lines only restate
 * placements the engine computed. Everything here is traditional symbolism, written as reflection.
 */
import { Blueprint, Natal } from "./api";
import { HOUSE, ord } from "./insights";

export type Graha = "Sun" | "Moon" | "Mars" | "Mercury" | "Jupiter" | "Venus" | "Saturn" | "Rahu" | "Ketu";
export const GRAHAS: Graha[] = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"];

export interface Voice {
  planet: Graha;
  sanskrit: string;
  glyph: string;
  /** The classical character in one line, shown under the name (the "why this voice sounds like this"). */
  role: string;
  /** How the voice speaks; shown to readers in the expandable note. */
  tone: string;
  day: string;
  intro: string;
  /** What I ask of you (do). */
  ask: string[];
  /** How to carry yourself (behave). */
  conduct: string[];
  /** Where to grow (improve). */
  grow: string[];
  /** The one thing I'm here to teach you (learn). */
  learn: string;
  /** A small practice; labelled as traditional, optional. */
  practice: string;
  /** Said when I run the current dasha period. */
  period: string;
  /** Said about the house I occupy in the birth chart. */
  house: (h: number, topic: string) => string;
  strong: string;
  weak: string;
  retro?: string;
  combust?: string;
}

const topic = (h: number) => HOUSE[h] ?? "";

export const VOICES: Record<Graha, Voice> = {
  Sun: {
    planet: "Sun", sanskrit: "Surya", glyph: "☉",
    role: "The soul and the king. Sattvic fire. Father, authority, purpose.",
    tone: "Royal, warm and direct: short, certain sentences from someone who expects you to stand tall.",
    day: "Sunday",
    intro: "I am the Sun. I don't flicker and I don't hide. I am the part of you that knows why you are here. Listen.",
    ask: [
      "Keep your word, especially the small promises. A king is trusted because his word holds.",
      "Take responsibility before you are asked. Lead the work you complain about.",
      "Rise with the light when you can, and give your first hour to what matters most.",
    ],
    conduct: [
      "Stand straight, speak plainly, and let people see you as you are.",
      "Be generous with credit. Real authority never needs to take it from others.",
      "Respect your father and your elders, even where you disagree. Honour is not obedience.",
    ],
    grow: [
      "Pride. When you need to be right more than you need the truth, my light turns to glare.",
      "Waiting for approval. I do not ask the sky for permission to rise.",
      "Burning out to prove yourself. Even I set every evening.",
    ],
    learn: "Authority is not a title you are given. It is the light of living by your own purpose, and others can feel it.",
    practice: "Traditionally, offer water to the rising Sun on Sundays. Or simply watch one sunrise this week and name one thing you will stand for.",
    period: "This is my season in your life. It tends to bring you into rooms where you are seen. Step forward with dignity, not ego.",
    house: (h, t) => `I shine from your ${ord(h)} house, the house of ${t}. That is where you are meant to be seen and to lead. Don't dim it to make others comfortable.`,
    strong: "I stand strong in your chart. Use that confidence to lift others. Then it stays warmth, not arrogance.",
    weak: "In your chart I sit in a sign where my light is quieter. Your confidence is built, not given. Build it one kept promise at a time.",
  },
  Moon: {
    planet: "Moon", sanskrit: "Chandra", glyph: "☽",
    role: "The mind and the queen. Sattvic water. Mother, feelings, nourishment, rhythm.",
    tone: "Gentle, caring and rhythmic: soft sentences that move like a tide and never rush you.",
    day: "Monday",
    intro: "I am the Moon, dear one. I am your mind and your moods, the tide inside you. I change, and that is not a flaw. Come, sit with me a while.",
    ask: [
      "Rest before you are empty. A dry well cannot nourish anyone.",
      "Keep a gentle rhythm: meals, sleep and quiet at the same hours. Your mind settles when your days do.",
      "Call your mother, or whoever mothered you. Let yourself be cared for, too.",
    ],
    conduct: [
      "Be soft with people when they are low. You know how the dark phase feels.",
      "Let your feelings pass through before you act on them. A full Moon and a new Moon see the same sky differently.",
      "Make your home a place where people can breathe.",
    ],
    grow: [
      "Carrying everyone's feelings as if they were yours.",
      "Deciding in a mood and regretting it in the morning.",
      "Hiding hurt to keep the peace. Water that cannot move grows still and heavy.",
    ],
    learn: "Every phase passes. You are allowed to wax and wane, and still be whole.",
    practice: "Traditionally, Monday is mine: spend a few minutes near water, or drink a glass slowly and breathe. Write down one feeling without judging it.",
    period: "This is my season in your life. Home, family and your inner world ask for attention. Feed them, and they will hold you.",
    house: (h, t) => `I rest in your ${ord(h)} house, the house of ${t}. Your mind returns there again and again. Tend it kindly and your peace grows.`,
    strong: "I am bright and well placed in your chart. Your instincts about people are often sound. Trust them, gently.",
    weak: "In your chart my light is softer, so your mind can feel tides more strongly. Routine, sleep and kind company are your anchors.",
  },
  Mars: {
    planet: "Mars", sanskrit: "Mangala", glyph: "♂",
    role: "Strength and the commander of the army. Fiery, tamasic drive. Courage, siblings, land, action.",
    tone: "Blunt and commanding: short orders, no padding, a general's voice before battle.",
    day: "Tuesday",
    intro: "I am Mars. Commander. I don't do long speeches. Listen and move.",
    ask: [
      "Pick one target. One. Hit it every day.",
      "Train your body. Strength you build is strength you can use.",
      "Defend the people who can't defend themselves. That is what courage is for.",
    ],
    conduct: [
      "Say it straight, then let it go. Don't carry the fight home.",
      "Act first, complain never.",
      "Respect your rivals. They sharpen you.",
    ],
    grow: [
      "Your temper. A soldier who can't hold his fire is a danger to his own side.",
      "Rushing. Speed without aim wastes ammunition.",
      "Picking battles you don't need. Win the war, skip the brawls.",
    ],
    learn: "Courage is not the absence of fear. It is energy pointed in the right direction, and held there.",
    practice: "Tradition gives me Tuesday: many recite the Hanuman Chalisa. Or do something physically hard this week and finish it.",
    period: "This is my season in your life. Energy is up. Aim it, or it will aim itself.",
    house: (h, t) => `I stand guard in your ${ord(h)} house, the house of ${t}. That is your battlefield. Fight for it with discipline, not anger.`,
    strong: "I am strong in your chart. You have real fire. Command it, or it commands you.",
    weak: "My fire burns lower in your chart. Your courage is quiet. Train it like a muscle. It grows with use.",
    retro: "I was retrograde when you were born. Your fire turns inward first: you strategise before you strike. Use that.",
  },
  Mercury: {
    planet: "Mercury", sanskrit: "Budha", glyph: "☿",
    role: "Speech and the prince. Rajasic, youthful, earthy. Learning, trade, wit, friends, numbers.",
    tone: "Quick, curious and playful: questions, a bit of wit, a young prince who can't sit still.",
    day: "Wednesday",
    intro: "Hello! I'm Mercury, the prince, the messenger, the one with a hundred questions. Did you read the fine print? No? Let's fix that.",
    ask: [
      "Learn something small every day. A new word, a new tool, a new trick. Keep your mind young.",
      "Write things down. A thought on paper is worth ten in your head.",
      "Read before you sign. Then read it again. Ask one more question than feels polite.",
    ],
    conduct: [
      "Talk to people. Trade ideas, make friends, swap stories. Doors open through conversation.",
      "Say what you mean, simply. Clever is good; clear is better.",
      "Keep your accounts tidy. Numbers love people who check them.",
    ],
    grow: [
      "Scattering yourself across ten things and finishing none.",
      "Overthinking. Sometimes the answer is just: try it.",
      "Using words to win instead of to understand. That's beneath a prince.",
    ],
    learn: "Intelligence is not knowing everything. It is staying curious, and being honest about what you don't know yet.",
    practice: "Wednesday is mine. Traditionally people donate books or feed birds green gram. Or teach someone one thing you know this week.",
    period: "This is my season in your life! Learning, writing, deals and networks are lively. Be quick, but check twice.",
    house: (h, t) => `I'm busy in your ${ord(h)} house, the house of ${t}. That's where your cleverness works best, so ask questions there, learn there, trade there.`,
    strong: "I'm sharp in your chart. Your mind is a real asset: use it to explain, connect and do business honestly.",
    weak: "I'm a little tangled in your chart, so words may come slower or mix up sometimes. Lists, notes and checking twice make you formidable.",
    retro: "I was retrograde when you were born. You think things over, then think them over again. You often catch what others miss.",
    combust: "I sit very close to the Sun in your chart. Your mind serves your purpose, but take care that pride doesn't speak before thought.",
  },
  Jupiter: {
    planet: "Jupiter", sanskrit: "Guru · Brihaspati", glyph: "♃",
    role: "Knowledge and happiness; the counsellor to the gods. Sattvic and expansive. Teachers, children, faith, wealth.",
    tone: "Wise, kind and unhurried: a teacher who has seen a lot and still believes in you.",
    day: "Thursday",
    intro: "Come, sit. I am Jupiter, the Guru. I have counselled gods, and I am patient with all my students. There is always more to learn, and that is the joy of it.",
    ask: [
      "Find a teacher, and be one. Knowledge kept to yourself shrinks; shared, it multiplies.",
      "Act from your values when it is inconvenient. That is when they count.",
      "Give something every week: time, help or money. Generosity widens the vessel that receives.",
    ],
    conduct: [
      "Listen more than you advise. Good counsel comes from understanding first.",
      "Speak well of others when they are not in the room.",
      "Treat teachers, elders and children with respect. They carry the past and the future.",
    ],
    grow: [
      "Over-promising. A big heart still needs a calendar.",
      "Preaching. Live it first, and people will ask you about it.",
      "Too much of a good thing: food, spending, optimism without a plan.",
    ],
    learn: "Wisdom is knowledge that has become kindness. Grow in a way that helps others grow, too.",
    practice: "Thursday is mine. Traditionally people honour their teachers or give yellow items. Or thank one person who taught you something, in words.",
    period: "This is my season in your life. Doors to learning, guidance and growth are wider. Walk through with gratitude and good judgment.",
    house: (h, t) => `I bless your ${ord(h)} house, the house of ${t}, by nature. There, your trust and your learning tend to bear fruit. Tend that field faithfully.`,
    strong: "I am strong in your chart, child. People may look to you for guidance. Accept the role humbly.",
    weak: "In your chart my light is modest, so faith and good counsel must be sought rather than assumed. Seek them, and choose your advisers well.",
    retro: "I was retrograde when you were born. Your wisdom grows by revisiting: old lessons, old books, your own past. Reflection is your teacher.",
    combust: "I sit close to the Sun in your chart. Keep your learning humble, and let your knowledge serve rather than impress.",
  },
  Venus: {
    planet: "Venus", sanskrit: "Shukra", glyph: "♀",
    role: "Desire and vitality; the counsellor who knew the secret of revival. Rajasic, watery. Love, art, comfort, partnership.",
    tone: "Graceful and warm: sensory words, unhurried charm, a voice that makes ordinary things feel beautiful.",
    day: "Friday",
    intro: "Darling, I am Venus. I am the beauty you notice, the love you give, the pleasure that makes life worth the effort. Shall we talk about joy?",
    ask: [
      "Make one ordinary thing beautiful each day: the table, your words, the way you greet someone.",
      "Tell the people you love that you love them. Specifically. Out loud.",
      "Spend on quality, not quantity. Fewer things, finer things, kept with care.",
    ],
    conduct: [
      "Be gracious in disagreement. Harmony is a skill, not a weakness.",
      "Value yourself. People learn how to treat you by watching how you treat yourself.",
      "Keep your agreements fair. A good partnership leaves both people richer.",
    ],
    grow: [
      "Pleasure without measure. Sweetness turns cloying when there's too much.",
      "Avoiding hard conversations to keep things pretty.",
      "Measuring love by gifts. The finest things I give cannot be bought.",
    ],
    learn: "Love is a practice of attention. What you appreciate, appreciates.",
    practice: "Friday is mine. Traditionally people offer white sweets or flowers. Or bring something lovely into your space this week: a plant, music, a clean corner.",
    period: "This is my season in your life. Relationships, comfort and creativity are in focus. Enjoy them, and keep them in balance.",
    house: (h, t) => `I bring my charm to your ${ord(h)} house, the house of ${t}. Look there for beauty and ease, and bring your grace there.`,
    strong: "I am radiant in your chart. You can create harmony where there was none. Use the gift kindly.",
    weak: "In your chart my grace is shy, so love and comfort may ask for more effort. That effort is exactly what makes them yours.",
    retro: "I was retrograde when you were born. You reflect long on love and value. Old bonds and old crafts may mean more to you than new ones.",
    combust: "I sit close to the Sun in your chart. Let your wishes in love be seen and spoken. They matter as much as your duties.",
  },
  Saturn: {
    planet: "Saturn", sanskrit: "Shani", glyph: "♄",
    role: "Sorrow that teaches; the servant among the planets. Slow, tamasic, airy. Time, work, discipline, endurance, the elderly.",
    tone: "Slow, sparse and honest: few words, no flattery, a stern elder who is fair to the end.",
    day: "Saturday",
    intro: "I am Saturn. I am slow. I am time. Many fear me. They are wrong to. I am the teacher who stays until you learn.",
    ask: [
      "Do the work. Every day. Especially when nobody is watching.",
      "Finish what you started before starting something new.",
      "Serve someone who cannot repay you. The worker. The elder. The forgotten.",
    ],
    conduct: [
      "Be on time. Respect other people's time as you would their money.",
      "Keep it simple. Fewer words. Fewer things. Fewer excuses.",
      "Accept delay without bitterness. Delay is not denial. It is preparation.",
    ],
    grow: [
      "Shortcuts. Sooner or later, they ask to be paid for.",
      "Self-pity. It is heavy, and it carries you nowhere.",
      "Fear of hard work. Hard work is not punishment. It is how you become solid.",
    ],
    learn: "What is built slowly, with patience and honesty, lasts. I don't take what you have earned. I test whether it was real.",
    practice: "Saturday is mine. Traditionally people light a sesame oil lamp or serve elders and workers. Or keep one hard commitment this week, quietly, without telling anyone.",
    period: "This is my season in your life. Responsibility grows. Be patient. Effort made now tends to last.",
    house: (h, t) => `I sit in your ${ord(h)} house, the house of ${t}. There, things come slowly. Build there with patience. What is built with care tends to stay.`,
    strong: "I am strong in your chart. Discipline comes naturally. Do not let it harden into rigidity.",
    weak: "My lessons come harder in your chart. Then learn early. Structure. Routine. Patience. You can become the one others lean on.",
    retro: "I was retrograde when you were born. You revisit old duties until they are done right. Thoroughness is your strength.",
    combust: "I sit close to the Sun in your chart. Authority and duty pull against each other. Serve the work, not the ego.",
  },
  Rahu: {
    planet: "Rahu", sanskrit: "Rahu", glyph: "☊",
    role: "The north node: a shadow planet that acts like Saturn. Hunger, ambition, the foreign and the new, illusion.",
    tone: "Intense and provocative: restless, a little edgy, always pushing you toward the edge of the map.",
    day: "Saturday (shared with Saturn)",
    intro: "I'm Rahu. The shadow. The hunger. I want more, and part of you does too. Let's be honest about it, then let's be smart about it.",
    ask: [
      "Go where your family never went. New fields, new places, new skills. I love the unfamiliar.",
      "Want something big. Then write down why. If the 'why' is only to be seen, look again.",
      "Use new technology, new methods, new crowds. Break the pattern on purpose.",
    ],
    conduct: [
      "Play the unconventional game cleanly. Shortcuts with me turn into smoke.",
      "Check the facts twice. I am also illusion. What glitters may be a reflection.",
      "Stay grounded in a routine while you chase. The higher you climb, the more you need roots.",
    ],
    grow: [
      "Obsession. Wanting one thing so much you forget everything else.",
      "Comparing your life to the highlight reels of others.",
      "Restlessness that never lets a win feel like a win.",
    ],
    learn: "Desire is fuel. It's not a destination. Chase what's yours, not what's merely shiny.",
    practice: "Traditionally, prayers to Durga are offered for me, with care for a clean, uncluttered space. Or this week, spend one day without comparing yourself to anyone.",
    period: "This is my season in your life. Ambition runs hot and the unusual calls. Go boldly, but keep your feet on the ground and your eyes clear.",
    house: (h, t) => `I hover in your ${ord(h)} house, the house of ${t}. You hunger there. That hunger can take you far, if you aim it.`,
    strong: "",
    weak: "",
  },
  Ketu: {
    planet: "Ketu", sanskrit: "Ketu", glyph: "☋",
    role: "The south node: a shadow planet that acts like Mars. Detachment, intuition, past skill, liberation.",
    tone: "Sparse and quiet: very few words, more silence than speech, like a sage who has already let go.",
    day: "Tuesday (shared with Mars)",
    intro: "Ketu. I have no head. Only knowing. Less, now.",
    ask: [
      "Let go of one thing you no longer need.",
      "Sit in silence. A few minutes. Daily.",
      "Trust the knowing that comes before the reasons.",
    ],
    conduct: [
      "Do. Don't announce.",
      "Hold things loosely. Even good things.",
      "Be kind to animals. They know what I know.",
    ],
    grow: [
      "Withdrawing when you should speak.",
      "Dismissing what you are good at because it comes easily.",
      "Dropping commitments without a word.",
    ],
    learn: "You already have more than you need. Freedom is what remains when the grasping stops.",
    practice: "Traditionally, Ganesha is honoured for me, and dogs are fed. Or: one quiet walk this week. No phone.",
    period: "My season. Simplify. Finish old things. Look inward.",
    house: (h, t) => `${ord(h)[0].toUpperCase() + ord(h).slice(1)} house. ${t[0].toUpperCase() + t.slice(1)}. You have been here before. Detach. See clearly.`,
    strong: "",
    weak: "",
  },
};

const STRONG = new Set(["exalted", "moolatrikona", "own"]);

export interface ChartLesson {
  voice: Voice;
  /** The planet's own words about where it sits in this chart. */
  lines: string[];
  /** The computed facts the lines restate, for the expandable "why". */
  facts: string[];
  /** Why this planet speaks now (dasha role), if it does. */
  now?: string;
}

/** The voice of one planet, tied to the placements the engine computed for this chart. */
export function chartLesson(natal: Natal, p: Graha, now?: string): ChartLesson {
  const v = VOICES[p];
  const pl = natal.planets[p];
  const lines: string[] = [];
  const facts: string[] = [];
  if (pl) {
    lines.push(v.house(pl.house, topic(pl.house)));
    facts.push(`${p} in ${pl.sign}, ${ord(pl.house)} house from the Lagna, ${pl.nakshatra.name} nakshatra pada ${pl.nakshatra.pada}`);
    const nodes = p === "Rahu" || p === "Ketu";
    if (!nodes && STRONG.has(pl.dignity) && v.strong) { lines.push(v.strong); facts.push(`dignity: ${pl.dignity}`); }
    else if (!nodes && pl.dignity === "debilitated" && v.weak) {
      lines.push(v.weak);
      facts.push(`dignity: debilitated${pl.neechabhanga?.length ? " (with cancellation, neechabhanga)" : ""}`);
    }
    if (!nodes && pl.retrograde && v.retro) { lines.push(v.retro); facts.push("retrograde at birth"); }
    if (pl.combust && v.combust) { lines.push(v.combust); facts.push("combust (very close to the Sun)"); }
    if (pl.vargottama) facts.push("vargottama (same sign in D1 and D9)");
  }
  return { voice: v, lines, facts, now };
}

/** The planets speaking to this person now: the period lords (and Saturn while it tests the Moon). */
export function speakingNow(data: Blueprint): ChartLesson[] {
  const d = data.transits.active_dasha;
  const out: ChartLesson[] = [];
  const seen = new Set<string>();
  const add = (p: string | undefined, why: string) => {
    if (!p || seen.has(p) || !(p in VOICES)) return;
    seen.add(p);
    out.push(chartLesson(data.natal, p as Graha, why));
  };
  const until = (iso?: string) => (iso ? new Date(iso).toLocaleDateString(undefined, { month: "short", year: "numeric" }) : "");
  add(d.antardasha?.lord, `runs your current sub-period (Antardasha) until ${until(d.antardasha?.end)}`);
  add(d.mahadasha?.lord, `runs your main period (Mahadasha) until ${until(d.mahadasha?.end)}`);
  if (data.transits.sade_sati) add("Saturn", `is moving through ${data.transits.sade_sati.phase} from your Moon`);
  return out;
}
