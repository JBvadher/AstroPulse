export const API_URL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ?? "";

export interface BirthInput {
  name?: string;
  email?: string;
  date: string;
  time: string;
  place?: string;
  latitude?: number;
  longitude?: number;
  timezone?: string;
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
export type LifeKind = "career" | "money" | "love";
export interface LifeWindow {
  start: string; end: string; age: number; lords: string; open_now: boolean; double_transit: boolean;
  items: { kind: string; label: string; strength: string; double_transit: boolean }[];
  kind: string; label: string; strength: string; text: string; why?: string;
}
export interface LifeChapter { start: string; end: string; lords: string; rating: "peak" | "good" | "steady" | "slow" | "testing"; label: string; text: string }
export interface LifeReading {
  area: LifeKind; headline: string; summary: string[]; locked?: false;
  ranked: { name: string; fit?: string; pct?: number; examples?: string; why?: string[]; text?: string }[]; ranked_title: string;
  type: { title: string; items: { key: string; label: string; score: number; why: string[] }[] } | null;
  windows: LifeWindow[]; timeline: LifeChapter[]; sections: { title: string; items: string[] }[]; evidence: string[];
  promise: number; married_note?: string;
}
/** What the free plan receives: the details are never sent. */
export interface LifeTeaser {
  area: LifeKind; headline: string; summary: string[]; locked: true; ranked_title: string; ranked: { name: string }[];
  next_window: { label: string; month: string; open_now?: boolean } | null; sections: { title: string }[];
}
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
  life?: Record<LifeKind, LifeReading | LifeTeaser> | null;
}

// ---------------------------------------------------------------- session
const TOKEN_KEY = "astropulse.session";
export interface Session { token: string; email: string; is_admin: boolean }

export function getSession(): Session | null {
  try { return JSON.parse(localStorage.getItem(TOKEN_KEY) ?? "null"); } catch { return null; }
}
/** Sign in, out or over. Whoever was signed in before keeps nothing on this device once the session passes to someone
 * else, ends or expires (another tab may have logged in over it). */
export function setSession(s: Session | null) {
  const prev = getSession();
  if (prev && prev.email.toLowerCase() !== s?.email.toLowerCase()) forgetAccount(prev.email);
  if (s) localStorage.setItem(TOKEN_KEY, JSON.stringify(s)); else localStorage.removeItem(TOKEN_KEY);
  window.dispatchEvent(new Event("astropulse-session"));
}
const isSignedIn = (email: string) => getSession()?.email.toLowerCase() === email.toLowerCase();

