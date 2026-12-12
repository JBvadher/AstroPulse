import { useEffect, useRef, useState } from "react";
import {
  Blueprint, ChartSummary, Me, chartToInput, deleteChart, getMe, getMyChart, logout, rememberBirth,
  setSession, getSession, startEmailChange, updateChart, verifyEmailChange,
} from "../lib/api";
import { go } from "../lib/hooks";
import { Results } from "./Results";
import { Plans } from "./Plans";
import { PushButton } from "./PushButton";
import { atLeast, openPlans, usePlan } from "../lib/plan";

const when = (iso?: string) => (iso ? new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "never");
const STATUS: Record<string, string> = {
  active: "Alerts on", paused: "Paused", pending: "Waiting for email confirmation", unsubscribed: "Unsubscribed",
  bounced: "Stopped: emails bounced", complaint: "Stopped: marked as spam",
};

export function Account() {
  const [me, setMe] = useState<Me | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [view, setView] = useState<Blueprint | null>(null);
  const [editing, setEditing] = useState<string | null>(null);

  const [opening, setOpening] = useState<string | null>(null);
  const viewRef = useRef<HTMLDivElement>(null);

  const plan = usePlan();
  const paid = atLeast(plan?.level, "basic");
  const load = () => getMe().then(setMe).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  useEffect(() => { if (view) viewRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }); }, [view]);

  if (err) return <div className="notice warn">{err} <button className="link" onClick={() => go("/login")}>Log in</button></div>;
  if (!me) return <p className="muted center">Loading your account…</p>;

  async function patch(c: ChartSummary, body: Record<string, unknown>) {
    try {
      const r = await updateChart(c.user_id, body);
      setMe((m) => m && { ...m, charts: m.charts.map((x) => (x.user_id === c.user_id ? r.chart : x)) });
      setEditing(null);
    } catch (e) { alertErr(e); }
  }
  const alertErr = (e: unknown) => setErr((e as Error).message);

  return (
    <div>
      <div className="card">
        <div className="toolbar">
          <h2>My account</h2>
          <div className="actions">
            {me.is_admin && <button className="secondary" onClick={() => go("/admin")}>Admin panel</button>}
            <button className="secondary" onClick={() => logout().then(() => go("/"))}>Log out</button>
          </div>
        </div>
        <p className="plan-line">Plan: <b>{plan?.admin ? "Admin (everything unlocked)" : plan?.comp ? "Free full access (gift)" : plan?.level === "premium" ? "Pro" : plan?.level === "basic" ? "Plus" : "Free"}</b>
          {plan?.level === "premium" && plan.premium_until && <span className="muted"> · until {new Date(plan.premium_until).toLocaleDateString(undefined, { dateStyle: "medium" })}</span>}
          {paid && <> · <PushButton /></>}
          {plan?.level === "basic" && !plan.comp && !plan.admin && <> · <button className="link" onClick={openPlans}>What Pro adds</button></>}</p>
        <EmailChanger email={me.email} onChanged={(m) => { setMe(m); const s = getSession(); if (s) setSession({ ...s, email: m.email }); }} />
      </div>

      <div className="card">
        <div className="toolbar">
          <h3>Saved charts ({me.charts.length})</h3>
          <button onClick={() => go("/")}>+ Add a chart</button>
        </div>
        {me.charts.length === 0 && <p className="muted">No charts yet. Add your birth details once and they're saved here.</p>}
        {me.charts.map((c) => (
          <div key={c.user_id} className="chart-row">
            <div>
              <b>{c.name || "Unnamed chart"}</b> <span className={`pill ${c.status}`}>{STATUS[c.status] ?? c.status}</span>
              <div className="muted">
                {c.birth.date} {String(c.birth.time).slice(0, 5)} · {c.birth.place} {c.lagna && `· ${c.lagna} Lagna`} {c.moon && `· Moon ${c.moon}`}
              </div>
              <div className="muted">Alerts sent: {c.alerts_sent ?? 0} · last: {when(c.last_alert_at)} · threshold: {c.min_severity ?? 5}/10</div>
            </div>
            <div className="actions">
              <button className="secondary" disabled={opening === c.user_id} onClick={() => {
                setOpening(c.user_id);
                getMyChart(c.user_id).then(setView).catch(alertErr).finally(() => setOpening(null));
              }}>{opening === c.user_id ? "Opening…" : "Open"}</button>
              <button className="secondary" onClick={() => { rememberBirth(chartToInput(c)); go("/"); }}>Use in form</button>
              {paid ? (
                <label className="switch" title="Transit alerts by email">
                  <input type="checkbox" checked={c.status === "active"} onChange={(e) => patch(c, { status: e.target.checked ? "active" : "paused" })} />
                  <span className="slider" /><span>Alerts</span>
                </label>
              ) : <button className="secondary" onClick={openPlans}>🔒 Turn on alerts</button>}
              <button className="secondary" onClick={() => setEditing(editing === c.user_id ? null : c.user_id)}>Edit</button>
              <button className="danger" onClick={() => {
                if (confirm(`Delete "${c.name || c.birth.place}"? This can't be undone.`))
                  deleteChart(c.user_id).then(load).catch(alertErr);
              }}>Delete</button>
            </div>
            {editing === c.user_id && <ChartEditor chart={c} onSave={(b) => patch(c, b)} />}
          </div>
        ))}
      </div>
      {!paid && <div id="plans"><Plans title="Turn on alerts for ₹51" /></div>}
      {view && <div ref={viewRef} className="opened"><Results data={view} /></div>}
    </div>
  );
}

