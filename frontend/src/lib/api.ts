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
  longitude: number; degree_in_sign?: number; speed?: number; formatted: string; sign: string; sign_index: number; house: number; retrograde: boolean;
  nakshatra: Nakshatra; dignity: string; d9_sign: string; d9_sign_index: number; d10_sign: string;
  d10_sign_index: number; vargottama: boolean; combust: boolean; neechabhanga?: string[];
}
export interface Natal {
  name: string | null;
  ayanamsa: string; ayanamsa_value: number; warnings: string[];
  birth: { local_iso: string; timezone: string; place: string | null; latitude: number; longitude: number };
  lagna: { longitude: number; formatted: string; sign: string; sign_index: number; d9_sign_index: number; d10_sign_index: number; nakshatra: Nakshatra; lord: string };
  planets: Record<string, Planet>;
  functional_nature: Record<string, { nature: string; houses_owned: number[]; tags: string[] }>;
  ashtakavarga: { bav: Record<string, number[]>; sav: number[]; sav_total: number };
  dashas: { mahadashas: { lord: string; start: string; end: string; sub: { lord: string; start: string; end: string }[] }[] };
}
export interface TransitRow { position: string; longitude?: number; pada?: number; house_from_lagna: number; house_from_moon: number; sav: number; bav?: number; retrograde: boolean; nakshatra: string; gochara_from_moon?: string }
export interface EventAnalysis {
  tone: string; mechanics: string[]; domains: { domain: string; houses: string; text: string }[];
  timeline: { start: string; peak: string; end: string }; dos: string[]; donts: string[]; remedies: string[];
  deep: { title: string; items: string[] }[];
}
export interface UpcomingEvent { id: string; type: string; title: string; summary: string; severity: number; exact_utc: string; tags: string[]; analysis?: EventAnalysis | null; locked?: boolean }
export type Level = "free" | "basic" | "premium";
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
  plan?: Level;
}

// ---------------------------------------------------------------- session
const TOKEN_KEY = "astropulse.session";
export interface Session { token: string; email: string; is_admin: boolean }

export function getSession(): Session | null {
  try { return JSON.parse(localStorage.getItem(TOKEN_KEY) ?? "null"); } catch { return null; }
}
export function setSession(s: Session | null) {
  if (s) localStorage.setItem(TOKEN_KEY, JSON.stringify(s)); else localStorage.removeItem(TOKEN_KEY);
  window.dispatchEvent(new Event("astropulse-session"));
}

