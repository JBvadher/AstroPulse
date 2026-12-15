/**
 * Planet lessons read aloud (AP-22): the device's own speech voice (Web Speech API, free, nothing leaves the device)
 * shaped per planet by pace, pitch and the pauses between sentences, over a soft ambient tone made with Web Audio.
 * The voices themselves depend on the phone or browser; we pick the clearest English one available, preferring Indian
 * English. Nothing is downloaded and nothing is sent to a server.
 */
import { Graha } from "./planetVoice";

interface Profile {
  rate: number; pitch: number; pause: number;
  /** Ambient tone: root frequency (Hz), interval ratio for the second tone, tremolo speed (Hz, 0 = none). */
  tone: [number, number, number];
}

/** Matched to each planet's classical character (see planetVoice.ts): Saturn slow and low with long silences,
 * Mercury quick and bright, Mars clipped and firm, Ketu sparse, and so on. */
export const PROFILE: Record<Graha, Profile> = {
  Sun: { rate: 0.95, pitch: 0.9, pause: 350, tone: [130.8, 1.5, 0] },          // C3 + fifth: steady, royal
  Moon: { rate: 0.88, pitch: 1.15, pause: 450, tone: [196.0, 1.26, 0.15] },     // G3 + major third, slow swell
  Mars: { rate: 1.08, pitch: 0.8, pause: 220, tone: [98.0, 1.5, 4] },           // G2 + fifth, drumming pulse
  Mercury: { rate: 1.18, pitch: 1.25, pause: 150, tone: [293.7, 1.33, 6] },     // D4 + fourth, quick shimmer
  Jupiter: { rate: 0.86, pitch: 0.85, pause: 450, tone: [110.0, 1.25, 0.1] },   // A2 + major third, warm and wide
  Venus: { rate: 0.92, pitch: 1.12, pause: 380, tone: [220.0, 1.26, 0.25] },    // A3 + major third, soft
  Saturn: { rate: 0.72, pitch: 0.6, pause: 800, tone: [55.0, 1.5, 0.05] },      // A1 + fifth: deep, slow
  Rahu: { rate: 1.02, pitch: 0.72, pause: 300, tone: [77.8, 1.414, 0.6] },      // tritone: restless
  Ketu: { rate: 0.8, pitch: 0.95, pause: 1100, tone: [146.8, 2.0, 0] },         // octave: bare, still
};

export const canSpeak = () => typeof window !== "undefined" && "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;

function pickVoice(): SpeechSynthesisVoice | null {
  const all = window.speechSynthesis.getVoices().filter((v) => v.lang.toLowerCase().startsWith("en"));
  if (!all.length) return null;
  const score = (v: SpeechSynthesisVoice) =>
    (v.lang.toLowerCase() === "en-in" ? 4 : 0) + (/natural|neural|enhanced|premium|google/i.test(v.name) ? 3 : 0) + (v.localService ? 1 : 0);
  return [...all].sort((a, b) => score(b) - score(a))[0];
}

/** Break text into sentences so each planet's pauses fall where a speaker would breathe (and so long text doesn't
 * stall, which some browsers do with one long utterance). */
const sentences = (text: string) => text.match(/[^.!?]+[.!?]+["”’)]*|[^.!?]+$/g)?.map((s) => s.trim()).filter(Boolean) ?? [];

let current: { stop: () => void } | null = null;

function ambient(tone: Profile["tone"]): () => void {
  const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!AC) return () => undefined;
  const ctx = new AC();
  const master = ctx.createGain();
  master.gain.value = 0;
  const filter = ctx.createBiquadFilter();
  filter.type = "lowpass"; filter.frequency.value = 900;
  filter.connect(master); master.connect(ctx.destination);
  const [root, ratio, trem] = tone;
  const oscs = [root, root * ratio, root / 2].map((f, i) => {
    const o = ctx.createOscillator();
    o.type = i === 2 ? "triangle" : "sine";
    o.frequency.value = f;
    const g = ctx.createGain(); g.gain.value = i === 2 ? 0.25 : 0.5;
    o.connect(g); g.connect(filter); o.start();
    return o;
  });
  if (trem > 0) {
    const lfo = ctx.createOscillator(); lfo.frequency.value = trem;
    const depth = ctx.createGain(); depth.gain.value = 0.012;
    lfo.connect(depth); depth.connect(master.gain); lfo.start(); oscs.push(lfo);
  }
  const t = ctx.currentTime;
  master.gain.linearRampToValueAtTime(0.035, t + 1.5); // quiet, under the voice
  return () => {
    const n = ctx.currentTime;
    master.gain.cancelScheduledValues(n);
    master.gain.setValueAtTime(master.gain.value, n);
    master.gain.linearRampToValueAtTime(0, n + 0.8);
    setTimeout(() => { oscs.forEach((o) => { try { o.stop(); } catch { /* already stopped */ } }); ctx.close().catch(() => undefined); }, 900);
  };
}

/** Speak the text in the planet's voice. Calls onEnd when finished or stopped. Returns a stop function. */
export function speak(planet: Graha, text: string, opts: { sound: boolean; onEnd: () => void }): () => void {
  current?.stop();
  const p = PROFILE[planet];
  const synth = window.speechSynthesis;
  synth.cancel();
  let voice = pickVoice();
  const parts = sentences(text);
  let i = 0, stopped = false, timer = 0;
  const stopTone = opts.sound ? ambient(p.tone) : () => undefined;
  const finish = () => {
    if (stopped) return;
    stopped = true; clearTimeout(timer); synth.cancel(); stopTone();
    if (current === handle) current = null;
    opts.onEnd();
  };
  const next = () => {
    if (stopped) return;
    if (i >= parts.length) { timer = window.setTimeout(finish, 600); return; }
    if (!voice) voice = pickVoice();
    const u = new SpeechSynthesisUtterance(parts[i++]);
    if (voice) { u.voice = voice; u.lang = voice.lang; } else u.lang = "en-IN";
    u.rate = p.rate; u.pitch = p.pitch;
    u.onend = () => { timer = window.setTimeout(next, p.pause); };
    u.onerror = () => finish();
    synth.speak(u);
  };
  const handle = { stop: finish };
  current = handle;
  // The first sentence starts inside the tap itself: iPhones only allow speech that a tap starts directly.
  next();
  return finish;
}

export const stopSpeaking = () => current?.stop();
