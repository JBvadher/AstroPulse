import { Suspense, lazy, useEffect, useRef, useState } from "react";
import { Account } from "./components/Account";
import { Admin } from "./components/Admin";
import { FactTicker, Modal, OrbitLoader, Rotator, Starfield, ZodiacWheel, useRevealAll, useSpotlight } from "./components/Cosmos";
import { BirthForm } from "./components/BirthForm";
import { Login } from "./components/Login";
import { Results } from "./components/Results";
import {
  API_URL, BirthInput, Blueprint, ChartSummary, chartToInput, getMe, getMyChart, getSession, lastBirth, previewChart, registerChart,
  rememberBirth, updateChart,
} from "./lib/api";
import { atLeast, openPlans, usePlan } from "./lib/plan";
import { PlansPage } from "./components/PlansPage";
import { canInstall, captureInstall, install } from "./lib/push";
import { PushButton } from "./components/PushButton";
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
  const [installable, setInstallable] = useState(canInstall);
  useEffect(() => captureInstall(() => setInstallable(true)), []);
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
    document.title = { "/login": "Log in – Astro Pulse", "/account": "My account – Astro Pulse", "/admin": "Admin – Astro Pulse", "/plans": "Plans – Astro Pulse" }[route]
      ?? "Astro Pulse – Vedic Transit Alerts for Your Exact Birth Chart";
  }, [route, isPrivate]);

  return (
    <>
    <Starfield />
    <main>
      <nav className={`top ${scrolled ? "scrolled" : ""}`}>
        <a href="#/" className="brand"><span className="logo-dot" /><span>Astro <span className="grad-text">Pulse</span></span></a>
        <div className="actions">
          {installable && <button className="nav-install" onClick={() => install().then(() => setInstallable(false))}>⬇ Install app</button>}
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
      {route === "/plans" && <PlansPage />}
      {/* Home stays mounted behind the plans page so an open chart is still there when you come back. */}
      {!isPrivate && <div hidden={route === "/plans"}><Home signedIn={session?.email ?? null} formOpen={formOpen} setFormOpen={setFormOpen} cta={cta} /></div>}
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
  const [loginOpen, setLoginOpen] = useState(false);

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
  // After a purchase, reload the open chart so locked reports arrive.
  const sourceRef = useRef<Source | null>(null);
  sourceRef.current = source;
  useEffect(() => {
    const on = async () => {
      const s = sourceRef.current;
      if (!s) return;
      try { const r = s.kind === "saved" ? await getMyChart(s.chart.user_id) : await previewChart(s.input); setData(r); } catch { /* keep current view */ }
    };
    window.addEventListener("astropulse-plan", on);
    return () => window.removeEventListener("astropulse-plan", on);
  }, []);
  const submit = (input: BirthInput) => run(async () => {
    rememberBirth(input);
    const r = await previewChart(input);
    setData(r); setSource({ kind: "preview", input }); setFormOpen(false);
  });
  // Signed in with a saved chart: the main button opens it. Otherwise it opens the form.
  // The form needs an account: alerts and saved charts all hang off the email you log in with.
  const openForm = () => { if (signedIn) setFormOpen(true); else setLoginOpen(true); };
  const primary = () => { if (signedIn && saved[0]) openSaved(saved[0]); else openForm(); };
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
            {hasSaved ? <button className="link" onClick={openForm}>+ Read a new chart</button>
              : !signedIn && <button className="link" onClick={() => go("/login")}>I have an account</button>}
          </div>
          {!signedIn && <p className="muted trust">Free chart · Log in with just your email · Your exact chart, not your sun sign</p>}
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
      <Modal open={loginOpen} onClose={() => setLoginOpen(false)} label="Log in">
        <Login onDone={() => { setLoginOpen(false); setFormOpen(true); }}
          intro="Your chart, alerts and reports are saved to your email. No password: we send you a 6-digit code." />
      </Modal>
      <div ref={resultsRef} className="anchor" />
      {data && source && (
        <Results data={data} greet chartId={source.kind === "saved" ? source.chart.user_id : undefined} actions={
          <AlertsCard source={source} saved={saved} onOpen={openSaved}
            onSaved={(c) => { if (c) setSource({ kind: "saved", chart: c }); refreshSaved(); }} />
        } />
      )}
    </>
  );
}

