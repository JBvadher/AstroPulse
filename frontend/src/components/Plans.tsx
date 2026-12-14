import { useState } from "react";
import { Level } from "../lib/api";
import { go, useSession } from "../lib/hooks";
import { PLAN_COPY, atLeast, buy, openPlans, usePlan } from "../lib/plan";

const FEATURES = {
  basic: [
    "Full report for every upcoming transit, not just the first",
    "Email alerts before each event, switch on or off anytime",
    "Notifications on your phone",
    "Complete Career, Money and Love readings with dated windows",
    "The full numerology report: 9-year forecast, Pinnacles, name secrets, compatibility and lucky-number checks",
  ],
  premium: [
    "Everything in Plus",
    "Ask Astro Pulse: 5 answers a month to questions about your exams, job, partnerships, marriage and more",
    "Deep answers from our most capable reasoning model, ₹99 each when you want the best",
    "Priority on new features: compatibility, Muhurta and yearly forecasts",
  ],
};

/** The two plans side by side, with checkout buttons. */
export function Plans({ title = "Go deeper with your chart", compact = false }: { title?: string; compact?: boolean }) {
  const plan = usePlan();
  const session = useSession();
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const level: Level = plan?.level ?? "free";
  if (plan?.admin || plan?.comp) return null;
  if (atLeast(level, "premium") && compact) return null;

  async function get(p: "basic" | "premium") {
    if (!session) { go("/login"); return; }
    setBusy(p); setMsg(null);
    try {
      const r = await buy(p);
      if (r) setMsg(r.level === "free" ? "Payment received. It will show here in a minute." : `Welcome to ${PLAN_COPY[p].name}! Everything is unlocked.`);
    } catch (e) { setMsg((e as Error).message); } finally { setBusy(null); }
  }

  return (
    <div className={`card reveal plans ${compact ? "compact" : ""}`}>
      <span className="eyebrow">Unlock Astro Pulse</span>
      <h3>{title}</h3>
      {!compact && <p className="muted">Your first transit report is free. Plans keep you a step ahead of every shift in your sky, timed to your exact chart.</p>}
      <div className="plan-grid">
        {(["basic", "premium"] as const).map((p) => {
          const have = p === "basic" ? atLeast(level, "basic") : level === "premium";
          return (
            <div key={p} className={`plan ${p}`}>
              {p === "premium" && <span className="plan-badge">Best value</span>}
              <h4>{PLAN_COPY[p].name}</h4>
              <div className="plan-price"><b>{PLAN_COPY[p].price}</b><span>{PLAN_COPY[p].per}</span></div>
              <ul>{FEATURES[p].map((f) => <li key={f}>{f}</li>)}</ul>
              {have ? <div className="plan-have">✓ {p === "premium" && plan?.premium_until ? `Active until ${new Date(plan.premium_until).toLocaleDateString(undefined, { dateStyle: "medium" })}` : "You have this"}</div>
                : <button className="cta" disabled={!!busy} onClick={() => get(p)}>{busy === p ? "Opening…" : `Get ${PLAN_COPY[p].name.split(" ").pop()} · ${PLAN_COPY[p].price}`}</button>}
              {p === "premium" && level === "premium" && <button className="link" disabled={!!busy} onClick={() => get("premium")}>Add another month</button>}
            </div>
          );
        })}
      </div>
      {msg && <div className="notice">{msg}</div>}
      <button className="link compare-link" onClick={openPlans}>Compare every feature →</button>
      <p className="muted plan-fine">Secure payment by Razorpay: UPI, cards, net banking and wallets. Pro is a 30-day pass, with no automatic renewal.
        Paying switches on email alerts for your saved charts, except any you switched off; every alert email has a one-click stop.</p>
    </div>
  );
}

/** Small lock shown in place of paid content. The button opens the plans page to compare both plans. */
export function Locked({ what, need = "basic" }: { what: string; need?: "basic" | "premium" }) {
  return (
    <div className="locked">
      <span className="lock-ic" aria-hidden="true">🔒</span>
      <div>
        <b>{what}</b>
        <p className="muted">Included in {PLAN_COPY[need].name} ({PLAN_COPY[need].price} {PLAN_COPY[need].per}){need === "basic" ? " and Pro" : ""}.</p>
      </div>
      <button className="cta small" onClick={openPlans}>See plans</button>
    </div>
  );
}
