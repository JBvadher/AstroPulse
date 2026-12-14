import { useEffect, useState } from "react";
import { PaymentCheck, PaymentRow, Person, admin, chartToInput } from "../lib/api";
import { openOnHome } from "../lib/hooks";

type Tab = "overview" | "subscribers" | "payments" | "access" | "emails" | "audit" | "runs" | "chats";
const dt = (iso?: string) => (iso ? new Date(iso.split("#")[0]).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "–");
const KIND: Record<string, string> = {
  welcome: "Welcome / blueprint", alert_digest: "Transit alert", code_login: "Login code", code_change: "Email-change code",
};

function useLoad<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const reload = () => { setErr(null); fn().then(setData).catch((e) => setErr(e.message)); };
  useEffect(reload, deps); // eslint-disable-line react-hooks/exhaustive-deps
  return { data, err, reload };
}

export function Admin() {
  const [tab, setTab] = useState<Tab>("overview");
  const [subId, setSubId] = useState<string | null>(null);
  return (
    <div className="admin">
      <div className="card toolbar">
        <h2>Admin panel</h2>
        <div className="seg">
          {(["overview", "subscribers", "payments", "access", "emails", "audit", "chats", "runs"] as Tab[]).map((t) => (
            <button key={t} className={tab === t ? "on" : ""} onClick={() => { setTab(t); setSubId(null); }}>
              {{ overview: "Overview", subscribers: "Subscribers", payments: "Payments", access: "Free access", emails: "Email log", audit: "Activity", chats: "Chat costs", runs: "Worker runs" }[t]}
            </button>
          ))}
        </div>
      </div>
      {subId ? <SubscriberDetail id={subId} onBack={() => setSubId(null)} /> : (
        <>
          {tab === "overview" && <Overview />}
          {tab === "subscribers" && <Subscribers onOpen={setSubId} />}
          {tab === "payments" && <Payments />}
          {tab === "access" && <Access />}
          {tab === "emails" && <Emails />}
          {tab === "audit" && <Audit />}
          {tab === "chats" && <ChatCosts />}
          {tab === "runs" && <Runs />}
        </>
      )}
    </div>
  );
}

function Err({ err }: { err: string | null }) { return err ? <div className="notice warn">{err}</div> : null; }

