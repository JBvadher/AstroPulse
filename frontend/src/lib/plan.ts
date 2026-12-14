import { useEffect, useState } from "react";
import { ApiError, Level, Plan, Product, createOrder, getPlan, verifyPayment } from "./api";
import { go, useSession } from "./hooks";

const RANK: Record<Level, number> = { free: 0, basic: 1, premium: 2 };
export const atLeast = (have: Level | undefined, need: Level) => RANK[have ?? "free"] >= RANK[need];

/** The signed-in user's plan, refreshed after every purchase. */
const ADMIN_PLAN: Plan = { level: "premium", basic: true, premium_until: null, admin: true };

export function usePlan(): Plan | null {
  const session = useSession();
  const [plan, setPlan] = useState<Plan | null>(null);
  useEffect(() => {
    setPlan(null); // the previous account's plan is never shown, even for a moment, to whoever signs in next
    if (!session) return;
    if (session.is_admin) { setPlan(ADMIN_PLAN); return; } // admins always have everything
    let live = true; // an answer that arrives after the account changed belongs to the previous account: drop it
    const load = () => getPlan().then((p) => { if (live) setPlan(p); })
      .catch(() => { if (live) setPlan({ level: "free", basic: false, premium_until: null }); });
    load();
    window.addEventListener("astropulse-plan", load);
    return () => { live = false; window.removeEventListener("astropulse-plan", load); };
  }, [session?.email, session?.is_admin]); // eslint-disable-line react-hooks/exhaustive-deps
  return session?.is_admin ? ADMIN_PLAN : plan;
}

/** Every unlock button leads to the plans page, where both plans can be compared. */
export function openPlans() {
  try { sessionStorage.setItem("astropulse.plansFrom", JSON.stringify({ hash: window.location.hash || "#/", y: window.scrollY })); } catch { /* ignore */ }
  go("/plans");
}

export function leavePlans() {
  let from = { hash: "#/", y: 0 };
  try { from = JSON.parse(sessionStorage.getItem("astropulse.plansFrom") ?? "null") ?? from; } catch { /* ignore */ }
  window.location.hash = from.hash === "#/plans" ? "#/" : from.hash;
  setTimeout(() => window.scrollTo({ top: from.y }), 60);
}

declare global { interface Window { Razorpay?: any } }

function loadCheckout(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  return new Promise((ok, fail) => {
    const s = document.createElement("script");
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.onload = () => ok();
    s.onerror = () => fail(new Error("Couldn't load the payment window. Check your connection and try again."));
    document.head.appendChild(s);
  });
}

export const PLAN_COPY = {
  basic: { name: "Astro Pulse Plus", price: "₹51", per: "one time" },
  premium: { name: "Astro Pulse Pro", price: "₹151", per: "per month" },
  deep: { name: "Deep answer", price: "₹99", per: "per answer" },
};

/** Opens Razorpay Checkout; resolves with the new plan once the server has verified the payment. */
export async function buy(plan: Product): Promise<Plan | null> {
  await loadCheckout();
  const order = await createOrder(plan);
  return new Promise((resolve, reject) => {
    // Razorpay keeps its window open after a failed attempt so the buyer can retry, so a failure is reported only if
    // they close the window without a successful payment.
    let failed: ApiError | null = null;
    const rzp = new window.Razorpay({
      key: order.key_id, order_id: order.order_id, amount: order.amount, currency: order.currency,
      name: "Astro Pulse", description: `${PLAN_COPY[plan].name} (${PLAN_COPY[plan].price} ${PLAN_COPY[plan].per})`,
      prefill: { email: order.email }, theme: { color: "#7c5cff" },
      handler: async (r: any) => {
        try {
          const p = await verifyPayment(r);
          // a deep answer only adds a credit: no need to reload the plan and the open chart
          if (plan !== "deep") {
            window.dispatchEvent(new Event("astropulse-plan"));
            if (p && p.level !== "free") window.dispatchEvent(new CustomEvent("astropulse-welcome", { detail: { plan, until: p.premium_until } }));
          }
          resolve(p);
        } catch (e) { reject(e); }
      },
      modal: { ondismiss: () => (failed ? reject(failed) : resolve(null)) },
    });
    rzp.on("payment.failed", (r: any) => {
      const why = String(r?.error?.description ?? "The payment didn't go through.").replace(/\.?\s*$/, ".");
      failed = new ApiError(`${why} If money left your account anyway, it is returned automatically, usually within a few working days.`, 402);
    });
    rzp.open();
  });
}
