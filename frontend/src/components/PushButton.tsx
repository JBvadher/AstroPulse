import { useEffect, useState } from "react";
import { enablePush, pushState } from "../lib/push";

/** Subscribes this device to push notifications (permission is asked on click). */
export function PushButton() {
  const [state, setState] = useState<string>("off");
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => { pushState().then(setState); }, []);
  if (state === "unsupported" || state === "on") return state === "on" ? <span className="muted small">🔔 Phone alerts on</span> : null;
  return (
    <>
      <button className="secondary" onClick={() => enablePush().then(() => { setState("on"); setMsg(null); }).catch((e) => setMsg(e.message))}>
        🔔 Notify me on this device
      </button>
      {msg && <span className="bad small">{msg}</span>}
    </>
  );
}