function Overview() {
  const { data, err } = useLoad(admin.overview, []);
  if (err) return <Err err={err} />;
  if (!data) return <p className="muted center">Loading…</p>;
  const t = data.totals, ses = data.ses, s30 = data.series_30d as any[];
  const max = Math.max(1, ...s30.map((d) => d.emails));
  const lastRun = data.recent_runs?.[0];
  return (
    <>
      <div className="kpis">
        <Kpi label="Charts tracked" value={t.charts} />
        <Kpi label="People (unique emails)" value={t.unique_emails} />
        <Kpi label="Alerts on" value={t.by_status.active ?? 0} />
        <Kpi label="Waiting confirmation" value={t.by_status.pending ?? 0} />
        <Kpi label="Paused / unsubscribed" value={(t.by_status.paused ?? 0) + (t.by_status.unsubscribed ?? 0)} />
        <Kpi label="Bounced / spam" value={(t.by_status.bounced ?? 0) + (t.by_status.complaint ?? 0)} warn />
        <Kpi label="Alert events sent (all time)" value={t.alerts_sent_all_time} />
        <Kpi label="SES sent, last 24 h" value={`${ses.sent_last_24h ?? "?"} / ${ses.quota_24h ?? "?"}`} />
      </div>
      <div className="card">
        <h3>Last 30 days</h3>
        <div className="bars" role="img" aria-label="Emails per day, last 30 days">
          {s30.map((d) => (
            <div key={d.date} className="bar" title={`${d.date}: ${d.emails} emails (${d.alerts} alerts, ${d.failed} failed), ${d.signups} signups`}>
              <span style={{ height: `${(d.emails / max) * 100}%` }} className={d.failed ? "has-fail" : ""} />
              {d.signups > 0 && <i>{d.signups}</i>}
            </div>
          ))}
        </div>
        <p className="muted">Bars: emails per day (hover for details). Numbers above bars: new signups. Red tint: at least one failure.</p>
        <div className="two">
          <div>
            <h4>Emails by type</h4>
            <ul>{Object.entries(data.emails_30d.by_kind).map(([k, v]) => <li key={k}>{KIND[k] ?? k}: <b>{String(v)}</b></li>)}</ul>
            <h4>Delivery status</h4>
            <ul>{Object.entries(data.emails_30d.by_status).map(([k, v]) => <li key={k}>{k}: <b>{String(v)}</b></li>)}</ul>
          </div>
          <div>
            <h4>Where subscribers were born</h4>
            <ul>{data.top_countries.map(([c, n]: [string, number]) => <li key={c}>{c}: <b>{n}</b></li>)}</ul>
          </div>
        </div>
      </div>
      <div className="two">
        <div className="card">
          <h3>Email service (SES)</h3>
          {ses.error ? <p className="notice warn">{ses.error}</p> : (
            <ul>
              <li>Production access: <b>{ses.production_access ? "yes" : "no (sandbox)"}</b></li>
              <li>Sending enabled: <b>{ses.sending_enabled ? "yes" : "NO"}</b></li>
              <li>Account health: <b>{ses.enforcement ?? "–"}</b></li>
              <li>Max rate: {ses.max_rate}/s · daily quota {ses.quota_24h}</li>
            </ul>
          )}
        </div>
        <div className="card">
          <h3>Scheduler</h3>
          <p>Runs every 6 hours (00:00, 06:00, 12:00, 18:00 UTC).</p>
          {lastRun ? <p>Last run {dt(lastRun.sk)}: {lastRun.users} charts checked, {lastRun.emails} emails, {lastRun.errors} errors, {lastRun.duration_s}s.</p>
            : <p className="muted">No runs logged yet.</p>}
          <p className="muted">Severity threshold {data.config.min_severity_default}/10 · writer: {data.config.llm_provider === "none" ? "built-in" : data.config.llm_provider}</p>
        </div>
      </div>
    </>
  );
}

function Kpi({ label, value, warn }: { label: string; value: unknown; warn?: boolean }) {
  return <div className={`kpi ${warn && Number(value) > 0 ? "warn" : ""}`}><b>{String(value ?? 0)}</b><span>{label}</span></div>;
}

const STATE: Record<string, string> = { admin: "Admin", comp: "Free access", pro: "Pro", pro_ended: "Pro ended (keeps Plus)", plus: "Plus", free: "Free" };
const planOf = (p: Person) => (p.state ? STATE[p.state] : p.admin ? "Admin" : p.comp ? "Free access" : LEVEL[p.level] ?? p.level);
const rupees = (paise?: number) => (paise ? `₹${Math.round(Number(paise) / 100)}` : "");

