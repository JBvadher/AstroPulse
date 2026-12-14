import { useState } from "react";
import { useSession } from "../lib/hooks";
import { PLAN_COPY, atLeast, buy, leavePlans, usePlan } from "../lib/plan";
import { Login } from "./Login";

const ROWS: [string, boolean | string, boolean | string, boolean | string][] = [
  ["Your birth chart (D1, D9, D10), Nakshatras, Ashtakavarga", true, true, true],
  ["Live transits on your chart and current period guide", true, true, true],
  ["Numerology: core numbers, Lo Shu grid and Kua", true, true, true],
  ["Full numerology: life timeline, name secrets, compatibility and lucky-number checker", "This year only", true, true],
  ["Full transit reports (meaning, timeline, do's, don'ts, remedies)", "First one", "All", "All"],
  ["Career, Money and Love readings with dated windows", "Overview", "Complete", "Complete"],
  ["Email alert before every transit that matters", false, true, true],
  ["Phone notifications", false, true, true],
  ["Ask Astro Pulse: questions about your own chart, answered with cited reasons", false, false, "5 a month"],
  ["Deep answers from our most capable reasoning model", false, false, "₹99 each"],
];

const cell = (v: boolean | string) => (v === true ? <span className="yes">✓</span> : v === false ? <span className="no">–</span> : <span className="part">{v}</span>);

/** Compare Free, Plus and Pro side by side, then pay with Razorpay. */
export function PlansPage() {
  const session = useSession();
  const plan = usePlan();
  const level = plan?.level ?? "free";
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  async function get(p: "basic" | "premium") {
    setBusy(p); setMsg(null);
    try {
      const r = await buy(p);
      if (r) setMsg({ ok: true, text: r.level === "free" ? "Payment received. It will show here in a minute." : `Welcome to ${PLAN_COPY[p].name}! Everything is unlocked.` });
    } catch (e) { setMsg({ ok: false, text: (e as Error).message }); } finally { setBusy(null); }
  }

  const action = (p: "basic" | "premium") => {
    if (plan?.admin || plan?.comp) return <div className="plan-have">✓ Included for you</div>;
    if (p === "basic" ? atLeast(level, "basic") : level === "premium")
      return <div className="plan-have">✓ {p === "premium" && plan?.premium_until ? `Active until ${new Date(plan.premium_until).toLocaleDateString(undefined, { dateStyle: "medium" })}` : "You have this"}</div>;
    return <button className="cta" disabled={!!busy || !session} onClick={() => get(p)}>{busy === p ? "Opening…" : `Get ${PLAN_COPY[p].name.split(" ").pop()} · ${PLAN_COPY[p].price}`}</button>;
  };

  return (
    <div className="plans-page">
      <button className="link back" onClick={leavePlans}>← Back</button>
      <header className="plans-hero">
        <span className="eyebrow">Plans</span>
        <h1>Stay a step ahead of your sky</h1>
        <p className="lead">Your chart is free. Plus and Pro add every report, alerts before each transit and answers to your own questions.</p>
      </header>

      {msg && <div className={`notice ${msg.ok ? "" : "warn"}`}>{msg.text} {msg.ok && <button className="link" onClick={leavePlans}>Back to my chart →</button>}</div>}
      {!session && <div className="card"><Login onDone={() => undefined} intro="Log in first: your plan is linked to your email." /></div>}

      <div className="tier-grid">
        <div className="tier">
          <h3>Free</h3>
          <div className="plan-price"><b>₹0</b></div>
          <p className="muted">Your chart, live transits, numerology and your first full report.</p>
          {level === "free" && session && <div className="plan-have muted">Your current plan</div>}
        </div>
        <div className="tier plus">
          <h3>{PLAN_COPY.basic.name}</h3>
          <div className="plan-price"><b>{PLAN_COPY.basic.price}</b><span>{PLAN_COPY.basic.per}</span></div>
          <p className="muted">Every report, every alert, for life. Pay once.</p>
          {action("basic")}
        </div>
        <div className="tier pro">
          <span className="plan-badge">Best value</span>
          <h3>{PLAN_COPY.premium.name}</h3>
          <div className="plan-price"><b>{PLAN_COPY.premium.price}</b><span>{PLAN_COPY.premium.per}</span></div>
          <p className="muted">Everything in Plus, and ask about exams, jobs, partnerships, marriage and more.</p>
          {action("premium")}
        </div>
      </div>

      <div className="card compare">
        <h3>Compare</h3>
        <div className="scroll">
          <table className="compare-table">
            <thead><tr><th>What you get</th><th>Free</th><th>Plus</th><th>Pro</th></tr></thead>
            <tbody>{ROWS.map(([label, f, b, p]) => <tr key={label}><td>{label}</td><td>{cell(f)}</td><td>{cell(b)}</td><td>{cell(p)}</td></tr>)}</tbody>
          </table>
        </div>
      </div>

      <div className="card faq-mini">
        <h3>Good to know</h3>
        <p><b>How do I pay?</b> Securely with Razorpay: UPI, cards, net banking and wallets.</p>
        <p><b>Does Pro renew automatically?</b> No. Pro is a 30-day pass. We email you before it ends, and you can add another month anytime; extra months stack.</p>
        <p><b>Will you email me?</b> Only about your chart: paying switches on transit alerts by email for your saved charts, except any you have switched off. Every email has a one-click stop, and you can switch alerts off for each chart in My account. Phone notifications start only if you allow them in your browser.</p>
        <p><b>Is Plus really one time?</b> Yes. ₹51 once unlocks every report, alerts and phone notifications for as long as Astro Pulse runs.</p>
        <p><b>What is a Deep answer?</b> Pro includes 5 answers a month. For a big decision you can ask for a Deep answer instead: our most capable reasoning model takes longer and weighs every factor more carefully. It costs ₹99 per answer, and if it can't be delivered you get the credit back.</p>
      </div>
    </div>
  );
}
