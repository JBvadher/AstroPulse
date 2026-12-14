// Browser test: on a shared device, one person's details are never shown to the next person (AP-03).
//
// It builds the site, serves it locally and drives it in Chromium against a fake API that keeps accounts apart the way
// the real one does (opaque tokens, every chart checked against its owner). The people are made up: e2e/make_fixtures.py
// computes their charts with the real engine. The real API's own ownership checks are covered by the backend tests.
//
// Run from frontend/: npm run e2e   (needs Python with backend/src/requirements.txt and Playwright's Chromium)
// E2E_SKIP_BUILD=1 reuses the last build. Screenshots of failures go to e2e/.out/.
import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { mkdirSync, readFileSync, rmSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { build, preview } from "vite";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const DIST = path.join(HERE, ".dist");
const OUT = path.join(HERE, ".out");
const FIXTURES = path.join(HERE, ".fixtures");
const API = "https://api.test";
const CODE = "246810";
const WAIT = 10_000;

// ------------------------------------------------------------------ fake API
/** The API as far as accounts go: login codes, opaque tokens, charts that belong to one account, plans, past questions.
 * `hold` keeps a response back until the test releases it, to deliver answers after the account has changed. */
class FakeApi {
  constructor(people) {
    this.people = people;
    this.reset();
  }

  reset() {
    this.tokens = new Map(); // token -> email
    this.charts = {}; // email -> charts
    this.calls = []; // every request: method, path, who the token belonged to when it arrived, status
    this.holds = [];
    this.inflight = 0;
    this.offline = false;
    this.chats = {
      [this.people.tamsin.email]: [{
        id: "q-1", at: "2026-12-10T10:00:00Z", question: "Will my pottery studio grow next year? (asked by Tamsin)",
        chart_name: "Tamsin Quill", mode: "standard",
        answer: { type: "answer", lean: "likely_yes", verdict: "Likely yes", headline: "A steady rise", summary: "Growth after March." },
      }],
    };
  }

  person(email) { return Object.values(this.people).find((p) => p.email === email); }
  /** What must not be on screen or in storage while someone else uses the device. */
  markers(key) {
    const p = this.people[key];
    return [...p.markers, ...(this.charts[p.email] ?? []).map((c) => c.user_id)];
  }
  seedChart(key) {
    const p = this.people[key];
    const chart = { user_id: `c${randomBytes(5).toString("hex")}`, name: p.birth.name, status: p.level === "free" ? "paused" : "active",
      created_at: "2026-12-01T09:00:00+00:00", birth: { ...p.birth } };
    (this.charts[p.email] ??= []).push(chart);
    return chart;
  }
  expire(email) { for (const [t, e] of this.tokens) if (e === email) this.tokens.delete(t); }
  /** Hold matching requests. `late`: work out the answer only when released (so a token removed meanwhile gets 401). */
  hold(match, { late = false, times = 1 } = {}) {
    let release;
    const gate = new Promise((r) => { release = r; });
    const h = { match, late, left: times, hits: 0, gate };
    this.holds.push(h);
    return { release: () => release(), hits: () => h.hits };
  }
  plan(email) {
    const p = this.person(email);
    return p.level === "premium"
      ? { level: "premium", basic: true, premium_until: "2027-01-13T00:00:00+00:00", payments_enabled: true, deep_credits: 0 }
      : { level: p.level, basic: p.level !== "free", premium_until: null, payments_enabled: true, deep_credits: 0 };
  }
  blueprintFor(birth) {
    const p = Object.values(this.people).find((x) => x.birth.date === birth.date);
    return p ? structuredClone(p.blueprint) : null;
  }

  answer(method, p, who, body) {
    const mine = who ? (this.charts[who] ??= []) : [];
    const authed = (fn) => (who ? fn() : [401, { error: "Please log in again." }]);
    if (method === "POST" && p === "/api/auth/start") return [200, { message: `We emailed a code to ${body.email}.` }];
    if (method === "POST" && p === "/api/auth/verify") {
      if (body.code !== CODE || !this.person(body.email)) return [400, { error: "That code is wrong or has expired." }];
      const token = randomBytes(16).toString("hex");
      this.tokens.set(token, body.email);
      return [200, { token, email: body.email, is_admin: false }];
    }
    if (method === "POST" && p === "/api/auth/logout") return [200, { ok: true }];
    if (method === "POST" && p === "/api/preview-chart") {
      const bp = this.blueprintFor(body);
      return bp ? [200, bp] : [400, { error: "Unknown test person" }];
    }
    if (method === "GET" && p === "/api/me") return authed(() => [200, { email: who, is_admin: false, charts: mine }]);
    if (method === "GET" && p === "/api/me/plan") return authed(() => [200, this.plan(who)]);
    if (p.startsWith("/api/me/charts/")) {
      return authed(() => {
        const c = mine.find((x) => x.user_id === decodeURIComponent(p.split("/").pop()));
        if (!c) return [404, { error: "Chart not found." }]; // someone else's chart looks exactly like a missing one
        if (method === "GET") return [200, { ...this.blueprintFor(c.birth), chart: c }];
        if (method === "PATCH") { Object.assign(c, body); return [200, { chart: c }]; }
        if (method === "DELETE") { mine.splice(mine.indexOf(c), 1); return [200, { ok: true }]; }
        return [405, { error: "Method not allowed" }];
      });
    }
    if (method === "POST" && p === "/api/register-chart") {
      return authed(() => {
        const bp = this.blueprintFor(body);
        if (!bp) return [400, { error: "Unknown test person" }];
        let c = mine.find((x) => x.birth.date === body.date);
        if (!c) {
          c = { user_id: `c${randomBytes(5).toString("hex")}`, name: body.name, status: this.plan(who).basic ? "active" : "paused",
            created_at: new Date().toISOString(), birth: { ...body, email: undefined } };
          mine.push(c);
        }
        return [201, { ...bp, user_id: c.user_id, status: c.status, saved: true, email_sent: false }];
      });
    }
    if (method === "GET" && p === "/api/chat/history") {
      return authed(() => [200, { items: this.chats[who] ?? [], used: 0, limit: 5, deep_credits: 0 }]);
    }
    if (p.startsWith("/api/chat/job/")) return authed(() => [404, { error: "Not found" }]);
    if (p.startsWith("/api/push/")) return [200, { ok: true }];
    if (p.startsWith("/api/admin/")) return authed(() => [403, { error: "Admins only." }]);
    return [404, { error: "Not found" }];
  }

  async handle(route) {
    const req = route.request();
    const url = new URL(req.url());
    const token = (req.headers().authorization ?? "").replace(/^Bearer /, "");
    const owner = token ? this.tokens.get(token) ?? null : null;
    const call = { method: req.method(), path: url.pathname, owner, token, status: 0 };
    this.calls.push(call);
    if (this.offline) { call.status = -1; return route.abort("internetdisconnected"); }
    this.inflight++;
    try {
      let body = {};
      try { body = req.postDataJSON() ?? {}; } catch { /* no body */ }
      const h = this.holds.find((x) => x.left > 0 && x.match(call));
      if (h) { h.left--; h.hits++; call.held = true; }
      const work = () => {
        const who = token ? this.tokens.get(token) ?? null : null;
        const [status, data] = this.answer(call.method, call.path, who, body);
        if (call.method === "POST" && call.path === "/api/auth/logout" && token) this.tokens.delete(token);
        return [status, data];
      };
      let res = h?.late ? null : work();
      if (h) { this.inflight--; await h.gate; this.inflight++; }
      if (!res) res = work();
      call.status = res[0];
      call.body = JSON.stringify(res[1]);
      await route.fulfill({ status: res[0], contentType: "application/json", body: call.body, headers: { "access-control-allow-origin": "*" } });
    } catch {
      /* the page went away while the answer was held */
    } finally {
      this.inflight--;
    }
  }
}

/** Place search (photon.komoot.io): only the test people's birthplaces. */
function places(people) {
  return (route) => {
    const q = (new URL(route.request().url()).searchParams.get("q") ?? "").toLowerCase();
    const features = Object.values(people)
      .filter((p) => p.birth.place.toLowerCase().startsWith(q.slice(0, 4)))
      .map((p) => {
        const [name, state, country] = p.birth.place.split(", ");
        return { geometry: { coordinates: [p.birth.longitude, p.birth.latitude] }, properties: { name, state, country } };
      });
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ features }) });
  };
}