/** Every account: people who paid or logged in show up here even before they save a chart. */
function People({ people }: { people: Person[] }) {
  const [q, setQ] = useState("");
  const [which, setWhich] = useState("");
  const rows = people.filter((p) => (!q || `${p.email} ${p.name ?? ""}`.toLowerCase().includes(q.toLowerCase()))
    && (!which || (which === "paid" ? !p.comp && !p.admin && p.level !== "free" : which === "comp" ? p.comp : which === "free" ? p.level === "free" : true)));
  const paid = people.filter((p) => !p.comp && !p.admin && p.level !== "free").length;
  return (
    <div className="card">
      <div className="toolbar">
        <h3>{people.length} people · {paid} paying</h3>
        <div className="actions">
          <input className="search" placeholder="Search email or name" value={q} onChange={(e) => setQ(e.target.value)} />
          <select value={which} onChange={(e) => setWhich(e.target.value)}>
            <option value="">Everyone</option><option value="paid">Paying</option><option value="comp">Free access</option><option value="free">Free plan</option>
          </select>
        </div>
      </div>
      <div className="scroll">
        <table className="rtable">
          <thead><tr><th>Email</th><th>Name</th><th>Plan</th><th>Last payment</th><th>Charts</th><th>Alerts on</th><th>Last seen</th><th>Logins</th></tr></thead>
          <tbody>
            {rows.map((p) => (
              <tr key={p.email}>
                <td data-label="Email" className="rt-main">{p.email}</td><td data-label="Name">{p.name || "–"}</td>
                <td data-label="Plan"><span className={`pill ${p.level === "free" && !p.comp && !p.admin ? "paused" : "active"}`}>{planOf(p)}</span>
                  {p.level === "premium" && p.premium_until && !p.comp && !p.admin && <span className="muted"> until {dt(p.premium_until)}</span>}
                  {p.comp && <span className="muted"> {p.comp_until ? `until ${dt(p.comp_until)}` : "no end date"}{p.comp_reason ? ` · ${p.comp_reason}` : ""}</span>}</td>
                <td data-label="Last payment">{p.last_payment
                  ? <span title={`Razorpay payment ${p.last_payment.id}, applied by ${p.last_payment.via}`}>{rupees(p.last_payment.amount)} {LEVEL[p.last_payment.plan === "premium" ? "premium" : p.last_payment.plan === "basic" ? "basic" : "free"] ?? p.last_payment.plan} · {dt(p.last_payment.at)} <span className="muted">({p.last_payment.id})</span>
                    {p.last_payment.refunded && <span className="pill paused"> refunded {rupees(p.last_payment.amount_refunded ?? undefined)}</span>}</span>
                  : <span className="muted">–</span>}</td>
                <td data-label="Charts">{p.charts || <span className="muted">none saved</span>}</td><td data-label="Alerts on">{p.alerts_on ?? "–"}</td>
                <td data-label="Last seen">{dt(p.last_seen ?? undefined)}</td><td data-label="Logins">{p.logins ?? "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="muted">Nobody matches.</p>}
      </div>
    </div>
  );
}

/** Our payment records checked against Razorpay (AP-01): missed payments are applied, the rest is shown for review. */
function Payments() {
  const { data, err } = useLoad(admin.payments, []);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [fresh, setFresh] = useState<PaymentCheck | null>(null);
  const check = async () => {
    setBusy(true); setMsg(null);
    try { setFresh((await admin.checkPayments()).last); } catch (e: any) { setMsg(e.message); } finally { setBusy(false); }
  };
  if (err) return <div className="card"><h3>Payments</h3><p className="muted">{/not found|404/i.test(err) ? "This needs the latest server update: deploy the backend, then come back." : err}</p></div>;
  if (!data) return <p className="muted center">Loading…</p>;
  const last = fresh ?? data.last;
  return (
    <div className="card">
      <div className="toolbar">
        <h3>Payments checked against Razorpay</h3>
        <div className="actions"><button className="secondary" disabled={busy || !data.configured} onClick={check}>{busy ? "Checking…" : "Check now"}</button></div>
      </div>
      <p className="muted">Compares every Razorpay payment from the last {data.days} days with what Astro Pulse applied. A payment that
        was taken but missed (for example a lost webhook) is applied with the same rules as at checkout; nobody is charged again.
        This also runs every night at 3:00 IST.</p>
      {!data.configured && <div className="notice">Payments aren't switched on, so there is nothing to check.</div>}
      {msg && <div className="notice warn">{msg}</div>}
      {!last ? <p className="muted">Not checked yet.</p> : <>
        <p><b>Last check:</b> {dt(last.at)} · {last.by === "schedule" ? "nightly check" : `by ${last.by}`} · {last.checked} payments
          looked at · {last.ok} applied correctly{last.applied_now.length ? ` · ${last.applied_now.length} applied now` : ""}</p>
        <PayRows title="Applied now: these had been missed" rows={last.applied_now} />
        <PayRows title="Paid but not applied: needs a look" rows={last.not_applied} warn />
        <PayRows title="Refunded: access was not changed automatically" rows={last.refunded} />
        <PayRows title="Paid but not captured: Razorpay returns these if they stay uncaptured" rows={last.uncaptured} warn />
        <PayRows title={`Failed attempts (${last.failed_count})`} rows={last.failed} />
        {!last.applied_now.length && !last.not_applied.length && !last.refunded.length && !last.uncaptured.length &&
          <p className="notice">Everything matches: every captured payment has been applied once.</p>}
      </>}
    </div>
  );
}

function PayRows({ title, rows, warn }: { title: string; rows: PaymentRow[]; warn?: boolean }) {
  if (!rows.length) return null;
  return (
    <div className="pay-rows">
      <h4 className={warn ? "warn-text" : undefined}>{title}</h4>
      <div className="scroll">
        <table className="rtable">
          <thead><tr><th>When</th><th>Amount</th><th>Email</th><th>Plan</th><th>Payment</th><th>Note</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.payment_id}>
                <td data-label="When">{dt(r.created_at ?? undefined)}</td>
                <td data-label="Amount">{rupees(r.amount)}{r.amount_refunded ? ` (refunded ${rupees(r.amount_refunded)})` : ""}</td>
                <td data-label="Email" className="rt-main">{r.email ?? "–"}</td>
                <td data-label="Plan">{r.plan ? (LEVEL[r.plan === "premium" ? "premium" : r.plan === "basic" ? "basic" : "free"] ?? r.plan) : "–"}</td>
                <td data-label="Payment"><span className="muted">{r.payment_id}</span></td>
                <td data-label="Note">{r.why ?? r.reason ?? (r.applied === false ? "never applied" : r.applied ? "was applied" : r.method ?? "")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Subscribers({ onOpen }: { onOpen: (id: string) => void }) {
  const { data, err } = useLoad(admin.subscribers, []);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  if (err) return <Err err={err} />;
  if (!data) return <p className="muted center">Loading…</p>;
  const rows = data.subscribers.filter((s) =>
    (!status || s.status === status) && (!q || `${s.email} ${s.name} ${s.birth?.place}`.toLowerCase().includes(q.toLowerCase())));
  return (
    <>
    {data.people && <People people={data.people} />}
    <div className="card">
      <div className="toolbar">
        <h3>{rows.length} of {data.subscribers.length} charts</h3>
        <div className="actions">
          <input className="search" placeholder="Search email, name, place" value={q} onChange={(e) => setQ(e.target.value)} />
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {["active", "pending", "paused", "unsubscribed", "bounced", "complaint"].map((s) => <option key={s}>{s}</option>)}
          </select>
        </div>
      </div>
      <div className="scroll">
        <table className="rtable">
          <thead><tr><th>Email</th><th>Name</th><th>Status</th><th>Born</th><th>Signed up</th><th>Alerts</th><th>Last alert</th></tr></thead>
          <tbody>
            {rows.map((s) => (
              <tr key={s.user_id} className="click" onClick={() => onOpen(s.user_id)}>
                <td data-label="Email" className="rt-main">{s.email}</td><td data-label="Name">{s.name || "–"}</td><td data-label="Status"><span className={`pill ${s.status}`}>{s.status}</span></td>
                <td data-label="Born">{s.birth?.date} · {s.birth?.place}</td><td data-label="Signed up">{dt(s.created_at)}</td><td data-label="Alerts">{s.alerts_sent ?? 0}</td><td data-label="Last alert">{dt(s.last_alert_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
    </>
  );
}

function SubscriberDetail({ id, onBack }: { id: string; onBack: () => void }) {
  const { data, err } = useLoad(() => admin.subscriber(id), [id]);
  if (err) return <Err err={err} />;
  if (!data) return <p className="muted center">Loading chart and computing upcoming alerts…</p>;
  const s = data.subscriber;
  return (
    <>
      <div className="card">
        <div className="toolbar">
          <button className="link" onClick={onBack}>← All subscribers</button>
          <button onClick={() => openOnHome({ kind: "preview", input: chartToInput(s), adminId: id, label: `Admin preview of ${s.name || s.email}'s chart` })}>
            Open chart and readings →</button>
        </div>
        <h3>{s.name || s.email} <span className={`pill ${s.status}`}>{s.status}</span></h3>
        <ul>
          <li>Email: <b>{s.email}</b></li>
          <li>Born {s.birth?.date} {String(s.birth?.time).slice(0, 5)} at {s.birth?.place} ({data.natal.timezone})</li>
          <li>Lagna {data.natal.lagna} · Moon {data.natal.moon} ({data.natal.moon_nakshatra})</li>
          <li>Signed up {dt(s.created_at)} · confirmed {dt(s.confirmed_at)} · from IP {s.source_ip ?? "–"}</li>
          <li>Alert threshold {s.min_severity ?? 5}/10 · alerts sent {s.alerts_sent ?? 0} · engine {s.engine_version}</li>
        </ul>
      </div>
      <div className="card">
        <h3>Email history</h3>
        <EmailTable rows={data.email_history.map((h: any) => ({ ...h, pk: h.log_pk, to: s.email }))} />
      </div>
      <div className="card">
        <h3>Alerts due in the next 30 days</h3>
        <ul className="events">
          {data.upcoming_alerts_30d.map((e: any) => (
            <li key={e.id}><span className={`sev s${Math.min(10, e.severity)}`}>{e.severity}</span>
              <div><b>{e.title}</b><br /><span className="muted">{dt(e.exact_utc)} · email goes out around {dt(e.alert_utc)}</span></div></li>
          ))}
        </ul>
        {data.upcoming_alerts_30d.length === 0 && <p className="muted">Nothing above this chart's threshold.</p>}
      </div>
    </>
  );
}

function EmailTable({ rows }: { rows: any[] }) {
  const [preview, setPreview] = useState<{ html: string | null; email: any } | null>(null);
  return (
    <>
      <div className="scroll">
        <table className="rtable">
          <thead><tr><th>Sent</th><th>Type</th><th>To</th><th>Subject</th><th>Status</th><th></th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.sk}>
                <td data-label="Sent">{dt(r.sk)}</td><td data-label="Type">{KIND[r.kind] ?? r.kind}</td><td data-label="To" className="rt-break">{r.to}</td>
                <td data-label="Subject" className="rt-main">{r.subject}{r.events && <div className="muted">{r.events.map((e: any) => e.title).join(" · ")}</div>}
                  {r.error && <div className="muted bad">{r.error}</div>}</td>
                <td data-label="Status"><span className={`pill ${r.status}`}>{r.status}</span>{r.feedback && <div className="muted">{r.feedback}</div>}</td>
                <td data-label="" className="rt-action">{r.pk && r.kind !== "code_login" && r.kind !== "code_change" &&
                  <button className="link" onClick={() => admin.email(r.pk, r.sk).then(setPreview)}>View</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="muted">No emails in this period.</p>}
      </div>
      {preview && (
        <div className="modal" onClick={() => setPreview(null)}>
          <div className="modal-body" onClick={(e) => e.stopPropagation()}>
            <div className="toolbar"><b>{preview.email.subject}</b><button className="secondary" onClick={() => setPreview(null)}>Close</button></div>
            {preview.html ? <iframe title="Email preview" sandbox="" srcDoc={preview.html} /> : <p className="muted">The HTML of this email wasn't stored.</p>}
          </div>
        </div>
      )}
    </>
  );
}

function Emails() {
  const [days, setDays] = useState(7);
  const [kind, setKind] = useState("");
  const { data, err } = useLoad(() => admin.emails(days, kind), [days, kind]);
  return (
    <div className="card">
      <div className="toolbar">
        <h3>Email log {data && `(${data.emails.length})`}</h3>
        <div className="actions">
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="">All types</option>
            {Object.entries(KIND).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <DaysPicker days={days} setDays={setDays} />
        </div>
      </div>
      <Err err={err} />
      {data ? <EmailTable rows={data.emails} /> : !err && <p className="muted">Loading…</p>}
      <p className="muted">Status updates (delivered, bounced, spam complaint, delayed) arrive from SES within minutes of sending.</p>
    </div>
  );
}

function DaysPicker({ days, setDays }: { days: number; setDays: (d: number) => void }) {
  return (
    <select value={days} onChange={(e) => setDays(Number(e.target.value))}>
      {[1, 7, 30, 90].map((d) => <option key={d} value={d}>Last {d} day{d > 1 ? "s" : ""}</option>)}
    </select>
  );
}

const AUDIT: Record<string, string> = {
  signup: "New chart", chart_confirmed: "Confirmed email", login: "Logged in", login_code_sent: "Login code sent",
  login_failed: "Wrong login code", logout: "Logged out", chart_updated: "Edited chart", chart_deleted: "Deleted chart",
  email_changed: "Changed email", unsubscribed: "Unsubscribed", email_bounced: "Email bounced", email_complaint: "Marked as spam",
  email_rejected: "Email rejected", rate_limited: "Rate limited", worker_triggered: "Ran worker manually",
  payment: "Payment", free_access_on: "Free access given", free_access_off: "Free access removed", admin_viewed_chart: "Admin opened a chart",
  account_moved: "Plan moved to new email",
};

function Audit() {
  const [days, setDays] = useState(7);
  const { data, err } = useLoad(() => admin.audit(days), [days]);
  return (
    <div className="card">
      <div className="toolbar"><h3>Activity log {data && `(${data.audit.length})`}</h3><DaysPicker days={days} setDays={setDays} /></div>
      <Err err={err} />
      <div className="scroll">
        <table className="rtable">
          <thead><tr><th>When</th><th>What</th><th>Who</th><th>IP</th><th>Details</th></tr></thead>
          <tbody>
            {(data?.audit ?? []).map((a) => (
              <tr key={a.sk}><td data-label="When">{dt(a.sk)}</td><td data-label="What" className="rt-main">{AUDIT[a.kind] ?? a.kind}</td><td data-label="Who" className="rt-break">{a.email ?? "–"}</td><td data-label="IP">{a.ip ?? "–"}</td>
                <td data-label="Details" className="muted rt-break">{a.details ? Object.entries(a.details).map(([k, v]) => `${k}: ${v}`).join(", ") : ""}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

const usd = (n: unknown) => "$" + Number(n ?? 0).toFixed(Number(n ?? 0) < 1 ? 3 : 2);

/** What every chat answer cost on AWS (list prices, before tax), so the price of Pro and of deep answers can be checked. */
function ChatCosts() {
  const [days, setDays] = useState(30);
  const { data, err } = useLoad(() => admin.chats(days), [days]);
  const t = data?.totals;
  return (
    <div className="card">
      <div className="toolbar">
        <h3>Chat answers and their cost {data && `(${data.chats.length})`}</h3>
        <div className="actions"><DaysPicker days={days} setDays={setDays} /></div>
      </div>
      <Err err={err} />
      {t && (
        <div className="kpis">
          <Kpi label="Messages answered" value={t.messages} />
          <Kpi label="Questions inside them" value={t.questions} />
          <Kpi label="AWS cost" value={usd(t.usd)} />
          <Kpi label="Average per message" value={usd(t.usd_per_message)} />
          <Kpi label="Average per question" value={usd(t.usd_per_question)} />
          <Kpi label="Deep answers" value={`${t.by_mode.deep?.messages ?? 0} · ${usd(t.by_mode.deep?.usd)}`} />
          <Kpi label="Engine-only (not counted)" value={t.engine_only} warn />
        </div>
      )}
      {data ? (
        <div className="scroll">
          <table className="rtable">
            <thead><tr><th>When</th><th>Who</th><th>Topic</th><th>Answer</th><th>Questions</th><th>Model</th><th>Tokens in / out</th><th>Cost</th><th>Time</th></tr></thead>
            <tbody>
              {data.chats.map((c) => (
                <tr key={c.sk}>
                  <td data-label="When" className="rt-main">{dt(c.sk)}</td>
                  <td data-label="Who">{c.email}</td>
                  <td data-label="Topic">{c.topic ?? "–"}</td>
                  <td data-label="Answer" className={c.engine_only || c.llm_error ? "bad" : ""} title={c.llm_error ?? ""}>
                    {c.mode === "deep" ? "Deep · " : ""}{c.engine_only ? "Engine only" : c.verdict ?? c.type ?? "–"}
                    {c.llm_error && <div className="muted small">{String(c.llm_error).slice(0, 160)}</div>}
                  </td>
                  <td data-label="Questions">{c.parts ?? 1}</td>
                  <td data-label="Model">{String(c.model ?? "").replace(/claude-/g, "")}</td>
                  <td data-label="Tokens in / out">{(c.tokens_in ?? 0).toLocaleString()} / {(c.tokens_out ?? 0).toLocaleString()}</td>
                  <td data-label="Cost">{usd(c.cost_usd)}</td>
                  <td data-label="Time">{c.seconds}s</td>
                </tr>
              ))}
            </tbody>
          </table>
          {data.chats.length === 0 && <p className="muted">No chat answers in this period.</p>}
        </div>
      ) : !err && <p className="muted">Loading…</p>}
      <p className="muted">Costs use AWS list prices in US dollars for the tokens each answer used, including the step that splits a message into questions and any retry. Your AWS bill adds tax. A red answer shows why the AI writer failed.</p>
    </div>
  );
}

function Runs() {
  const { data, err, reload } = useLoad(admin.runs, []);
  const [msg, setMsg] = useState<string | null>(null);
  return (
    <div className="card">
      <div className="toolbar">
        <h3>Transit worker runs</h3>
        <div className="actions">
          <button className="secondary" onClick={reload}>Refresh</button>
          <button onClick={() => { if (confirm("Run the transit scan for every subscriber now? Due alerts will be emailed.")) admin.runWorker().then((r) => setMsg(r.message)).catch((e) => setMsg(e.message)); }}>Run now</button>
        </div>
      </div>
      {msg && <div className="notice">{msg}</div>}
      <Err err={err} />
      <div className="scroll">
        <table className="rtable">
          <thead><tr><th>Started</th><th>Charts checked</th><th>Emails</th><th>Events</th><th>Errors</th><th>Deferred</th><th>Duration</th></tr></thead>
          <tbody>
            {(data?.runs ?? []).map((r) => (
              <tr key={r.sk}><td data-label="Started" className="rt-main">{dt(r.sk)}</td><td data-label="Charts checked">{r.users}</td><td data-label="Emails">{r.emails}</td><td data-label="Events">{r.events}</td>
                <td data-label="Errors" className={r.errors ? "bad" : ""} title={(r.error_details ?? []).join("\n")}>{r.errors}</td><td data-label="Deferred">{r.deferred}</td><td data-label="Duration">{r.duration_s}s</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      {(data?.runs ?? []).some((r) => r.errors > 0) && <p className="muted">Hover an error count to see which charts failed and why; full traces are in CloudWatch logs.</p>}
    </div>
  );
}

const LEVEL: Record<string, string> = { free: "Free", basic: "Plus", premium: "Pro" };

/** Give friends and family free full access: pick people from the list or add any email. */
function Access() {
  const { data, err, reload } = useLoad(admin.access, []);
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [extra, setExtra] = useState("");
  const [q, setQ] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [days, setDays] = useState("");
  const [reason, setReason] = useState("");
  if (err) return <Err err={err} />;
  if (!data) return <p className="muted center">Loading…</p>;
  const rows = data.people.filter((p) => !q || `${p.email} ${p.name ?? ""}`.toLowerCase().includes(q.toLowerCase()));
  const flip = (e: string) => setPicked((s) => { const n = new Set(s); if (n.has(e)) n.delete(e); else n.add(e); return n; });
  async function apply(emails: string[], free: boolean) {
    if (!emails.length) return;
    setBusy(true); setMsg(null);
    try {
      const r = await admin.setAccess(emails, free, free && days ? Number(days) : null, free ? reason : undefined);
      setMsg(`${free ? "Gave" : "Removed"} free access for ${r.changed} ${r.changed === 1 ? "person" : "people"}.`);
      setPicked(new Set()); setExtra(""); reload();
    } catch (e) { setMsg((e as Error).message); } finally { setBusy(false); }
  }
  const typed = extra.split(/[\s,;]+/).map((x) => x.trim()).filter(Boolean);
  return (
    <div className="card">
      <div className="toolbar">
        <div>
          <h3>Free access</h3>
          <p className="muted">Everything unlocked (reports, alerts, notifications and the chat) at no cost. Use it for friends and family.</p>
        </div>
        <input className="search" placeholder="Search email or name" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      <div className="access-terms">
        <label>Free for <select value={days} onChange={(e) => setDays(e.target.value)}>
          <option value="">no end date</option><option value="7">7 days</option><option value="30">30 days</option>
          <option value="90">90 days</option><option value="365">1 year</option>
        </select></label>
        <input className="search" placeholder="Reason (kept in the activity log)" value={reason} onChange={(e) => setReason(e.target.value)} />
        <span className="muted">Free access never charges anyone.</span>
      </div>
      <form className="access-add" onSubmit={(e) => { e.preventDefault(); apply(typed, true); }}>
        <input className="search" placeholder="Add emails, separated by commas" value={extra} onChange={(e) => setExtra(e.target.value)} />
        <button disabled={busy || !typed.length}>Give free access</button>
      </form>
      <div className="access-bar">
        <span className="muted">{picked.size} selected</span>
        <button disabled={busy || !picked.size} onClick={() => apply([...picked], true)}>Give free access</button>
        <button className="secondary" disabled={busy || !picked.size} onClick={() => apply([...picked], false)}>Remove free access</button>
      </div>
      {msg && <div className="notice">{msg}</div>}
      <div className="access-list">
        {rows.map((p) => (
          <label key={p.email} className={`access-row ${picked.has(p.email) ? "on" : ""}`}>
            <input type="checkbox" checked={picked.has(p.email)} disabled={p.admin} onChange={() => flip(p.email)} />
            <span className="access-email">{p.email}</span>
            <span className="access-meta">
              {p.admin ? <span className="pill active">Admin</span> : p.comp ? <span className="pill active">Free access</span>
                : <span className={`pill ${p.level === "free" ? "paused" : "active"}`}>{LEVEL[p.level]}</span>}
              <span className="muted">{p.name ? `${p.name} · ` : ""}{p.charts} chart{p.charts === 1 ? "" : "s"}{p.last_seen ? ` · seen ${dt(p.last_seen)}` : ""}{p.comp && p.comp_until ? ` · free until ${dt(p.comp_until)}` : ""}</span>
            </span>
          </label>
        ))}
        {rows.length === 0 && <p className="muted">Nobody matches.</p>}
      </div>
    </div>
  );
}
