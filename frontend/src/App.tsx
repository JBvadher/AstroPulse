import { useState } from "react";
import { BirthForm } from "./components/BirthForm";
import { Results } from "./components/Results";
import { API_URL, BirthInput, Blueprint, previewChart, registerChart } from "./lib/api";

export default function App() {
  const [data, setData] = useState<Blueprint | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(input: BirthInput, mode: "preview" | "register") {
    setBusy(true);
    setError(null);
    try {
      setData(mode === "preview" ? await previewChart(input) : await registerChart(input));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <header>
        <h1>Astro Pulse</h1>
        <p>Live sidereal transits measured against your exact birth chart – with an email before every event that matters.</p>
      </header>
      {!API_URL && <div className="notice warn">This build has no VITE_API_URL configured, so charts cannot be computed yet.</div>}
      <BirthForm busy={busy} onSubmit={submit} />
      {busy && <p className="muted center">Computing your chart with Swiss Ephemeris…</p>}
      {error && <div className="notice warn">{error}</div>}
      {data && <Results data={data} />}
      <footer className="muted">Swiss Ephemeris · sidereal zodiac · Vimshottari · Ashtakavarga. Astrology describes tendencies, not certainties.</footer>
    </main>
  );
}
