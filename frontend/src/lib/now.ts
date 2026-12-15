/**
 * The "Now" tab (AP-18, AP-11): what matters now, what you might notice, what you can do, when to look again, and
 * the reason after. Built only from what the engine computed for this chart (active dasha periods, today's transits,
 * Sade Sati, upcoming events, open life windows). No event is claimed to have happened; every theme is a planning
 * prompt with an alternative reading, and the reasons stay one tap away for anyone who wants them.
 */
import { Blueprint, LifeKind, LifeReading, LifeTeaser } from "./api";
import { ord } from "./insights";

/** Plain-language life areas for each house (whole-sign from the Lagna). */
export const AREA: Record<number, string> = {
  1: "you, your health and your direction", 2: "money, family and how you speak", 3: "effort, skills and siblings",
  4: "home, family peace and property", 5: "ideas, children, studies and investments", 6: "daily work, health habits and rivals",
  7: "your partner and partnerships", 8: "change, shared money and the unexpected", 9: "luck, teachers, learning and travel",
  10: "work, career and reputation", 11: "income, networks and friends", 12: "rest, expenses, travel abroad and letting go",
};
const SHORT: Record<number, string> = {
  1: "Yourself", 2: "Money & family", 3: "Effort & skills", 4: "Home", 5: "Ideas & children", 6: "Daily work & health",
  7: "Partnerships", 8: "Change", 9: "Luck & learning", 10: "Career", 11: "Income & friends", 12: "Rest & expenses",
};
/** Things people commonly notice when a house is active: possibilities, never claims about the reader. */
const NOTICE: Record<number, string[]> = {
  1: ["more attention on your health, looks or energy", "a wish to set a new personal direction"],
  2: ["money decisions coming up, earning or spending", "family matters asking for time", "your words carrying more weight than usual"],
  3: ["more calls, messages, short trips or paperwork", "a push to start something on your own effort"],
  4: ["home, property or a parent needing attention", "a stronger need for quiet and comfort"],
  5: ["new ideas or a creative project", "children, students or studies asking for time", "interest in investing or taking a calculated chance"],
  6: ["a heavier workload or a backlog to clear", "health routines asking to be fixed", "competition or a disagreement to handle calmly"],
  7: ["a partner, client or business partner taking centre stage", "agreements or contracts to discuss"],
  8: ["changes you did not plan", "shared money, taxes, insurance or loans to sort out", "interest in research or what lies beneath the surface"],
  9: ["a teacher, mentor or elder playing a role", "travel or study plans", "questions about belief and meaning"],
  10: ["more responsibility or visibility at work", "a review of your role, business or reputation"],
  11: ["new income opportunities or contacts", "friends and networks becoming useful", "a long-held wish moving closer"],
  12: ["more expenses or a need to budget", "a wish to rest, travel or get away", "interest in spiritual practice or quiet time"],
};
/** One low-risk action per house. */
const ACT: Record<number, string> = {
  1: "Book a basic health check or fix one daily habit this week.",
  2: "Write down this month's income and spending, and name one saving goal.",
  3: "Send the message you have been postponing, and finish one piece of paperwork.",
  4: "Spend one evening fully at home, and fix one thing in the house that bothers you.",
  5: "Give one idea an hour of real work, and talk to a child or student about what excites them.",
  6: "Clear the oldest item on your to-do list, and set a fixed time for exercise.",
  7: "Have one honest, calm conversation with your partner or business partner about what each of you needs.",
  8: "Check one financial document (insurance, loan or tax) and note any date that matters.",
  9: "Call a mentor or elder for advice, or start a short course.",
  10: "List the three work results people will judge you on this quarter, and move one forward today.",
  11: "Reconnect with two people in your network, and ask one of them for something specific.",
  12: "Set a spending limit for the month, and plan one proper rest day.",
};
const PLANET_DO: Record<string, string> = {
  Sun: "Take visible responsibility for one thing.", Moon: "Protect your sleep and keep a steady routine.",
  Mars: "Choose one goal and act on it daily.", Mercury: "Learn, write and read the fine print.",
  Jupiter: "Seek good advice and plan for the long term.", Venus: "Invest time in relationships and in beauty around you.",
  Saturn: "Commit to slow, steady work; finish before you start new things.", Rahu: "Try the new thing, but check the facts twice.",
  Ketu: "Simplify and finish old business.",
};

