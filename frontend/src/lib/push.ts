import { pushKey, pushSubscribe, pushTest } from "./api";

export const pushSupported = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

export function registerSW() {
  if (!("serviceWorker" in navigator)) return;
  window.addEventListener("load", () => navigator.serviceWorker.register("./sw.js", { scope: "./" }).catch(() => undefined));
}

const b64 = (s: string) => {
  const pad = "=".repeat((4 - (s.length % 4)) % 4);
  const raw = atob((s + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
};

export async function pushState(): Promise<"unsupported" | "denied" | "on" | "off"> {
  if (!pushSupported()) return "unsupported";
  if (Notification.permission === "denied") return "denied";
  const reg = await navigator.serviceWorker.getRegistration("./");
  const sub = await reg?.pushManager.getSubscription();
  return sub ? "on" : "off";
}

/** Asks for permission (must run from a click), subscribes this device and sends a test notification. */
export async function enablePush(): Promise<void> {
  if (!pushSupported()) throw new Error("This browser can't show notifications. On iPhone, add Astro Pulse to your Home Screen first.");
  const perm = await Notification.requestPermission();
  if (perm !== "granted") throw new Error("Notifications are blocked. Allow them in your browser's site settings.");
  const reg = (await navigator.serviceWorker.getRegistration("./")) ?? (await navigator.serviceWorker.register("./sw.js", { scope: "./" }));
  await navigator.serviceWorker.ready;
  const { public_key } = await pushKey();
  const sub = (await reg.pushManager.getSubscription()) ??
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(public_key) }));
  await pushSubscribe(sub.toJSON());
  await pushTest().catch(() => undefined);
}

/** Chrome's install prompt, kept so we can offer an "Install app" button. */
let deferred: any = null;
export function captureInstall(onReady: () => void) {
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferred = e; onReady(); });
}
export const canInstall = () => !!deferred;
export async function install() { if (!deferred) return; deferred.prompt(); await deferred.userChoice.catch(() => undefined); deferred = null; }
