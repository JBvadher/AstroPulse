import { useEffect, useState } from "react";
import { ChartSource, getSession, Session } from "./api";

/** Private pages use hash routes (#/account, #/admin) so GitHub Pages never 404s and search engines skip them. */
export function useRoute(): string {
  const read = () => (window.location.hash.replace(/^#/, "") || "/").split("?")[0];
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const on = () => { setRoute(read()); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}

export const go = (route: string) => { window.location.hash = route; };

/** What the home page should open next: a saved chart by id, or (for admins) someone's chart from their birth details. */
export type OpenIntent = { kind: "saved"; id: string } | Extract<ChartSource, { kind: "preview" }>;
const OPEN_KEY = "astropulse.open";

/** Go to the home page and open this chart there, where the readings, chat and alerts all live. */
export function openOnHome(intent: OpenIntent) {
  try { sessionStorage.setItem(OPEN_KEY, JSON.stringify(intent)); } catch { /* private mode */ }
  if ((window.location.hash.replace(/^#/, "") || "/") === "/") window.dispatchEvent(new Event("astropulse-open"));
  else go("/");
}
export const hasOpenIntent = () => { try { return !!sessionStorage.getItem(OPEN_KEY); } catch { return false; } };
export function takeOpenIntent(): OpenIntent | null {
  try {
    const v = sessionStorage.getItem(OPEN_KEY);
    sessionStorage.removeItem(OPEN_KEY);
    return v ? JSON.parse(v) : null;
  } catch { return null; }
}

export function useSession(): Session | null {
  const [s, setS] = useState(getSession);
  useEffect(() => {
    const on = () => setS(getSession());
    window.addEventListener("astropulse-session", on);
    window.addEventListener("storage", on);
    return () => { window.removeEventListener("astropulse-session", on); window.removeEventListener("storage", on); };
  }, []);
  return s;
}
