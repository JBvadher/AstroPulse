import { useEffect, useState } from "react";
import { Account } from "./components/Account";
import { Admin } from "./components/Admin";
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

  return (
    <main>
      <nav className="top">
        <a href="#/" className="brand">Astro Pulse</a>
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
      {!["/login", "/account", "/admin"].includes(route) && <Home signedIn={session?.email ?? null} />}
      <footer className="muted">Swiss Ephemeris · sidereal zodiac · Vimshottari · Ashtakavarga. Astrology describes tendencies, not certainties.</footer>
    </main>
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
      <header>
        <h1>Astro Pulse</h1>
        <p>Live sidereal transits measured against your exact birth chart – with an email before every event that matters.</p>
        {!signedIn && <p className="muted">Been here before? <button className="link" onClick={() => go("/login")}>Log in</button> to use your saved charts.</p>}
      </header>
      <BirthForm key={formKey} busy={busy} onSubmit={submit} initial={initial} sessionEmail={signedIn} saved={saved} onPick={pick} />
      {busy && <p className="muted center">Computing your chart with Swiss Ephemeris…</p>}
      {error && <div className="notice warn">{error}</div>}
      {data && <Results data={data} />}
    </>
  );
}
