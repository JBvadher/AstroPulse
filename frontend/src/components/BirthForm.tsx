import { useEffect, useRef, useState } from "react";
import { BirthInput, Place, searchPlaces } from "../lib/api";

interface Props {
  busy: boolean;
  onSubmit: (input: BirthInput, mode: "preview" | "register") => void;
}

export function BirthForm({ busy, onSubmit }: Props) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [placeQuery, setPlaceQuery] = useState("");
  const [place, setPlace] = useState<Place | null>(null);
  const [options, setOptions] = useState<Place[]>([]);
  const [ayanamsa, setAyanamsa] = useState("lahiri");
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
    name, email, date, time: time.length === 5 ? `${time}:00` : time, ayanamsa,
    place: place?.label ?? placeQuery,
    ...(place ? { latitude: place.lat, longitude: place.lon } : {}),
  });

  return (
    <form className="card form" onSubmit={(e) => { e.preventDefault(); onSubmit(input(), "register"); }}>
      <h2>Your birth details</h2>
      <label>Full name<input value={name} onChange={(e) => setName(e.target.value)} placeholder="Optional" /></label>
      <div className="row">
        <label>Date of birth<input type="date" required value={date} onChange={(e) => setDate(e.target.value)} /></label>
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
      <label>Email for transit alerts<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></label>
      <div className="actions">
        <button type="button" className="secondary" disabled={busy || !date || !time || !placeQuery}
          onClick={() => onSubmit(input(), "preview")}>Preview my chart</button>
        <button type="submit" disabled={busy || !email}>Start tracking & email me</button>
      </div>
    </form>
  );
}
