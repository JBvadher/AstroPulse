import { Suspense, lazy, useEffect, useRef, useState } from "react";
import { Account } from "./components/Account";
import { Admin } from "./components/Admin";
import { FactTicker, Modal, OrbitLoader, Rotator, Starfield, ZodiacWheel, useRevealAll, useSpotlight } from "./components/Cosmos";
import { BirthForm } from "./components/BirthForm";
import { Login } from "./components/Login";
import { Results } from "./components/Results";
import {
  API_URL, BirthInput, Blueprint, ChartSummary, chartToInput, getMe, getMyChart, lastBirth, previewChart, registerChart, rememberBirth,
} from "./lib/api";
import { go, useRoute, useSession } from "./lib/hooks";

const SolarSystem3D = lazy(() => import("./components/SolarSystem3D"));

export default function App() {
  const route = useRoute();
  const session = useSession();
  useSpotlight();
  useRevealAll();
  const isPrivate = ["/login", "/account", "/admin"].includes(route);
  const [formOpen, setFormOpen] = useState(false);
  const [cta, setCta] = useState(0);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 24);
    on(); addEventListener("scroll", on, { passive: true });
    return () => removeEventListener("scroll", on);
  }, []);
  const primary = () => { if (isPrivate) go("/"); setCta((c) => c + 1); };
  useEffect(() => {
    // The crawlable guide content in index.html belongs to the home page only; private pages are never indexed.
    document.body.dataset.route = isPrivate ? "private" : "home";
    let robots = document.querySelector<HTMLMetaElement>('meta[name="robots"]');
    if (robots) robots.content = isPrivate ? "noindex, nofollow" : "index, follow, max-image-preview:large";
    document.title = { "/login": "Log in – Astro Pulse", "/account": "My account – Astro Pulse", "/admin": "Admin – Astro Pulse" }[route]
      ?? "Astro Pulse – Vedic Transit Alerts for Your Exact Birth Chart";
  }, [route, isPrivate]);

  return (
    <>
    <Starfield />
    <main>
      <nav className={`top ${scrolled ? "scrolled" : ""}`}>
        <a href="#/" className="brand"><span className="logo-dot" /><span>Astro <span className="grad-text">Pulse</span></span></a>
        <div className="actions">
          <a href="./learn/" className="hide-sm">Guides</a>
          {session ? (
            <>
              {session.is_admin && <a href="#/admin" className="hide-sm">Admin</a>}
              <a href="#/account" className="nav-account" aria-label="My account"><span className="hide-xs">My account</span><span className="show-xs">👤</span></a>
            </>
          ) : <a href="#/login">Log in</a>}
          {!session && <button className="nav-cta" onClick={primary}>Get my chart</button>}
        </div>
      </nav>
      {!API_URL && <div className="notice warn">This build has no VITE_API_URL configured, so charts cannot be computed yet.</div>}
      {route === "/login" && <Login />}
      {route === "/account" && (session ? <Account /> : <Login next="/account" />)}
      {route === "/admin" && (session ? (session.is_admin ? <Admin /> : <div className="notice warn">This page is for admins only.</div>) : <Login next="/admin" />)}
      {!isPrivate && <Home signedIn={session?.email ?? null} formOpen={formOpen} setFormOpen={setFormOpen} cta={cta} />}
    </main>
    </>
  );
}

type Source = { kind: "preview"; input: BirthInput } | { kind: "saved"; chart: ChartSummary };

function Home({ signedIn, formOpen, setFormOpen, cta }: { signedIn: string | null; formOpen: boolean; setFormOpen: (v: boolean) => void; cta: number }) {
  const [data, setData] = useState<Blueprint | null>(null);
  const [source, setSource] = useState<Source | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [initial, setInitial] = useState<BirthInput | null>(lastBirth);
  const [formKey, setFormKey] = useState(0);
  const [saved, setSaved] = useState<ChartSummary[]>([]);
  const resultsRef = useRef<HTMLDivElement>(null);
  const [wide, setWide] = useState(false);

  const refreshSaved = () => getMe().then((m) => { setSaved(m.charts); return m.charts; }).catch(() => [] as ChartSummary[]);
  useEffect(() => {
    if (!signedIn) { setSaved([]); return; }
    refreshSaved().then((charts) => { if (!lastBirth() && charts[0]) pick(chartToInput(charts[0])); });
  }, [signedIn]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { if (data) setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 120); }, [data]);

  function pick(b: BirthInput) { setInitial(b); setFormKey((k) => k + 1); }

  async function run(fn: () => Promise<void>) {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }
  const openSaved = (c: ChartSummary) => run(async () => {
    const r = await getMyChart(c.user_id);
    setData(r); setSource({ kind: "saved", chart: c }); setFormOpen(false);
  });
  const submit = (input: BirthInput) => run(async () => {
    rememberBirth(input);
    const r = await previewChart(input);
    setData(r); setSource({ kind: "preview", input }); setFormOpen(false);
  });
  // Signed in with a saved chart: the main button opens it. Otherwise it opens the form.
  const primary = () => { if (signedIn && saved[0]) openSaved(saved[0]); else setFormOpen(true); };
  useEffect(() => { if (cta) primary(); }, [cta]); // eslint-disable-line react-hooks/exhaustive-deps

  const hasSaved = !!(signedIn && saved.length);
  return (
    <>
      <header className={`hero ${wide ? "wide" : ""}`}>
        <div className="hero-copy">
          <span className="eyebrow">Vedic astrology, live</span>
          <h1>Astro Pulse</h1>
          <p className="lead">The planets are moving through your birth chart right now. Discover how today's transits shape your love, work and growth, and get a heads-up before every big shift.</p>
          <p className="sub">We'll email you before <Rotator items={TAGLINES} /></p>
          <div className="cta-row">
            <button className="cta" onClick={primary} disabled={busy}>
              <span className="cta-spark" aria-hidden="true">✦</span>{hasSaved ? "Open my cosmic blueprint" : "Reveal my cosmic blueprint"}
            </button>
            {hasSaved ? <button className="link" onClick={() => setFormOpen(true)}>+ Read a new chart</button>
              : !signedIn && <button className="link" onClick={() => go("/login")}>I have an account</button>}
          </div>
          <p className="muted trust">Free · Takes 30 seconds · Your exact chart, not your sun sign</p>
        </div>
        <div className="hero-art">
          <Suspense fallback={<ZodiacWheel size={320} />}><SolarSystem3D onWide={setWide} /></Suspense>
        </div>
      </header>
      <FactTicker items={FACTS} />
      {busy && !formOpen && <OrbitLoader label="Opening your blueprint…" />}
      {error && !formOpen && <div className="notice warn">{error}</div>}
      <Modal open={formOpen} onClose={() => !busy && setFormOpen(false)} label="Your birth details">
        <BirthForm key={formKey} busy={busy} onSubmit={submit} initial={initial} sessionEmail={signedIn} saved={saved} onPick={pick} />
        {busy && <OrbitLoader label="Reading your sky with Swiss Ephemeris…" />}
        {error && <div className="notice warn">{error}</div>}
      </Modal>
      <div ref={resultsRef} className="anchor" />
      {data && source && (
        <Results data={data} greet actions={
          <SaveTrack source={source} signedIn={signedIn} saved={saved} onOpen={openSaved}
            onSaved={(msg) => { setData((d) => d && { ...d, message: msg }); refreshSaved(); }} />
        } />
      )}
    </>
  );
}

