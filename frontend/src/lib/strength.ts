/** Simple, explainable strength labels used to colour planets in the charts. */
import { Planet, TransitRow } from "./api";

export type Tone = "good" | "mid" | "bad" | "";

export function natalTone(p: Planet): { tone: Tone; why: string } {
  if (p.dignity === "debilitated" && !p.neechabhanga?.length) return { tone: "bad", why: "debilitated" };
  if (p.combust) return { tone: "bad", why: "combust (too close to the Sun)" };
  if (["exalted", "own", "moolatrikona"].includes(p.dignity)) return { tone: "good", why: p.dignity === "own" ? "in its own sign" : p.dignity };
  if (p.vargottama) return { tone: "good", why: "vargottama (same sign in D1 and D9)" };
  if (p.dignity === "debilitated") return { tone: "mid", why: "debilitated but cancelled (Neechabhanga)" };
  if (p.dignity === "enemy") return { tone: "mid", why: "in an enemy's sign" };
  return { tone: "", why: p.dignity };
}

export function transitTone(planet: string, t: TransitRow): { tone: Tone; why: string } {
  let score = t.gochara_from_moon === "favourable" ? 1 : t.gochara_from_moon === "challenging" ? -1 : 0;
  const parts = [t.gochara_from_moon === "favourable" ? `good house from your Moon (${t.house_from_moon})` : `testing house from your Moon (${t.house_from_moon})`];
  if (t.bav != null) {
    if (t.bav >= 5) { score += 1; parts.push(`${t.bav} of 8 own bindus`); }
    else if (t.bav <= 2) { score -= 1; parts.push(`only ${t.bav} of 8 own bindus`); }
  }
  if (t.sav >= 30) score += 0.5; else if (t.sav < 25) score -= 0.5;
  void planet;
  return { tone: score >= 1 ? "good" : score <= -1.5 ? "bad" : "mid", why: parts.join(", ") };
}
