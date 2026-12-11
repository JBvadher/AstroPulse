import { Suspense, lazy, useEffect, useRef, useState } from "react";
import { Account } from "./components/Account";
import { Admin } from "./components/Admin";
import { FactTicker, Modal, OrbitLoader, Rotator, Starfield, ZodiacWheel, useReveal, useSpotlight } from "./components/Cosmos";
import { BirthForm } from "./components/BirthForm";
import { Login } from "./components/Login";
import { Results } from "./components/Results";
import {
  API_URL, BirthInput, Blueprint, ChartSummary, chartToInput, getMe, lastBirth, previewChart, registerChart, rememberBirth,
} from "./lib/api";
import { go, useRoute, useSession } from "./lib/hooks";

const SolarSystem3D = lazy(() => import("./components/SolarSystem3D"));

export default function App() {
  const route = useRoute();
  const session = useSession();
  useSpotlight();
  const isPrivate = ["/login", "/account", "/admin"].includes(route);
  const [formOpen, setFormOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 24);
    on(); addEventListener("scroll", on, { passive: true });
    return () => removeEventListener("scroll", on);
  }, []);
  const openForm = () => { if (isPrivate) go("/"); setFormOpen(true); };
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
              <a href="#/account">My account</a>
            </>
          ) : <a href="#/login">Log in</a>}
          <button className="nav-cta" onClick={openForm}>Get my chart</button>
        </div>
      </nav>
      {!API_URL && <div className="notice warn">This build has no VITE_API_URL configured, so charts cannot be computed yet.</div>}
      {route === "/login" && <Login />}
      {route === "/account" && (session ? <Account /> : <Login next="/account" />)}
      {route === "/admin" && (session ? (session.is_admin ? <Admin /> : <div className="notice warn">This page is for admins only.</div>) : <Login next="/admin" />)}
      {!isPrivate && <Home signedIn={session?.email ?? null} formOpen={formOpen} setFormOpen={setFormOpen} />}
    </main>
    </>
  );
}

function Home({ signedIn, formOpen, setFormOpen }: { signedIn: string | null; formOpen: boolean; setFormOpen: (v: boolean) => void }) {
  const [data, setData] = useState<Blueprint | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [initial, setInitial] = useState<BirthInput | null>(lastBirth);
  const [formKey, setFormKey] = useState(0);
  const [saved, setSaved] = useState<ChartSummary[]>([]);
  const resultsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!signedIn) { setSaved([]); return; }
    getMe().then((m) => {
      setSaved(m.charts);
      if (!lastBirth() && m.charts[0]) pick(chartToInput(m.charts[0]));
    }).catch(() => undefined);
  }, [signedIn]); // eslint-disable-line react-hooks/exhaustive-deps

  useReveal(data);
  useEffect(() => { if (data) setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 120); }, [data]);

  function pick(b: BirthInput) { setInitial(b); setFormKey((k) => k + 1); }

  async function submit(input: BirthInput, mode: "preview" | "register") {
    setBusy(true);
    setError(null);
    try {
      rememberBirth(input);
      const r = mode === "preview" ? await previewChart(input) : await registerChart(input);
      setData(r);
      setFormOpen(false);
      if (mode === "register" && signedIn) getMe().then((m) => setSaved(m.charts)).catch(() => undefined);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <header className="hero">
        <div className="hero-copy">
          <span className="eyebrow">Vedic astrology, live</span>
          <h1>Astro Pulse</h1>
          <p className="lead">The planets are moving through your birth chart right now. Discover how today's transits shape your love, work and growth, and get a heads-up before every big shift.</p>
          <p className="sub">We'll email you before <Rotator items={TAGLINES} /></p>
          <div className="cta-row">
            <button className="cta" onClick={() => setFormOpen(true)}>
              <span className="cta-spark" aria-hidden="true">✦</span>{data ? "Open my birth details" : "Reveal my cosmic blueprint"}
            </button>
            {!signedIn && <button className="link" onClick={() => go("/login")}>I have an account</button>}
          </div>
          <p className="muted trust">Free · Takes 30 seconds · Your exact chart, not your sun sign</p>
        </div>
        <div className="hero-art">
          <Suspense fallback={<ZodiacWheel size={320} />}><SolarSystem3D /></Suspense>
        </div>
      </header>
      <FactTicker items={FACTS} />
      <Modal open={formOpen} onClose={() => !busy && setFormOpen(false)} label="Your birth details">
        <BirthForm key={formKey} busy={busy} onSubmit={submit} initial={initial} sessionEmail={signedIn} saved={saved} onPick={pick} />
        {busy && <OrbitLoader label="Reading your sky with Swiss Ephemeris…" />}
        {error && <div className="notice warn">{error}</div>}
      </Modal>
      <div ref={resultsRef} className="anchor" />
      {data && <Results data={data} greet />}
    </>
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