export class ApiError extends Error { constructor(msg: string, public status: number) { super(msg); } }

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  if (!API_URL) throw new Error("VITE_API_URL is not configured for this build.");
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["content-type"] = "application/json";
  const s = getSession();
  if (s) headers["authorization"] = `Bearer ${s.token}`;
  const r = await fetch(`${API_URL}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const data = await r.json().catch(() => ({}));
  if (r.status === 401 && s) setSession(null);
  if (!r.ok) throw new ApiError(data.error ?? `Request failed (${r.status})`, r.status);
  return data as T;
}
const post = <T,>(path: string, body: unknown) => request<T>("POST", path, body);

export const previewChart = (b: BirthInput) => post<Blueprint>("/api/preview-chart", b);
export const registerChart = (b: BirthInput) => post<Blueprint & { user_id: string; status: string }>("/api/register-chart", b);

// ---------------------------------------------------------------- auth & account
export const startLogin = (email: string) => post<{ message: string }>("/api/auth/start", { email });
export const verifyLogin = (email: string, code: string) => post<Session>("/api/auth/verify", { email, code });
export const logout = () => post("/api/auth/logout", {}).catch(() => undefined).finally(() => setSession(null));

export interface ChartSummary {
  user_id: string; name?: string; status: string; min_severity?: number; created_at?: string; confirmed_at?: string;
  last_alert_at?: string; alerts_sent?: number; lagna?: string; moon?: string;
  birth: { date: string; time: string; place?: string; latitude: number | string; longitude: number | string; timezone?: string; ayanamsa?: string; name?: string };
}
export interface Plan { level: Level; basic: boolean; premium_until: string | null; admin?: boolean; comp?: boolean; prices?: { basic: number; premium: number }; key_id?: string; payments_enabled?: boolean; premium_days?: number }
export interface Me { email: string; is_admin: boolean; charts: ChartSummary[]; plan?: Plan }
export const getMe = () => request<Me>("GET", "/api/me");
export const getMyChart = (id: string) => request<Blueprint & { chart: ChartSummary }>("GET", `/api/me/charts/${id}`);
export const updateChart = (id: string, patch: Record<string, unknown>) =>
  request<{ chart: ChartSummary }>("PATCH", `/api/me/charts/${id}`, patch);
export const deleteChart = (id: string) => request("DELETE", `/api/me/charts/${id}`);
export const startEmailChange = (new_email: string) => post<{ message: string }>("/api/me/email/start", { new_email });
export const verifyEmailChange = (new_email: string, code: string) => post<Me>("/api/me/email/verify", { new_email, code });

export function chartToInput(c: ChartSummary): BirthInput {
  return { name: c.name || c.birth.name || "", date: c.birth.date, time: String(c.birth.time).slice(0, 8),
    place: c.birth.place, latitude: Number(c.birth.latitude), longitude: Number(c.birth.longitude), ayanamsa: c.birth.ayanamsa ?? "lahiri" };
}

// ---------------------------------------------------------------- local autofill (this device only)
const LAST_KEY = "astropulse.lastBirth";
export function rememberBirth(b: BirthInput) {
  try { localStorage.setItem(LAST_KEY, JSON.stringify({ ...b, email: undefined })); } catch { /* private mode */ }
}
export function lastBirth(): BirthInput | null {
  try { return JSON.parse(localStorage.getItem(LAST_KEY) ?? "null"); } catch { return null; }
}
export function forgetBirth() { localStorage.removeItem(LAST_KEY); }

// ---------------------------------------------------------------- admin
export const admin = {
  overview: () => request<any>("GET", "/api/admin/overview"),
  subscribers: () => request<{ subscribers: any[] }>("GET", "/api/admin/subscribers"),
  subscriber: (id: string) => request<any>("GET", `/api/admin/subscribers/${id}`),
  emails: (days: number, kind = "") => request<{ emails: any[] }>("GET", `/api/admin/emails?days=${days}${kind ? `&kind=${kind}` : ""}`),
  email: (pk: string, sk: string) => request<{ email: any; html: string | null }>("GET", `/api/admin/email?pk=${encodeURIComponent(pk)}&sk=${encodeURIComponent(sk)}`),
  audit: (days: number) => request<{ audit: any[] }>("GET", `/api/admin/audit?days=${days}`),
  runs: () => request<{ runs: any[] }>("GET", "/api/admin/runs"),
  runWorker: () => post<{ message: string }>("/api/admin/run-worker", {}),
  access: () => request<{ people: { email: string; charts: number; level: Level; comp: boolean; admin: boolean; premium_until?: string | null }[] }>("GET", "/api/admin/access"),
  setAccess: (emails: string[], free: boolean) => post<{ changed: number }>("/api/admin/access", { emails, free }),
};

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

// ---------------------------------------------------------------- plans, payments, push
export const getPlan = () => request<Plan>("GET", "/api/me/plan");
export const createOrder = (plan: "basic" | "premium") =>
  post<{ order_id: string; amount: number; currency: string; key_id: string; email: string }>("/api/pay/order", { plan });
export const verifyPayment = (r: { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }) =>
  post<Plan & { ok?: boolean; pending?: boolean; message?: string }>("/api/pay/verify", r);
export const pushKey = () => request<{ public_key: string }>("GET", "/api/push/key");
export const pushSubscribe = (subscription: PushSubscriptionJSON) => post("/api/push/subscribe", { subscription });
export const pushUnsubscribe = (endpoint: string) => post("/api/push/unsubscribe", { endpoint });
export const pushTest = () => post<{ sent: number }>("/api/push/test", {});
