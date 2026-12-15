/**
 * Reading depth (AP-05): Simple for busy beginners, Standard as before, Expert with every table and reason open.
 * Kept for the device (a display preference, no personal data). Until someone chooses, it follows what they told us
 * about their astrology knowledge (AP-10), and Simple when we don't know.
 */
import { useEffect, useState } from "react";
import { Familiarity } from "./context";

export type Depth = "simple" | "standard" | "expert";
export const DEPTHS: [Depth, string, string][] = [
  ["simple", "Simple", "The essentials in plain words. Charts and tables tucked away."],
  ["standard", "Standard", "Readings with charts and the main details."],
  ["expert", "Expert", "Everything, with the reasons and tables open."],
];
const KEY = "astropulse.depth";
const FROM_FAMILIARITY: Record<Familiarity, Depth> = { new: "simple", some: "standard", expert: "expert" };

export function storedDepth(): Depth | null {
  try { const v = localStorage.getItem(KEY); return v === "simple" || v === "standard" || v === "expert" ? v : null; } catch { return null; }
}

export function useDepth(familiarity?: Familiarity): [Depth, (d: Depth) => void] {
  const [chosen, setChosen] = useState<Depth | null>(storedDepth);
  useEffect(() => {
    const on = () => setChosen(storedDepth());
    window.addEventListener("astropulse-depth", on);
    window.addEventListener("storage", on);
    return () => { window.removeEventListener("astropulse-depth", on); window.removeEventListener("storage", on); };
  }, []);
  const set = (d: Depth) => {
    try { localStorage.setItem(KEY, d); } catch { /* private mode */ }
    setChosen(d);
    window.dispatchEvent(new Event("astropulse-depth"));
  };
  return [chosen ?? (familiarity ? FROM_FAMILIARITY[familiarity] : "simple"), set];
}
