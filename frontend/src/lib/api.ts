export const API_URL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ?? "";

export interface BirthInput {
  name?: string;
  email?: string;
  date: string;
  time: string;
  place?: string;
  latitude?: number;
  longitude?: number;
  ayanamsa?: string;
}

export interface Nakshatra { name: string; pada: number; lord: string }
export interface Planet {
  formatted: string; sign: string; sign_index: number; house: number; retrograde: boolean;
  nakshatra: Nakshatra; dignity: string; d9_sign: string; d9_sign_index: number; d10_sign: string;
  d10_sign_index: number; vargottama: boolean; combust: boolean; neechabhanga?: string[];
}
export interface Natal {
  name: string | null;
  ayanamsa: string; ayanamsa_value: number; warnings: string[];
  birth: { local_iso: string; timezone: string; place: string | null; latitude: number; longitude: number };
  lagna: { formatted: string; sign: string; sign_index: number; d9_sign_index: number; d10_sign_index: number; nakshatra: Nakshatra; lord: string };
  planets: Record<string, Planet>;
  functional_nature: Record<string, { nature: string; houses_owned: number[]; tags: string[] }>;
  ashtakavarga: { bav: Record<string, number[]>; sav: number[]; sav_total: number };
  dashas: { mahadashas: { lord: string; start: string; end: string; sub: { lord: string; start: string; end: string }[] }[] };
}
export interface TransitRow { position: string; house_from_lagna: number; house_from_moon: number; sav: number; bav?: number; retrograde: boolean; nakshatra: string; gochara_from_moon?: string }
export interface UpcomingEvent { id: string; type: string; title: string; summary: string; severity: number; exact_utc: string; tags: string[] }
export interface Blueprint {
  natal: Natal;
  transits: {
    as_of: string; planets: Record<string, TransitRow>;
    sade_sati: { phase: string } | null;
    active_dasha: Record<string, { lord: string; start: string; end: string }>;
  };
  upcoming: UpcomingEvent[];
  message?: string;
  email_sent?: boolean;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  if (!API_URL) throw new Error("VITE_API_URL is not configured for this build.");
  const r = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error ?? `Request failed (${r.status})`);
  return data as T;
}

export const previewChart = (b: BirthInput) => post<Blueprint>("/api/preview-chart", b);
export const registerChart = (b: BirthInput) => post<Blueprint>("/api/register-chart", b);

export interface Place { label: string; lat: number; lon: number }

/** Place autocomplete via Photon (OpenStreetMap data; autocomplete is allowed, unlike Nominatim). */
export async function searchPlaces(q: string, signal?: AbortSignal): Promise<Place[]> {
  if (q.trim().length < 3) return [];
  const r = await fetch(`https://photon.komoot.io/api/?q=${encodeURIComponent(q)}&limit=6&layer=city&layer=locality&layer=district`, { signal });
  if (!r.ok) return [];
  const data = await r.json();
  return (data.features ?? []).map((f: any) => {
    const p = f.properties;
    const label = [p.name, p.state, p.country].filter(Boolean).join(", ");
    return { label, lat: f.geometry.coordinates[1], lon: f.geometry.coordinates[0] };
  });
}