function ChartEditor({ chart, onSave }: { chart: ChartSummary; onSave: (b: Record<string, unknown>) => void }) {
  const [name, setName] = useState(chart.name ?? "");
  const [date, setDate] = useState(chart.birth.date);
  const [time, setTime] = useState(String(chart.birth.time).slice(0, 8));
  const [sev, setSev] = useState(chart.min_severity ?? 5);
  function save(e: React.FormEvent) {
    e.preventDefault();
    const b: Record<string, unknown> = { name, min_severity: sev };
    if (date !== chart.birth.date) b.date = date;
    if (time.slice(0, 5) !== String(chart.birth.time).slice(0, 5)) b.time = time.length === 5 ? `${time}:00` : time;
    onSave(b);
  }
  return (
    <form className="form editor" onSubmit={save}>
      <div className="row">
        <label>Name<input value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label>Alert threshold: {sev}/10 <span className="muted">(lower = more emails)</span>
          <input type="range" min={3} max={9} value={sev} onChange={(e) => setSev(Number(e.target.value))} /></label>
      </div>
      <div className="row">
        <label>Date of birth<input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></label>
        <label>Time of birth<input type="time" step={1} value={time} onChange={(e) => setTime(e.target.value)} /></label>
      </div>
      <p className="muted">To change the birth place, delete this chart and add it again from the form.</p>
      <div className="actions"><button>Save changes</button></div>
    </form>
  );
}

function EmailChanger({ email, onChanged }: { email: string; onChanged: (m: Me) => void }) {
  const [open, setOpen] = useState(false);
  const [next, setNext] = useState("");
  const [code, setCode] = useState("");
  const [sent, setSent] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!open) return <p>Alerts are sent to <b>{email}</b> <button className="link" onClick={() => setOpen(true)}>Change email</button></p>;
  async function run(fn: () => Promise<void>) {
    setBusy(true); setMsg(null);
    try { await fn(); } catch (e) { setMsg((e as Error).message); } finally { setBusy(false); }
  }
  return (
    <form className="form" onSubmit={(e) => {
      e.preventDefault();
      run(async () => {
        if (!sent) { const r = await startEmailChange(next.trim()); setSent(true); setMsg(r.message); }
        else { const m = await verifyEmailChange(next.trim(), code); onChanged(m); setOpen(false); }
      });
    }}>
      <p className="muted">Current: {email}. We'll send a code to the new address to make sure it's yours; then every chart moves to it.</p>
      <label>New email<input type="email" autoComplete="email" required value={next} disabled={sent} onChange={(e) => setNext(e.target.value)} /></label>
      {sent && <label>Code from the new inbox<input inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code}
        onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} /></label>}
      {msg && <div className="notice">{msg}</div>}
      <div className="actions">
        <button disabled={busy}>{sent ? "Confirm new email" : "Send code"}</button>
        <button type="button" className="secondary" onClick={() => { setOpen(false); setSent(false); setCode(""); }}>Cancel</button>
      </div>
    </form>
  );
}