/** End of the reading: one alerts on/off switch (a paid feature), phone notifications, and saving the chart. */
function AlertsCard({ source, saved, onOpen, onSaved }: {
  source: Source; saved: ChartSummary[]; onOpen: (c: ChartSummary) => void; onSaved: (c: ChartSummary | null) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const plan = usePlan();
  const paid = atLeast(plan?.level, "basic");
  const chart = source.kind === "saved" ? source.chart : null;
  const on = chart?.status === "active";

  async function save() {
    if (source.kind !== "preview") return null;
    const r = await registerChart(source.input);
    const me = await getMe();
    const c = me.charts.find((x) => x.user_id === r.user_id) ?? null;
    onSaved(c);
    return { c, message: r.message };
  }
  async function toggle(next: boolean) {
    if (!paid) { openPlans(); return; }
    setBusy(true); setMsg(null);
    try {
      if (!chart) {
        const r = await save();  // saving with a plan switches alerts on
        setMsg({ ok: true, text: r?.message ?? "Alerts are on." });
      } else {
        const r = await updateChart(chart.user_id, { status: next ? "active" : "paused" });
        onSaved(r.chart);
        setMsg({ ok: true, text: next ? "Alerts are on. We'll email you before every transit that matters." : "Alerts are off for this chart." });
      }
    } catch (x) { setMsg({ ok: false, text: (x as Error).message }); } finally { setBusy(false); }
  }
  async function saveOnly() {
    setBusy(true); setMsg(null);
    try { const r = await save(); setMsg({ ok: true, text: r?.message ?? "Saved to your account." }); }
    catch (x) { setMsg({ ok: false, text: (x as Error).message }); } finally { setBusy(false); }
  }

  return (
    <div className="card reveal alerts-card">
      <div className="alerts-head">
        <span className="alerts-ic" aria-hidden="true">🔔</span>
        <div className="alerts-copy">
          <b>Transit alerts for this chart</b>
          <p className="muted">{paid
            ? (on ? `On. Emails go to ${getSession()?.email}.` : "Off. Switch on to get an email before every transit that matters.")
            : "An email and a phone notification before every transit that matters for this chart, with what to do and avoid."}</p>
        </div>
        <label className={`switch big ${paid ? "" : "locked-switch"}`} title={paid ? "Alerts on or off" : "Part of Astro Pulse Plus"}>
          <input type="checkbox" checked={paid && !!on} disabled={busy} onChange={(e) => toggle(e.target.checked)} aria-label="Transit alerts" />
          <span className="slider" />{!paid && <span className="lock-mini" aria-hidden="true">🔒</span>}
        </label>
      </div>
      {!paid && (
        <div className="alerts-pitch">
          <p>Alerts come with <b>Astro Pulse Plus</b>: <b>₹51 once</b>, for every report, every alert and phone notifications. Or go <b>Pro</b> for ₹151 a month and ask about your exams, job, partnerships and marriage.</p>
          <button className="cta small" onClick={openPlans}>Compare plans</button>
        </div>
      )}
      {paid && on && <div className="alerts-push"><PushButton /></div>}
      <div className="alerts-foot">
        {chart ? <span className="muted">✓ Saved to your account</span>
          : !paid && <button className="link" disabled={busy} onClick={saveOnly}>{busy ? "Saving…" : "Save this chart to my account"}</button>}
        {saved.filter((x) => x.user_id !== chart?.user_id).slice(0, 3).map((x) => (
          <button key={x.user_id} className="chip" onClick={() => onOpen(x)}>{x.name || x.birth.place || x.birth.date}</button>
        ))}
      </div>
      {msg && <div className={`notice ${msg.ok ? "" : "warn"}`}>{msg.text}</div>}
    </div>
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
