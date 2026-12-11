import { useEffect, useRef, useState } from "react";
import { BirthInput, ChartSummary, Place, chartToInput, searchPlaces } from "../lib/api";

interface Props {
  busy: boolean;
  onSubmit: (input: BirthInput, mode: "preview" | "register") => void;
  initial?: BirthInput | null;
  sessionEmail?: string | null;
  saved?: ChartSummary[];
  onPick?: (input: BirthInput) => void;
}

const placeFrom = (b?: BirthInput | null): Place | null =>
  b?.place && b.latitude != null && b.longitude != null ? { label: b.place, lat: Number(b.latitude), lon: Number(b.longitude) } : null;

export function BirthForm({ busy, onSubmit, initial, sessionEmail, saved = [], onPick }: Props) {
  const [name, setName] = useState(initial?.name ?? "");
  const [email, setEmail] = useState(sessionEmail ?? "");
  const [date, setDate] = useState(initial?.date ?? "");
  const [time, setTime] = useState(initial?.time ?? "");
  const [placeQuery, setPlaceQuery] = useState(initial?.place ?? "");
  const [place, setPlace] = useState<Place | null>(placeFrom(initial));
  const [options, setOptions] = useState<Place[]>([]);
  const [ayanamsa, setAyanamsa] = useState(initial?.ayanamsa ?? "lahiri");
  const ctrl = useRef<AbortController | null>(null);

  useEffect(() => {
    if (place && place.label === placeQuery) return;
    const t = setTimeout(async () => {
      ctrl.current?.abort();
      ctrl.current = new AbortController();
      try {
        setOptions(await searchPlaces(placeQuery, ctrl.current.signal));
      } catch {
        /* aborted */
      }
    }, 350);
    return () => clearTimeout(t);
  }, [placeQuery, place]);

  const input = (): BirthInput => ({
    name, email: sessionEmail ?? email, date, time: time.length === 5 ? `${time}:00` : time, ayanamsa,
    place: place?.label ?? placeQuery,
    ...(place ? { latitude: place.lat, longitude: place.lon } : {}),
  });

  return (
    <form className="form birth-form" onSubmit={(e) => { e.preventDefault(); onSubmit(input(), "register"); }}>
      <h2>Let's read your sky</h2>
      <p className="muted">The exact time and place you were born decide your Lagna and every house. A few minutes off can shift them, so use your birth certificate time if you can.</p>
      {saved.length > 0 && onPick && (
        <div className="chips">
          <span className="muted">Your saved charts:</span>
          {saved.map((c) => (
            <button type="button" key={c.user_id} className="chip" onClick={() => onPick(chartToInput(c))}>
              {c.name || c.birth.place || c.birth.date}
            </button>
          ))}
        </div>
      )}
      {initial && saved.length === 0 && <p className="muted">Filled in from your last visit on this device.</p>}
      <label>Full name<input name="name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Optional" /></label>
      <div className="row">
        <label>Date of birth<input type="date" name="bday" autoComplete="bday" required value={date} onChange={(e) => setDate(e.target.value)} /></label>
        <label>Exact time<input type="time" step={1} required value={time} onChange={(e) => setTime(e.target.value)} /></label>
      </div>
      <label className="place">Place of birth
        <input required value={placeQuery} placeholder="City, Country"
          onChange={(e) => { setPlaceQuery(e.target.value); setPlace(null); }} />
        {options.length > 0 && !place && (
          <ul className="suggest">
            {options.map((o) => (
              <li key={`${o.label}${o.lat}`} onClick={() => { setPlace(o); setPlaceQuery(o.label); setOptions([]); }}>{o.label}</li>
            ))}
          </ul>
        )}
      </label>
      {place && <p className="muted">📍 {place.lat.toFixed(4)}, {place.lon.toFixed(4)} – timezone is resolved on the server (historical DST aware).</p>}
      <label>Ayanamsa
        <select value={ayanamsa} onChange={(e) => setAyanamsa(e.target.value)}>
          <option value="lahiri">Lahiri / Chitrapaksha (default)</option>
          <option value="true_chitrapaksha">True Chitrapaksha</option>
          <option value="raman">Raman</option>
          <option value="krishnamurti">Krishnamurti (KP)</option>
        </select>
      </label>
      {sessionEmail ? (
        <p className="muted">Alerts go to <b>{sessionEmail}</b> (you're signed in, so no confirmation email is needed). Change it under My account.</p>
      ) : (
        <label>Email for transit alerts<input type="email" name="email" autoComplete="email" value={email}
          onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></label>
      )}
      <div className="actions">
        <button type="button" className="secondary" disabled={busy || !date || !time || !placeQuery}
          onClick={() => onSubmit(input(), "preview")}>Preview my chart</button>
        <button type="submit" disabled={busy || !(email || sessionEmail)}>{sessionEmail ? "Save & track this chart" : "Start tracking & email me"}</button>
      </div>
    </form>
  );
}