// ------------------------------------------------------------------ results
const results = [];
let current = "";
function check(name, ok, detail = "") {
  results.push({ scenario: current, name, ok: !!ok, detail });
  console.log(`  ${ok ? "✓" : "✗"} ${name}${!ok && detail ? `\n      ${detail}` : ""}`);
  return ok;
}
const pageErrors = [];

// ------------------------------------------------------------------ browser helpers
let BASE = "";
let browser;
let api;

async function device(opts = {}) {
  const ctx = await browser.newContext({ ...opts, reducedMotion: "reduce", serviceWorkers: "block" });
  await ctx.route(`${API}/**`, (r) => api.handle(r));
  await ctx.route("https://photon.komoot.io/**", places(api.people));
  // nothing else leaves the test machine (fonts, analytics)
  await ctx.route((u) => !u.href.startsWith(BASE) && !u.href.startsWith(API) && !u.href.startsWith("https://photon.komoot.io")
    && !u.href.startsWith("data:") && !u.href.startsWith("blob:"), (r) => r.abort());
  ctx.on("page", (p) => watch(p));
  return ctx;
}
function watch(p) {
  p.on("pageerror", (e) => pageErrors.push(`${current}: ${e.message}`));
}
async function tab(ctx) { const p = await ctx.newPage(); return p; }

