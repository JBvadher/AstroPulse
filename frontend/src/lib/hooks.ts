import { useEffect, useState } from "react";
import { getSession, Session } from "./api";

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
