import { useEffect, useRef, useState } from "react";
import { Modal } from "./Cosmos";
import { PushButton } from "./PushButton";
import { getMe } from "../lib/api";
import { useSession } from "../lib/hooks";
import { leavePlans, usePlan } from "../lib/plan";
import { pushState } from "../lib/push";

type Kind = "basic" | "premium" | "gift";
type Shown = { kind: Kind; until?: string | null };

/** The plan state that a welcome belongs to: a renewal or a new gift is a new activation and gets its own welcome. */
const activation = (p: { level: string; premium_until: string | null; comp?: boolean }) => `${p.comp ? "gift" : p.level}:${p.premium_until ?? ""}`;
/** Keyed by a short hash, so the address of whoever used this device isn't left in its storage after they log out. */
const seenKey = (email: string) => {
  let h = 0x811c9dc5; // FNV-1a
  for (const ch of email.trim().toLowerCase()) { h ^= ch.codePointAt(0)!; h = Math.imul(h, 0x01000193) >>> 0; }
  return `astropulse.welcomed:${h.toString(36)}`;
};

/**
 * Shown once per activation, right after a payment is verified (or the first time this device sees a new plan, e.g. when
 * the payment was confirmed later by Razorpay's webhook). It lists only what the plan really unlocks and states the
 * real alert and notification status: it never says notifications are on when they aren't.
 */
export function Welcome() {
  const session = useSession();
  const plan = usePlan();
  const [shown, setShown] = useState<Shown | null>(null);
  const [alerts, setAlerts] = useState<{ on: number; total: number } | null>(null);
  const [phone, setPhone] = useState<string | null>(null);
  const lastKey = useRef<string | null>(null);

  function open(s: Shown, key: string | null) {
    if (!session) return;
    if (key) { if (lastKey.current === key) return; lastKey.current = key; try { localStorage.setItem(seenKey(session.email), key); } catch { /* ignore */ } }
    setShown(s); setAlerts(null); setPhone(null);
    getMe().then((m) => setAlerts({ on: m.charts.filter((c) => c.status === "active").length, total: m.charts.length })).catch(() => undefined);
    pushState().then(setPhone).catch(() => setPhone("unsupported"));
  }

  // Straight after a verified payment.
  useEffect(() => {
    const on = (e: Event) => {
      const d = (e as CustomEvent<{ plan: "basic" | "premium"; until?: string | null }>).detail;
      if (d) open({ kind: d.plan, until: d.until }, d.plan === "premium" ? `premium:${d.until ?? ""}` : "basic:");
    };
    window.addEventListener("astropulse-welcome", on);
    return () => window.removeEventListener("astropulse-welcome", on);
  });
  // A plan this device hasn't welcomed yet (activated by the webhook, a renewal, or free access from the admin).
  useEffect(() => {
    if (!session || !plan || plan.admin || plan.level === "free") return;
    const key = activation(plan);
    let seen: string | null = null;
    try { seen = localStorage.getItem(seenKey(session.email)); } catch { /* ignore */ }
    if (seen === key) return;
    open({ kind: plan.comp ? "gift" : (plan.level as "basic" | "premium"), until: plan.premium_until }, key);
  }, [session?.email, plan?.level, plan?.premium_until, plan?.comp, plan?.admin]); // eslint-disable-line react-hooks/exhaustive-deps

  const close = () => { setShown(null); if (window.location.hash.startsWith("#/plans")) leavePlans(); };
  const pro = shown?.kind !== "basic";
  const name = shown?.kind === "gift" ? "free full access" : `Astro Pulse ${pro ? "Pro" : "Plus"}`;
  const alertLine = !alerts ? "Checking your alerts…"
    : alerts.total === 0 ? "Email alerts switch on for your chart as soon as you open it here."
      : alerts.on === alerts.total ? `Email alerts are on for ${alerts.total === 1 ? "your chart" : `all ${alerts.total} of your charts`}.`
        : `Email alerts are on for ${alerts.on} of your ${alerts.total} charts. The others stay off because you switched them off; you can turn them on in My account.`;
  return (
    <Modal open={!!shown} onClose={close} label="Welcome">
      <div className="welcome-pop">
        <div className="wp-burst" aria-hidden="true">✦</div>
        <span className="eyebrow">{shown?.kind === "gift" ? "A gift for you" : "Payment received, thank you"}</span>
        <h2>Welcome to {name}</h2>
        <p className="wp-lead">Everything below is open for you now.</p>
        <ul className="wp-list">
          <li><b>🔔 Transit alerts.</b> {alertLine} Before a shift that matters for your chart, such as Saturn moving into a new house
            or your Dasha changing, you get an email saying what may come up, when, and what you can do. Every email has a one-click
            way to stop them.</li>
          <li><b>📱 Phone notifications:</b> {phone === "on" ? "on for this device." : phone === "denied" ? "blocked in this browser's settings." :
            phone === "unsupported" ? "not available in this browser." : <>off. <PushButton /></>}</li>
          <li><b>📜 Every transit report in full,</b> with dates, what to lean into and what to avoid.</li>
          <li><b>💼 Career, Money and Love</b> in full, with the windows the chart points to.</li>
          <li><b>🔢 The full numerology report.</b></li>
          {pro && <li><b>💬 Ask Astro Pulse:</b> questions about work, business, money, relationships or health, answered from your own chart.</li>}
        </ul>
        <p className="muted">{shown?.kind === "gift" ? "This is free access: nothing is charged."
          : pro ? `Pro is a 30-day pass${shown?.until ? ` (until ${new Date(shown.until).toLocaleDateString(undefined, { dateStyle: "medium" })})` : ""}. It never charges you again by itself, so there is nothing to cancel.`
            : "Plus is yours to keep: one payment, no renewals."}</p>
        <button className="cta" onClick={close}>Start with what matters today</button>
      </div>
    </Modal>
  );
}