async function until(fn, what, timeout = WAIT) {
  const end = Date.now() + timeout;
  let last;
  while (Date.now() < end) {
    try { last = await fn(); if (last) return last; } catch (e) { last = e; }
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error(`timed out waiting for ${what}${last instanceof Error ? ` (${last.message})` : ""}`);
}
/** Wait until no request is being answered (held ones aside), then let React finish. */
async function settle(page, quiet = 400) {
  let calm = 0;
  const end = Date.now() + WAIT;
  while (calm < quiet && Date.now() < end) {
    await new Promise((r) => setTimeout(r, 50));
    calm = api.inflight > 0 ? 0 : calm + 50;
  }
  await page.waitForTimeout(100);
}
const signedIn = (page) => page.evaluate(() => JSON.parse(localStorage.getItem("astropulse.session") ?? "null")?.email ?? null);
async function go(page, hash) {
  if (page.url().startsWith(BASE)) await page.evaluate((h) => { window.location.hash = h; }, hash);
  else await page.goto(BASE + hash);
  await page.waitForTimeout(50);
}

/** Everything of this person's that the page shows or keeps: text, form fields, title, storage, cookies. */
async function exposure(page, key) {
  return page.evaluate((markers) => {
    const where = [
      ["page text", `${document.title}\n${document.body?.textContent ?? ""}`],
      ["a form field", [...document.querySelectorAll("input, textarea, select")].map((e) => e.value).join("\n")],
      ...[["localStorage", localStorage], ["sessionStorage", sessionStorage]].flatMap(([n, s]) =>
        Object.keys(s).map((k) => [`${n} "${k}"`, `${k}=${s.getItem(k)}`])),
      ["a cookie", document.cookie],
    ];
    return where.flatMap(([w, s]) => {
      const hit = markers.filter((m) => s.includes(m));
      if (!hit.length) return [];
      const at = s.indexOf(hit[0]);
      const around = s.slice(Math.max(0, at - 60), at + 60).replace(/\s+/g, " ");
      return [`${w} has ${hit.map((m) => `"${m}"`).join(", ")} (…${around}…)`];
    });
  }, api.markers(key));
}
async function noExposure(page, key, name) {
  const found = await exposure(page, key);
  return check(name, found.length === 0, found.join("; "));
}

async function login(page, key) {
  const p = api.people[key];
  await go(page, "#/login");
  const email = page.locator("input[name=email]");
  await email.waitFor({ timeout: WAIT });
  await email.fill(p.email);
  await page.locator("button", { hasText: "Email me a code" }).click();
  await page.locator("input[name=one-time-code]").fill(CODE);
  await page.locator("button", { hasText: /^Log in$/ }).click();
  await until(async () => (await signedIn(page)) === p.email, `${key} to be signed in`);
  await settle(page);
}
async function dismissWelcome(page) {
  const pop = page.locator(".welcome-pop button.cta");
  if (await pop.isVisible().catch(() => false)) { await pop.click(); await page.waitForTimeout(300); }
}
async function logout(page) {
  await go(page, "#/account");
  await page.locator("button", { hasText: "Log out" }).click({ timeout: WAIT });
  await until(async () => (await signedIn(page)) === null, "the session to end");
  await settle(page);
}
async function chartShown(page, key) {
  const first = api.people[key].birth.name.split(" ")[0];
  await until(() => page.evaluate((n) => document.querySelector(".welcome h2")?.textContent?.includes(n) ?? false, first),
    `${key}'s chart to show`);
}
async function revealNewChart(page, key) {
  const b = api.people[key].birth;
  await go(page, "#/");
  await settle(page);
  await dismissWelcome(page);
  const button = page.locator("button.cta").first();
  await button.click();
  await page.locator("input[type=date]").waitFor({ timeout: WAIT });
  const name = await page.locator("input[name=name]").inputValue();
  await page.locator("input[name=name]").fill(b.name);
  await page.locator("input[type=date]").fill(b.date);
  await page.locator("input[type=time]").fill(b.time);
  await page.locator(".place input").fill(b.place.split(",")[0]);
  await page.locator(".suggest li").first().click({ timeout: WAIT });
  await page.locator(".reveal-btn").click();
  await chartShown(page, key);
  await settle(page);
  return name;
}
const computeCalls = (from) => api.calls.slice(from).filter((c) => ["/api/register-chart", "/api/preview-chart"].includes(c.path));

const ONLY = (process.env.E2E_ONLY ?? "").toLowerCase();
async function scenario(name, fn) {
  if (ONLY && !name.toLowerCase().includes(ONLY)) return;
  current = name;
  console.log(`\n${name}`);
  api.reset();
  const contexts = [];
  const open = async (opts) => { const c = await device(opts); contexts.push(c); return c; };
  try {
    await fn(open);
    // API layer: no request made with one person's login asked for, or received, another person's data. (Logging in
    // over someone's session sends the new email to /api/auth/*, which is identity, not account data.)
    const keys = Object.keys(api.people);
    const crossed = keys.flatMap((viewer) => keys.filter((k) => k !== viewer).flatMap((other) => {
      const marks = api.markers(other);
      return api.calls.filter((c) => c.owner === api.people[viewer].email && !c.path.startsWith("/api/auth/"))
        .filter((c) => marks.some((m) => c.path.includes(m) || (c.body ?? "").includes(m)))
        .map((c) => `${viewer}'s login: ${c.method} ${c.path} (${c.status}) involved ${other}'s data`);
    }));
    check("the API never asked for or sent one person's data under another person's login", crossed.length === 0, crossed.join("; "));
  } catch (e) {
    check("finished without errors", false, e.message.split("\n")[0]);
    for (const [i, c] of contexts.entries()) {
      for (const [j, p] of c.pages().entries()) {
        await p.screenshot({ path: path.join(OUT, `${name.replace(/\W+/g, "-")}-${i}-${j}.png` ) }).catch(() => undefined);
      }
    }
  } finally {
    for (const c of contexts) await c.close().catch(() => undefined);
  }
}

// ------------------------------------------------------------------ scenarios
const PHONE = devices["Pixel 7"];
const DESKTOP = { viewport: { width: 1366, height: 900 } };

async function scenarios() {
  await scenario("Same phone: Tamsin logs out, then Oskar logs in (and back again)", async (open) => {
    const p = await tab(await open(PHONE));
    await login(p, "tamsin");
    await dismissWelcome(p);
    const typed = await revealNewChart(p, "tamsin");
    check("the form starts empty for a new account", typed === "", `name field had "${typed}"`);
    check("her chart is saved to her account", (api.charts["tamsin@example.com"] ?? []).length === 1);

    await logout(p);
    await noExposure(p, "tamsin", "after logging out, nothing of hers is on the page or kept on the phone");
    await go(p, "#/login");
    const box = await p.locator("input[name=email]").inputValue();
    check("the login box does not show her email to the next person", box === "", `it shows "${box}"`);

    await login(p, "oskar");
    await go(p, "#/");
    await settle(p);
    await noExposure(p, "tamsin", "Oskar's home page shows nothing of hers");
    const typed2 = await revealNewChart(p, "oskar");
    check("Oskar's form starts empty", typed2 === "", `name field had "${typed2}"`);
    await noExposure(p, "tamsin", "with Oskar's chart open, nothing of hers anywhere");

    const backSeen = [];
    for (let i = 1; i <= 6; i++) {
      const moved = await p.goBack({ timeout: 3000 }).catch(() => null);
      await settle(p);
      const found = await exposure(p, "tamsin");
      if (found.length) backSeen.push(`step ${i} (${new URL(p.url()).hash || "#/"}): ${found.join("; ")}`);
      if (!moved && i > 1) break;
    }
    check("the back button never brings back her details", backSeen.length === 0, backSeen.join(" | "));
    await go(p, "#/");

    const before = api.calls.length;
    await p.reload();
    await chartShown(p, "oskar");
    await settle(p);
    check("a reload shows Oskar's chart without computing it again", computeCalls(before).length === 0,
      computeCalls(before).map((c) => c.path).join(", "));
    await noExposure(p, "tamsin", "after the reload, nothing of hers");

    // reverse order on the same phone
    await logout(p);
    await noExposure(p, "oskar", "after Oskar logs out, nothing of his is left");
    const mark = api.calls.length;
    await login(p, "tamsin");
    await dismissWelcome(p);
    await go(p, "#/");
    await chartShown(p, "tamsin");
    await settle(p);
    check("Tamsin's saved chart opens straight away when she logs back in, without the form",
      !(await p.locator(".birth-form").isVisible()) && computeCalls(mark).length === 0, computeCalls(mark).map((c) => c.path).join(", "));
    await noExposure(p, "oskar", "Tamsin's session shows nothing of Oskar's");
  });

  await scenario("New device: the saved chart comes back", async (open) => {
    const chart = api.seedChart("tamsin");
    const p = await tab(await open(DESKTOP));
    const mark = api.calls.length;
    await login(p, "tamsin");
    await dismissWelcome(p);
    await go(p, "#/");
    await chartShown(p, "tamsin");
    await settle(p);
    const opened = api.calls.slice(mark).filter((c) => c.path === `/api/me/charts/${chart.user_id}` && c.owner === "tamsin@example.com");
    check("her saved chart opens directly on a device she has never used", opened.length > 0 && !(await p.locator(".birth-form").isVisible()));
    check("nothing is computed again", computeCalls(mark).length === 0, computeCalls(mark).map((c) => c.path).join(", "));
    check("the chart shown is hers (birthplace on the page)", await p.evaluate(() => document.body.textContent.includes("Nashik")));
  });

  await scenario("Two tabs: someone else logs in from the other tab", async (open) => {
    api.seedChart("tamsin");
    api.seedChart("oskar");
    const ctx = await open(DESKTOP);
    const home = await tab(ctx);
    // Oskar used this laptop before (his chart is remembered on it), then Tamsin logs in over his session
    await login(home, "oskar");
    await go(home, "#/");
    await chartShown(home, "oskar");
    await login(home, "tamsin");
    await dismissWelcome(home);
    await go(home, "#/");
    await chartShown(home, "tamsin");
    await settle(home);
    await home.locator(".tabs button.t-ask").click();
    await until(() => home.locator(".ask-past").isVisible(), "her past questions");
    const account = await tab(ctx);
    await go(account, "#/account");
    await until(() => account.evaluate(() => document.body.textContent.includes("tamsin@example.com")), "her account page");

    const other = await tab(ctx);
    await login(other, "oskar");
    await until(async () => (await signedIn(home)) === "oskar@example.com", "the first tab to see the new session");
    await settle(home);
    await noExposure(home, "tamsin", "the tab that showed her chart and past questions now shows nothing of hers");
    await noExposure(account, "tamsin", "the tab that showed her account page now shows nothing of hers");

    await logout(other);
    await until(async () => (await signedIn(home)) === null, "the other tabs to see the logout");
    await settle(home);
    await noExposure(home, "oskar", "after logging out in one tab, the other tabs show nothing of his");
    await noExposure(account, "oskar", "... including the account tab");
  });

  await scenario("Answers that arrive after the account changed", async (open) => {
    api.seedChart("tamsin");
    const p = await tab(await open(PHONE));
    const isTamsin = (c) => c.owner === "tamsin@example.com";
    // her chart and plan are on their way when she logs out and Oskar logs in
    const slowChart = api.hold((c) => isTamsin(c) && c.path.startsWith("/api/me/charts/"));
    const slowPlan = api.hold((c) => isTamsin(c) && c.path === "/api/me/plan"); // her Pro plan, answered before she left
    const deadPlan = api.hold((c) => isTamsin(c) && c.path === "/api/me/plan", { late: true, times: 20 }); // 401 after logout
    await login(p, "tamsin");
    await go(p, "#/");
    await until(() => slowChart.hits() > 0, "her chart to be requested");
    await logout(p);
    await login(p, "oskar");
    await go(p, "#/");
    await settle(p);
    slowChart.release(); slowPlan.release(); deadPlan.release();
    await settle(p, 800);
    check("a late 'please log in again' for her session does not log Oskar out", (await signedIn(p)) === "oskar@example.com",
      `signed in: ${await signedIn(p)}`);
    await noExposure(p, "tamsin", "her chart, arriving late, is not shown to Oskar");
    check("her Pro welcome does not appear for Oskar", (await p.locator(".welcome-pop").count()) === 0);
  });

  await scenario("Direct links", async (open) => {
    const p = await tab(await open(PHONE));
    await p.goto(`${BASE}#/account`);
    await p.locator("input[name=email]").waitFor({ timeout: WAIT });
    check("a logged-out visit to My account asks to log in", true);
    await p.goto(`${BASE}#/admin`);
    await p.locator("input[name=email]").waitFor({ timeout: WAIT });
    check("a logged-out visit to Admin asks to log in", true);
    check("no account data was requested without a login", !api.calls.some((c) => c.token && c.path !== "/api/auth/logout"));
    await login(p, "oskar");
    const mark = api.calls.length;
    await go(p, "#/admin");
    await until(() => p.evaluate(() => document.body.textContent.includes("This page is for admins only.")), "the admins-only note");
    await settle(p);
    check("Admin is closed to someone who isn't an admin, without asking the server for admin data",
      !api.calls.slice(mark).some((c) => c.path.startsWith("/api/admin/")));
  });

  await scenario("Offline and back online", async (open) => {
    api.seedChart("tamsin");
    const ctx = await open(PHONE);
    const p = await tab(ctx);
    await login(p, "tamsin");
    await dismissWelcome(p);
    await go(p, "#/");
    await chartShown(p, "tamsin");
    await settle(p);
    await go(p, "#/account");
    await p.locator("button", { hasText: "Log out" }).waitFor({ timeout: WAIT });

    api.offline = true;
    await ctx.setOffline(true);
    await p.locator("button", { hasText: "Log out" }).click();
    await until(async () => (await signedIn(p)) === null, "logging out without a connection");
    await settle(p);
    await noExposure(p, "tamsin", "logging out with no connection still clears her details from the phone");
    await go(p, "#/login");
    await p.locator("input[name=email]").fill("oskar@example.com");
    await p.locator("button", { hasText: "Email me a code" }).click();
    await until(() => p.locator(".notice.warn").isVisible(), "an error message");
    check("asking for a code with no connection shows an error instead of breaking", true);

    api.offline = false;
    await ctx.setOffline(false);
    await login(p, "oskar");
    await go(p, "#/");
    await settle(p);
    await noExposure(p, "tamsin", "back online, Oskar sees nothing of hers");
  });

  await scenario("Expired login", async (open) => {
    api.seedChart("tamsin");
    const p = await tab(await open(PHONE));
    await login(p, "tamsin");
    await dismissWelcome(p);
    await go(p, "#/");
    await chartShown(p, "tamsin");
    await settle(p);
    api.expire("tamsin@example.com");
    await p.reload();
    await until(async () => (await signedIn(p)) === null, "the expired session to end");
    await settle(p);
    check("the page shows a logged-out state", await p.locator("nav a[href='#/login']").isVisible());
    await noExposure(p, "tamsin", "when her login expires, her details don't stay on the phone");
    await login(p, "oskar");
    await go(p, "#/");
    await settle(p);
    await noExposure(p, "tamsin", "the next person sees nothing of hers");
  });
}

// ------------------------------------------------------------------ run
async function main() {
  mkdirSync(OUT, { recursive: true });
  const py = spawnSync(process.env.PYTHON ?? "python3", [path.join(HERE, "make_fixtures.py"), FIXTURES], { stdio: "inherit" });
  if (py.status !== 0) throw new Error("could not make the test charts (is Python with the backend requirements installed?)");
  const people = JSON.parse(readFileSync(path.join(FIXTURES, "people.json"), "utf8"));

  if (!process.env.E2E_SKIP_BUILD) {
    rmSync(DIST, { recursive: true, force: true });
    process.env.VITE_API_URL = API;
    await build({ root: ROOT, logLevel: "warn", build: { outDir: DIST, emptyOutDir: true } });
  }
  const server = await preview({ root: ROOT, logLevel: "warn", build: { outDir: DIST }, preview: { port: 4190, host: "127.0.0.1" } });
  BASE = (server.resolvedUrls?.local?.[0] ?? "http://127.0.0.1:4190/").replace(/\/?$/, "/");

  api = new FakeApi(people);
  browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
  try {
    await scenarios();
  } finally {
    await browser.close();
    await new Promise((r) => server.httpServer.close(r));
  }

  for (const e of pageErrors) results.push({ scenario: "page errors", name: e, ok: false });
  const failed = results.filter((r) => !r.ok);
  console.log(`\n${results.length - failed.length} of ${results.length} checks passed.`);
  if (pageErrors.length) console.log(`Page errors:\n  ${pageErrors.join("\n  ")}`);
  if (failed.length) {
    console.log(`Failed:\n${failed.map((r) => `  - [${r.scenario}] ${r.name}${r.detail ? `: ${r.detail}` : ""}`).join("\n")}`);
    process.exitCode = 1;
  }
}

main().catch((e) => { console.error(e); process.exitCode = 1; });
