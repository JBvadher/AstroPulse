import { useState } from "react";
import { setSession, startLogin, verifyLogin } from "../lib/api";
import { go } from "../lib/hooks";

const LAST_EMAIL = "astropulse.lastEmail";

export function Login({ next = "/account", onDone, intro }: { next?: string; onDone?: () => void; intro?: string }) {
  const [email, setEmail] = useState(() => localStorage.getItem(LAST_EMAIL) ?? "");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [step, setStep] = useState<"email" | "code" | "password">("email");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  async function send(e?: React.FormEvent) {
    e?.preventDefault();
    setBusy(true); setErr(null);
    try {
      const r = await startLogin(email.trim());
      localStorage.setItem(LAST_EMAIL, email.trim().toLowerCase());
      if (r.password) { setMsg(r.message); setStep("password"); return; }
      setMsg(r.message + " Check Spam if it isn't there in a minute."); setStep("code");
    } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  }

  async function verify(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setErr(null);
    try {
      const s = step === "password" ? await verifyLogin(email.trim(), "", password) : await verifyLogin(email.trim(), code.trim());
      setSession(s);
      if (onDone) onDone(); else go(s.is_admin && next === "/admin" ? "/admin" : next);
    } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  }

  return (
    <div className={onDone ? "form" : "card form narrow"}>
      <h2>{onDone ? "First, your email" : "Log in"}</h2>
      <p className="muted">{step === "password" ? "Signing in to the test account for payment reviewers."
        : intro ?? "No password. We email you a 6-digit code, and you stay signed in on this device for 30 days."}</p>
      {step === "email" ? (
        <form onSubmit={send}>
          <label>Email<input type="email" name="email" autoComplete="email" required autoFocus value={email}
            onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></label>
          <div className="actions"><button disabled={busy || !email}>{busy ? "Sending…" : "Email me a code"}</button></div>
        </form>
      ) : step === "password" ? (
        <form onSubmit={verify}>
          {msg && <div className="notice">{msg}</div>}
          <label>Password<input type="password" name="password" autoComplete="current-password" required autoFocus
            value={password} onChange={(e) => setPassword(e.target.value)} /></label>
          <div className="actions">
            <button disabled={busy || !password}>{busy ? "Checking…" : "Log in"}</button>
            <button type="button" className="secondary" disabled={busy} onClick={() => { setStep("email"); setPassword(""); }}>Use another email</button>
          </div>
        </form>
      ) : (
        <form onSubmit={verify}>
          {msg && <div className="notice">{msg}</div>}
          <label>6-digit code<input name="one-time-code" autoComplete="one-time-code" inputMode="numeric" pattern="[0-9]{6}"
            maxLength={6} required autoFocus value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} /></label>
          <div className="actions">
            <button disabled={busy || code.length !== 6}>{busy ? "Checking…" : "Log in"}</button>
            <button type="button" className="secondary" disabled={busy} onClick={() => { setStep("email"); setCode(""); }}>Use another email</button>
            <button type="button" className="link" disabled={busy} onClick={() => send()}>Resend code</button>
          </div>
        </form>
      )}
      {err && <div className="notice warn">{err}</div>}
    </div>
  );
}
