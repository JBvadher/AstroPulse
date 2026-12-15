/**
 * Optional context the person tells us (AP-10): relationship, work, how much astrology they know, and what they care
 * about. It picks examples and hides advice that doesn't apply. It never changes a calculation and is never presented
 * as something the chart revealed. Saved with the chart on the server; while the server doesn't accept it yet (until
 * the next backend deploy), it is kept on this device for the signed-in account and removed with the rest of the
 * account's device data (forgetAccount).
 */
import { ApiError, getSession, updateChart } from "./api";

export type Relationship = "single" | "partnered" | "married" | "separated" | "widowed" | "private";
export type Work = "employed" | "business" | "studying" | "seeking" | "retired" | "other";
export type Familiarity = "new" | "some" | "expert";
export type Interest = "career" | "money" | "love" | "health" | "family" | "learning";
export interface Context { relationship?: Relationship; work?: Work; familiarity?: Familiarity; interests?: Interest[] }

export const RELATIONSHIP: [Relationship, string][] = [
  ["single", "Single"], ["partnered", "In a relationship"], ["married", "Married"], ["separated", "Separated or divorced"],
  ["widowed", "Widowed"], ["private", "Prefer not to say"],
];
export const WORK: [Work, string][] = [
  ["employed", "Employed"], ["business", "Own business or self-employed"], ["studying", "Studying"],
  ["seeking", "Looking for work"], ["retired", "Retired"], ["other", "Other"],
];
export const FAMILIARITY: [Familiarity, string][] = [["new", "New to astrology"], ["some", "I know the basics"], ["expert", "I know it well"]];
export const INTERESTS: [Interest, string][] = [
  ["career", "Career"], ["money", "Money"], ["love", "Love"], ["health", "Health"], ["family", "Family"], ["learning", "Learning"],
];

export const label = <T extends string>(list: [T, string][], v?: T) => list.find(([k]) => k === v)?.[1];
export const isEmpty = (c?: Context | null) => !c || (!c.relationship && !c.work && !c.familiarity && !c.interests?.length);

const key = (email: string) => `astropulse.context:${email.toLowerCase()}`;
function local(email: string): Record<string, Context> {
  try { return JSON.parse(localStorage.getItem(key(email)) ?? "{}"); } catch { return {}; }
}

/** The context for this chart: the server's copy first, else this device's copy for the signed-in account. */
export function loadContext(chartId?: string, server?: Context | null): Context | null {
  if (server && !isEmpty(server)) return server;
  const email = getSession()?.email;
  if (!email || !chartId) return null;
  return local(email)[chartId] ?? null;
}

/** Save it with the chart. Returns where it was kept: the account, this device, or (not signed in) only this page. */
export async function saveContext(chartId: string | undefined, ctx: Context | null): Promise<"account" | "device" | "page"> {
  const email = getSession()?.email;
  if (!email || !chartId) return "page";
  const clean = isEmpty(ctx) ? null : ctx;
  try {
    await updateChart(chartId, { context: clean });
    const all = local(email); delete all[chartId];
    localStorage.setItem(key(email), JSON.stringify(all));
    return "account";
  } catch (e) {
    // The deployed server may not know "context" yet (it answers 400). Keep it on this device for this account only.
    if (!(e instanceof ApiError) || e.status !== 400) throw e;
    try {
      const all = local(email);
      if (clean) all[chartId] = clean; else delete all[chartId];
      localStorage.setItem(key(email), JSON.stringify(all));
    } catch { /* private mode */ }
    return "device";
  }
}

export function forgetContext(email: string) {
  try { localStorage.removeItem(key(email)); } catch { /* private mode */ }
}