const STATUS_TEXT: Record<string, string> = { active: "Alerts are on", paused: "Alerts are paused", pending: "Waiting for email confirmation" };

/** Save & track lives inside the chart view: you decide after you've seen your chart. */
function SaveTrack({ source, signedIn, saved, onOpen, onSaved }: {
  source: Source; signedIn: string | null; saved: ChartSummary[]; onOpen: (c: ChartSummary) => void; onSaved: (message: string) => void;
}) {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  if (source.kind === "saved") {
    const c = source.chart;
    return (
      <div className="card reveal savebar saved">
        <div><b>✓ Saved to your account</b><span className="muted"> · {STATUS_TEXT[c.status] ?? c.status} for {signedIn}</span></div>
        <div className="actions">
          {saved.length > 1 && saved.filter((x) => x.user_id !== c.user_id).slice(0, 3).map((x) => (
            <button key={x.user_id} className="chip" onClick={() => onOpen(x)}>{x.name || x.birth.place || x.birth.date}</button>
          ))}
          <a href="#/account" className="link-btn">Manage alerts</a>
        </div>
      </div>
    );
  }
  async function save(e?: React.FormEvent) {
    e?.preventDefault();
    if (source.kind !== "preview") return;
    setBusy(true); setErr(null);
    try {
      const r = await registerChart({ ...source.input, email: signedIn ?? email.trim() });
      const msg = r.message ?? (signedIn ? "Saved. Alerts are on." : "Check your inbox to confirm your email and switch alerts on.");
      setDone(msg); onSaved(msg);
    } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  }
  if (done) return <div className="card reveal savebar saved"><div><b>✓ {signedIn ? "Saved and tracking" : "Almost there"}</b><span className="muted"> · {done}</span></div></div>;
  return (
    <form className="card reveal savebar" onSubmit={save}>
      <div>
        <b>Love what you see? Save this chart and get alerts.</b>
        <p className="muted">We'll email you before every transit that matters for this exact chart, with what to do and avoid.</p>
      </div>
      <div className="savebar-actions">
        {!signedIn && <input type="email" required autoComplete="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />}
        <button disabled={busy || (!signedIn && !email)}>{busy ? "Saving…" : "Save & track"}</button>
      </div>
      {err && <div className="notice warn">{err}</div>}
    </form>
  );
}

const FACTS = [
  "Saturn takes about 29.5 years to circle the zodiac. Its return to your birth position is the classic cosmic coming of age.",
  "Jupiter spends roughly a year in each sign, which is why Vedic astrologers time big blessings by its yearly move.",
  "Your Moon's nakshatra at birth sets your entire Vimshottari Dasha sequence, a 120-year map of life chapters.",
  "Sade Sati lasts about 7.5 years and happens two or three times in a lifetime. It builds resilience more than it breaks anything.",
  "The sidereal zodiac follows the real star background, now about 24° behind the tropical zodiac used in Western sun signs.",
  "Rahu and Ketu are not planets but the points where the Moon's path crosses the Sun's. Eclipses can only happen near them.",
  "Mercury turns retrograde about three times a year, a natural moment to review, revise and reconnect.",
  "There are 337 bindus in every Sarvashtakavarga. How they spread across your 12 houses is unique to you.",
  "Light from Saturn takes over an hour to reach you. The Saturn you see tonight is the Saturn of over an hour ago.",
];

const TAGLINES = [
  "Saturn changes your house", "Jupiter blesses your Moon", "a Sade Sati phase begins", "an eclipse touches your nodes",
  "Mars or Saturn stations", "your Dasha changes", "your Lagna lord moves",
];
