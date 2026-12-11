import { useEffect, useState } from "react";
import { Account } from "./components/Account";
import { Admin } from "./components/Admin";
import { OrbitLoader, Rotator, Starfield, ZodiacWheel, useReveal, useSpotlight } from "./components/Cosmos";
import { BirthForm } from "./components/BirthForm";
import { Login } from "./components/Login";
import { Results } from "./components/Results";
import {
  API_URL, BirthInput, Blueprint, ChartSummary, chartToInput, getMe, lastBirth, previewChart, registerChart, rememberBirth,
} from "./lib/api";
import { go, useRoute, useSession } from "./lib/hooks";

export default function App() {
  const route = useRoute();
  const session = useSession();
  useSpotlight();
  const isPrivate = ["/login", "/account", "/admin"].includes(route);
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
      <nav className="top">
        <a href="#/" className="brand"><span className="logo-dot" />Astro Pulse</a>
        <div className="actions">
          {session ? (
            <>
              {session.is_admin && <a href="#/admin">Admin</a>}
              <a href="#/account">My account</a>
            </>
          ) : <a href="#/login">Log in</a>}
        </div>
      </nav>
      {!API_URL && <div className="notice warn">This build has no VITE_API_URL configured, so charts cannot be computed yet.</div>}
      {route === "/login" && <Login />}
      {route === "/account" && (session ? <Account /> : <Login next="/account" />)}
      {route === "/admin" && (session ? (session.is_admin ? <Admin /> : <div className="notice warn">This page is for admins only.</div>) : <Login next="/admin" />)}
      {!isPrivate && <Home signedIn={session?.email ?? null} />}
    </main>
    </>
  );
}

function Home({ signedIn }: { signedIn: string | null }) {
  const [data, setData] = useState<Blueprint | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [initial, setInitial] = useState<BirthInput | null>(lastBirth);
  const [formKey, setFormKey] = useState(0);
  const [saved, setSaved] = useState<ChartSummary[]>([]);

  useEffect(() => {
    if (!signedIn) { setSaved([]); return; }
    getMe().then((m) => {
      setSaved(m.charts);
      if (!lastBirth() && m.charts[0]) pick(chartToInput(m.charts[0]));
    }).catch(() => undefined);
  }, [signedIn]); // eslint-disable-line react-hooks/exhaustive-deps

  useReveal(data);

  function pick(b: BirthInput) { setInitial(b); setFormKey((k) => k + 1); }

  async function submit(input: BirthInput, mode: "preview" | "register") {
    setBusy(true);
    setError(null);
    try {
      rememberBirth(input);
      const r = mode === "preview" ? await previewChart(input) : await registerChart(input);
      setData(r);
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
        <div>
          <h1>Astro Pulse</h1>
          <p className="lead">Live sidereal transits measured against your exact birth chart.</p>
          <p className="sub">An email before every event that matters: <Rotator items={TAGLINES} /></p>
          <div className="badges">
            <span className="badge">Swiss Ephemeris precision</span>
            <span className="badge">Scanned every 6 hours</span>
            <span className="badge">Dasha-aware alerts</span>
          </div>
          {!signedIn && <p className="muted">Been here before? <button className="link" onClick={() => go("/login")}>Log in</button> to use your saved charts.</p>}
        </div>
        <div className="hero-art"><ZodiacWheel size={320} /></div>
      </header>
      <BirthForm key={formKey} busy={busy} onSubmit={submit} initial={initial} sessionEmail={signedIn} saved={saved} onPick={pick} />
      {busy && <OrbitLoader label="Computing your chart with Swiss Ephemeris…" />}
      {error && <div className="notice warn">{error}</div>}
      {data && <Results data={data} />}
    </>
  );
}

const TAGLINES = [
  "Saturn changing signs", "Jupiter over your Moon", "Sade Sati phases", "eclipses on your nodes",
  "Mars and Saturn stations", "Dasha changes", "your Lagna lord's transits",
];