export class ApiError extends Error { constructor(msg: string, public status: number, public data: any = {}) { super(msg); } }

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  if (!API_URL) throw new Error("VITE_API_URL is not configured for this build.");
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["content-type"] = "application/json";
  const s = getSession();
  if (s) headers["authorization"] = `Bearer ${s.token}`;
  const r = await fetch(`${API_URL}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const data = await r.json().catch(() => ({}));
  // A late 401 for an earlier login (logged out or replaced meanwhile, perhaps in another tab) must not end the current one.
  if (r.status === 401 && s && getSession()?.token === s.token) setSession(null);
  if (!r.ok) throw new ApiError(data.error ?? `Request failed (${r.status})`, r.status, data);
  return data as T;
}
const post = <T,>(path: string, body: unknown) => request<T>("POST", path, body);

export const previewChart = (b: BirthInput) => post<Blueprint>("/api/preview-chart", b);
/** Saves the chart to the signed-in account and returns it. saved=false when the account is full (the chart is still
 * returned). Older servers answer 409 (full) or 429 (busy) instead; callers fall back to previewChart. */
export const registerChart = (b: BirthInput) =>
  post<Blueprint & { user_id?: string; status: string; saved?: boolean }>("/api/register-chart", b);

// ---------------------------------------------------------------- auth & account
// `password` comes back true only for the payment-gateway reviewer's test account, which signs in with a password
export const startLogin = (email: string) => post<{ message: string; password?: boolean }>("/api/auth/start", { email });
export const verifyLogin = (email: string, code: string, password?: string) =>
  post<Session>("/api/auth/verify", password ? { email, password } : { email, code });
/** Stop this device from receiving the account's phone notifications (a shared laptop must not keep showing the
 * previous person's alerts). */
async function dropPush() {
  try {
    const reg = await navigator.serviceWorker?.getRegistration("./");
    const sub = await reg?.pushManager.getSubscription();
    if (!sub) return;
    await post("/api/push/unsubscribe", { endpoint: sub.endpoint }).catch(() => undefined);
    await sub.unsubscribe().catch(() => undefined);
  } catch { /* push unsupported */ }
}
export const logout = async () => {
  const email = getSession()?.email;
  await dropPush();
  await post("/api/auth/logout", {}).catch(() => undefined);
  forgetAccount(email);
  setSession(null);
};

export interface ChartSummary {
  user_id: string; name?: string; status: string; min_severity?: number; created_at?: string; confirmed_at?: string;
  last_alert_at?: string; alerts_sent?: number; lagna?: string; moon?: string;
  /** What the person told us about themselves (AP-10); sent by servers deployed after 2026-12-15. */
  context?: import("./context").Context | null;
  birth: { date: string; time: string; place?: string; latitude: number | string; longitude: number | string; timezone?: string; ayanamsa?: string; name?: string };
}
export interface Plan {
  level: Level; basic: boolean; premium_until: string | null; admin?: boolean; comp?: boolean; deep_credits?: number;
  prices?: { basic: number; premium: number; deep?: number }; key_id?: string; payments_enabled?: boolean; premium_days?: number;
}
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

// ---------------------------------------------------------------- this device, per account
// Everything remembered on the device is kept per account, so on a shared laptop the next person who logs in never
// sees the previous person's birth details or chart, and logging out clears them.
const LEGACY_LAST_KEY = "astropulse.lastBirth"; // one value for the whole device: it showed one person's details to the next
try { localStorage.removeItem(LEGACY_LAST_KEY); } catch { /* private mode */ }
const birthKey = (email: string) => `astropulse.lastBirth:${email.toLowerCase()}`;
const chartKey = (email: string) => `astropulse.chart:${email.toLowerCase()}`;

export function rememberBirth(email: string | null | undefined, b: BirthInput) {
  if (!email || !isSignedIn(email)) return; // never keep details for an account that is no longer signed in here
  try { localStorage.setItem(birthKey(email), JSON.stringify({ ...b, email: undefined })); } catch { /* private mode */ }
}
export function lastBirth(email: string | null | undefined): BirthInput | null {
  if (!email) return null;
  try { return JSON.parse(localStorage.getItem(birthKey(email)) ?? "null"); } catch { return null; }
}

/** What the home page is showing: a chart saved to the account, or a chart read without saving it. */
export type ChartSource =
  | { kind: "saved"; chart: ChartSummary }
  | { kind: "preview"; input: BirthInput; label?: string; adminId?: string };

/** The last chart this account opened, kept so a reload shows it at once (then refreshes it in the background). */
export interface CachedChart { at: number; source: ChartSource; data: Blueprint }
export function cacheChart(email: string | null | undefined, source: ChartSource, data: Blueprint) {
  if (!email || !isSignedIn(email)) return; // a late answer for someone who has since logged out is not kept
  if (source.kind === "preview" && source.label) return; // an admin looking at someone else's chart isn't cached
  const quiet = { ...data, message: undefined, email_sent: undefined }; // "chart saved" notes are shown once, not on every reload
  try { localStorage.setItem(chartKey(email), JSON.stringify({ at: Date.now(), source, data: quiet })); } catch { /* full or private */ }
}
export function cachedChart(email: string | null | undefined): CachedChart | null {
  if (!email) return null;
  try { return JSON.parse(localStorage.getItem(chartKey(email)) ?? "null"); } catch { return null; }
}
export function forgetAccount(email: string | null | undefined) {
  if (!email) return;
  try {
    localStorage.removeItem(birthKey(email)); localStorage.removeItem(chartKey(email));
    localStorage.removeItem(`astropulse.context:${email.toLowerCase()}`); // AP-10 answers kept here until the server takes them
    localStorage.removeItem("astropulse.chatJob"); // a question still being answered belongs to the account that asked it
  } catch { /* private mode */ }
}

// ---------------------------------------------------------------- admin
export interface ChatCostTotals {
  messages: number; questions: number; usd: number; usd_per_message: number; usd_per_question: number; engine_only: number;
  by_mode: Record<string, { messages: number; usd: number }>;
}

/** One account in the admin panel (newer servers also list people who paid or logged in without saving a chart). */
export interface Person {
  email: string; name?: string | null; charts: number; alerts_on?: number; level: Level; comp: boolean; admin: boolean;
  premium_until?: string | null; basic?: boolean; first_seen?: string | null; last_seen?: string | null; logins?: number | null;
  state?: "admin" | "comp" | "pro" | "pro_ended" | "plus" | "free"; comp_until?: string | null; comp_reason?: string | null;
  payments?: number;
  last_payment?: { id: string; plan: string; amount: number; via: string; at: string; refunded?: boolean; amount_refunded?: number | null } | null;
}

/** One Razorpay payment in the admin's payment check (amounts in paise). */
export interface PaymentRow {
  payment_id: string; order_id?: string | null; amount: number; status: string; method?: string | null; created_at?: string | null;
  email?: string | null; plan?: string | null; why?: string; reason?: string | null; amount_refunded?: number; applied?: boolean;
}
export interface PaymentCheck {
  at: string; by: string; days: number; checked: number; ok: number; failed_count: number;
  applied_now: PaymentRow[]; not_applied: PaymentRow[]; refunded: PaymentRow[]; failed: PaymentRow[]; uncaptured: PaymentRow[];
}
type PaymentCheckView = { last: PaymentCheck | null; configured: boolean; days: number };

export const admin = {
  overview: () => request<any>("GET", "/api/admin/overview"),
  subscribers: () => request<{ subscribers: any[]; people?: Person[] }>("GET", "/api/admin/subscribers"),
  subscriber: (id: string) => request<any>("GET", `/api/admin/subscribers/${id}`),
  emails: (days: number, kind = "") => request<{ emails: any[] }>("GET", `/api/admin/emails?days=${days}${kind ? `&kind=${kind}` : ""}`),
  email: (pk: string, sk: string) => request<{ email: any; html: string | null }>("GET", `/api/admin/email?pk=${encodeURIComponent(pk)}&sk=${encodeURIComponent(sk)}`),
  audit: (days: number) => request<{ audit: any[] }>("GET", `/api/admin/audit?days=${days}`),
  runs: () => request<{ runs: any[] }>("GET", "/api/admin/runs"),
  chats: (days: number) => request<{ totals: ChatCostTotals; chats: any[] }>("GET", `/api/admin/chats?days=${days}`),
  runWorker: () => post<{ message: string }>("/api/admin/run-worker", {}),
  access: () => request<{ people: Person[] }>("GET", "/api/admin/access"),
  setAccess: (emails: string[], free: boolean, days?: number | null, reason?: string) =>
    post<{ changed: number }>("/api/admin/access", { emails, free, ...(days ? { days } : {}), ...(reason ? { reason } : {}) }),
  /** Our payment records checked against Razorpay: the last check, or a new one. */
  payments: () => request<PaymentCheckView>("GET", "/api/pay/reconcile"),
  checkPayments: () => post<PaymentCheckView>("/api/pay/reconcile", {}),
  /** Read-only preview of someone's saved chart with all readings (audited on the server). */
  chart: (id: string) => request<Blueprint & { chart: ChartSummary; owner: string; read_only: boolean }>("GET", `/api/admin/charts/${id}`),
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
export type Product = "basic" | "premium" | "deep";
export const createOrder = (plan: Product) =>
  post<{ order_id: string; amount: number; currency: string; key_id: string; email: string }>("/api/pay/order", { plan });
export const verifyPayment = (r: { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }) =>
  post<Plan & { ok?: boolean; pending?: boolean; message?: string }>("/api/pay/verify", r);
export const pushKey = () => request<{ public_key: string }>("GET", "/api/push/key");
export const pushSubscribe = (subscription: PushSubscriptionJSON) => post("/api/push/subscribe", { subscription });
export const pushUnsubscribe = (endpoint: string) => post("/api/push/unsubscribe", { endpoint });
export const pushTest = () => post<{ sent: number }>("/api/push/test", {});

// ---------------------------------------------------------------- Ask Astro Pulse (Pro)
export type ChatMode = "standard" | "deep";
export interface ChatReason { point: string; evidence: string[] }
export interface ChatWindow { period: string; why: string; evidence: string[] }
export type ChatLean = "yes" | "likely_yes" | "too_close" | "likely_no" | "no" | "not_yes_no";
export interface ChatAnswer {
  type: "answer" | "clarify" | "declined" | "multi";
  lean?: ChatLean; verdict?: string; confidence?: string; headline?: string; summary?: string;
  question?: string; topic?: string; parts?: ChatAnswer[];
  reasons_for?: ChatReason[]; reasons_against?: ChatReason[]; timing?: ChatWindow[];
  advice?: string[]; remedies?: string[]; caveats?: string[]; engine_only?: boolean; not_counted?: boolean;
}
export interface ChatPillar { key: string; name: string; score: number; label: string; weight: number }
export interface ChatSummary {
  topic: string; target: string | null; sensitivities: string[]; evidence: Record<string, string>;
  consensus: { score: number; label: string; agreeing_pillars: string[]; confidence: string };
  pillars: ChatPillar[];
  windows: { md: string; ad: string; pd: string; start: string; end: string; score: number; double_transit: boolean; pds?: string[] }[];
  parts?: ChatSummary[];
}
export interface ChatJob {
  id: string; status: "queued" | "running" | "done" | "error"; stage: string; error?: string | null; mode?: ChatMode;
  question?: string; answer?: ChatAnswer; summary?: ChatSummary; admin_note?: string;
}
export interface ChatItem { id: string; at: string; question: string; chart_id?: string | null; chart_name?: string | null; topic?: string; mode?: ChatMode; answer: ChatAnswer | null }
export interface AskBody {
  question: string; mode: ChatMode; chart_id?: string; birth?: BirthInput; horary_number?: number;
  place?: { latitude: number; longitude: number; name: string };
}
export interface AskResult { job_id: string; used: number; limit: number | null; mode: ChatMode; deep_credits: number }
export const chat = {
  ask: (b: AskBody) => post<AskResult>("/api/chat/ask", b),
  job: (id: string) => request<ChatJob>("GET", `/api/chat/job/${encodeURIComponent(id)}`),
  history: () => request<{ items: ChatItem[]; used: number; limit: number | null; deep_credits: number }>("GET", "/api/chat/history"),
};