export interface NowTheme {
  id: string;
  /** "new" when it began recently or is days away; "continuing" otherwise. */
  status: "new" | "continuing" | "coming";
  label: string;
  title: string;
  notice: string[];
  actions: string[];
  window: string;
  alt: string;
  why: string[];
}
export interface NowView {
  asOf: string;
  themes: NowTheme[];
  revisit: { when: string; what: string } | null;
  focus: { house: number; label: string }[];
}

const DAY = 86400000;
const date = (iso: string, tz: string) => new Date(iso).toLocaleDateString(undefined, { timeZone: tz, day: "numeric", month: "short", year: "numeric" });

/** Houses a planet rules and occupies (whole-sign), most specific first, without duplicates. */
function housesOf(data: Blueprint, p: string): number[] {
  const n = data.natal;
  const placed = n.planets[p]?.house;
  const owned = p === "Rahu" || p === "Ketu" ? [] : n.functional_nature[p]?.houses_owned ?? [];
  return Array.from(new Set([placed, ...owned].filter((h): h is number => !!h)));
}

export function buildNow(data: Blueprint, now = new Date()): NowView {
  const { natal, transits, upcoming } = data;
  const tz = natal.birth.timezone;
  const d = transits.active_dasha;
  const themes: NowTheme[] = [];
  const t = now.getTime();

  // 1. The current sub-period: the most personal, time-bound driver the chart offers.
  const md = d.mahadasha, ad = d.antardasha, pd = d.pratyantardasha;
  if (ad && md) {
    const hs = housesOf(data, ad.lord).slice(0, 2);
    const started = new Date(ad.start).getTime();
    const fresh = t - started < 45 * DAY;
    const nature = natal.functional_nature[ad.lord]?.nature;
    themes.push({
      id: "period",
      status: fresh ? "new" : "continuing",
      label: fresh ? `New since ${date(ad.start, tz)}` : "Your current chapter",
      title: `Focus on ${hs.map((h) => AREA[h]).join(", and ") || "steady progress"}`,
      notice: hs.flatMap((h) => NOTICE[h].slice(0, 2)).slice(0, 3),
      actions: [ACT[hs[0]] ?? PLANET_DO[ad.lord], PLANET_DO[ad.lord]].filter(Boolean),
      window: `${date(ad.start, tz)} to ${date(ad.end, tz)}${pd ? `. A finer sub-period of ${pd.lord} runs until ${date(pd.end, tz)}` : ""}.`,
      alt: `If none of this fits, that is normal. The same period can also show up as inner work on ${hs.length ? SHORT[hs[hs.length - 1]].toLowerCase() : "your priorities"} rather than outer events.`,
      why: [
        `You are in ${md.lord} Mahadasha (until ${date(md.end, tz)}) with ${ad.lord} Antardasha (Vimshottari dasha from your Moon's nakshatra).`,
        ...hs.map((h) => `${ad.lord} ${natal.planets[ad.lord]?.house === h ? "sits in" : "rules"} your ${ord(h)} house (${AREA[h]}).`),
        ...(nature ? [`For your rising sign, ${ad.lord} is a ${nature.toLowerCase()} planet.`] : []),
      ],
    });
  }

  // 2. An event close at hand (exact time computed by the transit scanner).
  const soon = upcoming.filter((e) => {
    const at = new Date(e.exact_utc).getTime();
    return at >= t - DAY && at - t < 21 * DAY && e.severity >= 6;
  }).sort((a, b) => b.severity - a.severity)[0];
  if (soon) {
    const days = Math.max(0, Math.round((new Date(soon.exact_utc).getTime() - t) / DAY));
    themes.push({
      id: `event-${soon.id}`,
      status: "coming",
      label: days === 0 ? "Today" : `In ${days} day${days === 1 ? "" : "s"}`,
      title: soon.title,
      notice: soon.analysis?.domains.slice(0, 2).map((x) => `${x.domain}: ${x.text}`) ?? [soon.summary],
      actions: soon.analysis?.dos.slice(0, 2) ?? ["Keep the day lightly planned, and avoid rushing big decisions on it."],
      window: soon.analysis ? `Begins ${soon.analysis.timeline.start}, peaks ${soon.analysis.timeline.peak}, settles ${soon.analysis.timeline.end}.` : `Exact on ${date(soon.exact_utc, tz)}.`,
      alt: "Exact astronomical times are precise; what you feel around them varies a lot from person to person.",
      why: soon.analysis?.mechanics.slice(0, 3) ?? [soon.summary],
    });
  }

  // 3. Saturn's long test from the Moon, or Jupiter's year-long support: whichever is more personal now.
  const sat = transits.planets.Saturn, jup = transits.planets.Jupiter;
  if (transits.sade_sati && sat) {
    themes.push({
      id: "saturn",
      status: "continuing",
      label: "A long chapter (about 2.5 years per sign)",
      title: `Saturn asks for patience: ${AREA[sat.house_from_lagna]}`,
      notice: ["things taking longer than you planned", "more responsibility, often for others", "a clearer sense of what is worth keeping"],
      actions: ["Keep routines tight and promises realistic.", "Build a small savings buffer; Saturn rewards steady effort."],
      window: "Saturn changes sign about every 2.5 years, so this is a backdrop, not a single event.",
      alt: "Many people remember these years as the time they became solid and dependable, not only as hard years.",
      why: [`Saturn is ${ord(sat.house_from_moon)} from your natal Moon: ${transits.sade_sati.phase}.`, `It moves through your ${ord(sat.house_from_lagna)} house from the Lagna (${AREA[sat.house_from_lagna]}).`],
    });
  } else if (jup) {
    const good = jup.gochara_from_moon === "favourable";
    themes.push({
      id: "jupiter",
      status: "continuing",
      label: "This year's backdrop",
      title: `${good ? "A year to grow" : "A year to grow carefully"}: ${AREA[jup.house_from_lagna]}`,
      notice: NOTICE[jup.house_from_lagna].slice(0, 2),
      actions: [good ? "Say yes to one opportunity to learn or expand here." : "Check advice before acting on it, and grow in small steps.", ACT[jup.house_from_lagna]],
      window: "Jupiter changes sign about once a year.",
      alt: good ? "Support from Jupiter often feels like good timing and helpful people, not a windfall." : "A less favourable Jupiter is a reason for care, not for worry.",
      why: [`Jupiter is in your ${ord(jup.house_from_lagna)} house from the Lagna and ${ord(jup.house_from_moon)} from your Moon, which classical gochara rules count as ${good ? "favourable" : "less favourable"}.`, `Its Ashtakavarga score there is ${jup.sav} bindus${jup.bav != null ? ` (Jupiter's own: ${jup.bav})` : ""}.`],
    });
  }

  // 4. A life window that is open right now (from the server's Career / Money / Love readings).
  const life = data.life;
  if (life && themes.length < 4) {
    for (const k of ["career", "money", "love"] as LifeKind[]) {
      const r = life[k] as LifeReading | LifeTeaser | undefined;
      if (!r) continue;
      const open = r.locked ? (r.next_window?.open_now ? r.next_window : null) : (r.windows.find((w) => w.open_now) ?? null);
      if (!open) continue;
      themes.push({
        id: `life-${k}`, status: "continuing", label: "Open window",
        title: `A supportive window for ${k === "love" ? "relationships" : k}: ${open.label}`,
        notice: ["conversations and opportunities in this area moving more easily than usual"],
        actions: [k === "career" ? "Ask for the meeting, send the proposal or apply now rather than later." : k === "money" ? "Review prices, salary or income streams while timing is supportive." : "Make time for the relationship conversations you care about."],
        window: "Open now. See the " + (k === "love" ? "Love" : k === "money" ? "Money" : "Career") + " tab for the dates.",
        alt: "A window is a good time to try, not a promise of a result.",
        why: [`The ${k} reading finds this window from your dasha periods and transits.`],
      });
      break;
    }
  }

  // When to look again: the next date something actually changes.
  const changes: { at: number; what: string }[] = [];
  if (pd) changes.push({ at: new Date(pd.end).getTime(), what: "your finer sub-period (Pratyantardasha) changes" });
  if (ad) changes.push({ at: new Date(ad.end).getTime(), what: "a new sub-period (Antardasha) begins" });
  for (const e of upcoming) changes.push({ at: new Date(e.exact_utc).getTime(), what: e.title });
  const next = changes.filter((c) => c.at > t).sort((a, b) => a.at - b.at)[0];

  const focus = (ad ? housesOf(data, ad.lord) : []).slice(0, 3).map((h) => ({ house: h, label: SHORT[h] }));
  return {
    asOf: new Date(transits.as_of).toLocaleString(undefined, { timeZone: tz, dateStyle: "medium", timeStyle: "short" }),
    themes: themes.slice(0, 4),
    revisit: next ? { when: date(new Date(next.at).toISOString(), tz), what: next.what } : null,
    focus,
  };
}
