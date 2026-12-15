# Astro Pulse quality and evaluation log

Calculation fixtures, model evaluations, mobile tests, cost and regression evidence (directive sections 4.4, 6 and 9).
Every entry records the commit, environment, exact commands and actual results. Skipped tests are not passes. Lab
results are labelled as lab proxies; they are not field data.

Last updated: 2026-12-14.

## Standing checks

| Check | Command | Covers |
|---|---|---|
| Backend tests | `cd backend && python -m pytest` | Engine reference values (ayanamsa, ingresses, stations, eclipses, reference charts, Ashtakavarga invariants), transit scanner, question engine, life readings, API, auth, payments, admin, alerts (moto-mocked AWS), and a static check of each function's AWS permissions (moto does not enforce IAM) |
| Template lint | `cd backend && cfn-lint template.yaml` | SAM / CloudFormation template |
| Frontend build | `cd frontend && npm ci && npm run build` | TypeScript type check and production build |
| Ledger completeness | `python scripts/check_ledger.py` | Every AP ID present with a valid status; VERIFIED and RELEASED entries cite evidence |
| Question engine | `cd backend && python scripts/eval_engine.py` | 516 scenarios (12 synthetic charts × 43 questions): routing, pillars, evidence, timing windows, determinism, speed |

CI runs the first four on every pull request and on `main` (`.github/workflows/ci.yml`).

---

## Q-001 · 2026-12-14 · Regression suite on `main` after PR #20
- Commit: `4c5a37d` (merge of PR #20). Environment: Linux, Python 3.12, Node 22.
- `python -m pytest` → **196 passed** in 27.8 s (13 new tests in `tests/test_api_and_worker.py` for AP-01, 02, 03, 07, 14).
- `cfn-lint template.yaml` → no errors.
- `npm run build` → built.
- `python scripts/eval_engine.py` → 516 scenarios, routing fallback 43/43, timing windows found 419/456, analysis time
  median 3 ms, **0 problems**.
- CI on the PR head (`aae89c4`): backend success, frontend success.

## Q-002 · 2026-12-14 · Layout stability, lab proxy (AP-06)
- Builds: before = `main` at `a46a85d`; after = PR #20 branch. Both built with a mocked API.
- Environment: Playwright with the bundled Chromium; device emulation iPhone 12 Mini and Pixel 7;
  `overflow-anchor: none` so the browser could not hide shifts; a reading paragraph watched for 20 s while the page
  idled with its animations running.
- Result: before and after, on both devices, the text moved **0 times** (range 0 px) and the layout-shift score
  (CLS) was **0.000**.
- Meaning: the reported moving text was **not reproduced** in this lab proxy. The fixes for it are precautions. It needs
  a check on the owner's phone and, later, field data (directive target CLS ≤ 0.1 at p75).

## Q-003 · 2026-12-14 · Birth form overlap (AP-06)
- Same builds and environment as Q-002, plus a 1366 × 768 desktop. Signed-in free user with no chart; the birth form
  opened; the page scrolled so the footer was in view; every 12 px inside the form, `document.elementFromPoint` checked
  whether something outside the form was painted on top.
- Before: iPhone 12 Mini **448 of 1,400** points covered by footer links; Pixel 7 **279 of 1,922**; desktop 0
  (footer not in view).
- After: iPhone 12 Mini **0 of 1,400** with the footer in view; desktop 0 of 2,538 with the footer in view; Pixel 7
  0 of 2,077, but the footer was not in view at the measured position, so that device is not conclusive.
- The before screenshot reproduces the owner's report (footer links drawn across the form).

## Q-004 · 2026-12-14 · Account and navigation flows in a browser (AP-03, 04, 07, 08, 13, 14, 15)
- Build: PR #20 branch with a stateful mocked API (no real data; synthetic people such as "Asha Test" and
  `member@example.com`). Pixel 7 emulation and a 1366 × 900 desktop. The scripts live outside the repository for now.
- New paying member, phone:
  - first visit shows the welcome once, with the real alert status ("switch on as soon as you open it", since no chart
    is saved yet); not shown again after reload;
  - the form is empty, not the previous person's details (a device-wide key from the old build was seeded on purpose);
  - the form opens as a child of `<body>`; the save box is ticked by default;
  - Reveal calls `POST /api/register-chart` then `GET /api/me`; 1 chart saved; alerts switch on;
  - switching tabs from the bottom of a long tab: scroll 8,635 → 1,580; the tab bar sits at 70–130 px and the new
    tab's content starts at 141 px (11 px below the bar); focus is on the tab panel;
  - reload shows the chart with **no compute call** (only `/api/me` and `/api/me/plan`); the main button makes no API
    call and scrolls to the chart;
  - My account shows "Saved charts (1)", no "Use in form", the Pro note and "Add another month";
  - after logout no account data remains on the device, only an anonymous "welcome seen" flag (a hash, no email).
- Owner account on the same browser afterwards: their own chart opens straight away; the form shows their own name;
  the save box is unticked because they already have a chart; with the form open, no footer link covers it.
- Admin: Subscribers shows "2 people · 1 paying" including the member who has no admin-visible chart before; "Open chart
  and readings" goes to the home page with the banner "Admin preview of …'s chart · read-only", no Ask tab, data from
  `GET /api/admin/charts/{id}`, and "Back to admin" returns to `#/admin`.
- Limits: mocked API; headless browser with push blocked; not real devices.

## Q-005 · Calculation reference fixtures (AP-16, directive 4.2)
- Existing and passing in Q-001: Lahiri ayanamsa at J2000; 2025 Saturn, Jupiter and node ingress dates; Mercury,
  Venus, Jupiter and Saturn stations; 2024–2026 eclipses; lunations; reference charts of two public figures; Ashtakavarga
  totals over 200 random charts (SAV = 337); navamsa, dasamsa and nakshatra boundaries; Vimshottari balance; DST
  ambiguity.
- Gaps: the reference charts lack a cited source and reliability rating (KNOWLEDGE_REGISTRY G-4); tolerances are in the
  tests but not documented here; no independent second calculator has been compared yet.

## Q-006 · Model evaluation (AP-20)
- None run. No real-model answers have been measured: the Bedrock account returned 403 on 2026-12-12 and no other
  approved credentials exist.
- Plan, before choosing any model: a blinded set of beginner and expert questions, ambiguous inputs, conflicting
  traditions, chart facts, career, relationships, numerology, transit windows, adversarial prompts and missing evidence.
  Score factual grounding (every placement checked against chart facts), citation accuracy, usefulness, clarity,
  latency and cost. Acceptance thresholds are agreed with the owner before the first run. Reference: Claude Fable 5.2.
  Candidates: Claude Sonnet 5.5, Claude Haiku 5.5, open-weight models after licence and hosting review.

## Q-007 · Cost notes (AP-20, directive 4.4)
- Recorded 2026-12-12, to re-verify before any decision: Bedrock global Claude Opus 5.5 at $4 / $20 per million input /
  output tokens; Claude Haiku 5.5 listed at $0.10 / $0.50 in the Bedrock console catalogue.
- Earlier estimate for the current chat design: about ₹17–28 per standard answer and ₹34–60 per deep answer on Opus;
  heavy Pro users can cost more than ₹151 a month. To be replaced by measured cost per active subscriber.

## Q-008 · Mobile performance baseline (directive 6)
- Not measured yet: no LCP or INP figures, lab or field. Q-002 is the only layout-shift figure (lab).

## Q-009 · 2026-12-14 · AWS permissions for switching alerts on (AP-07, AP-02)
- Found by reading `template.yaml` against PR #20 before the backend deploy: the payments function had no access to the
  charts table and the admin function had read-only access, so switching alerts on after a payment or free access
  would fail silently in AWS (the calls are wrapped in `try/except`). moto does not enforce IAM, so the API tests passed.
- Fix (PR #22): payments may Query `EmailIndex` and UpdateItem the charts table; admin may UpdateItem it. Neither may
  create or delete charts.
- New test `backend/tests/test_template_permissions.py`: on the previous template it fails listing exactly the three
  missing permissions; with the fix it passes. Full suite on the PR #22 branch (`198c538`): **198 passed**;
  `cfn-lint`: no errors.
- Rule for future changes: when a handler starts touching another table or index, add a row to `REQUIRED` in that
  test and the permission to `template.yaml`.

## Q-010 · 2026-12-14 · Payment check against Razorpay (AP-01, AP-15)
- Branch `feat/payment-reconcile` (PR #23). `python -m pytest` → **201 passed** (with the two tests below);
  `cfn-lint template.yaml` → no errors; frontend build OK.
- Also added: `test_webhooks_out_of_order_or_repeated_grant_once` (AP-01) and `test_free_access_goes_by_email_not_name`
  (AP-02).
- `test_payment_check_against_razorpay` (Razorpay mocked, synthetic people): reads both pages of payments (106);
  applies the missed captured payment once, with the webhook's rules; an order not paid in full grants nothing; records
  the refund without changing access; lists the failed and the uncaptured payment; a second check applies nothing again
  and logs one refund; non-admins get 403; the nightly event runs the same check and skips when payments aren't set up.
- Browser check (mocked API, desktop and Pixel 7): Admin → Payments shows "Not checked yet", then after "Check now"
  the sections Applied now, Paid but not applied, Refunded and Failed; no horizontal overflow; against the deployed
  backend it says the server update is needed.
- Not yet run against the live Razorpay account (needs the backend deploy).

## Q-011 · 2026-12-14 · Account isolation browser suite (AP-03)
- `frontend/e2e/accounts.e2e.mjs`, run with `npm run e2e` and in CI (job `e2e`). It builds the site, serves it and
  drives Chromium (Playwright 1.63.0) against a fake API that issues opaque tokens and checks every chart against its
  owner. Two made-up people; their charts come from the real engine (`e2e/make_fixtures.py`), which also checks that
  neither person's details appear in the other's chart.
- Each check searches page text, form fields, localStorage, sessionStorage and cookies for the other person's name,
  email, birthplace and chart ids; each scenario also checks the fake API's log for requests or answers that cross
  accounts (login calls aside).
- Scenarios: same phone A → B and back (Pixel 7), a new device (desktop), two tabs with a login over the other session,
  answers held back until after a logout and a new login, direct links (logged out, and Admin for a non-admin), offline
  logout and reconnect, expired login.
- On the code before the fixes (main `c6cac56`): 21 of 32 checks passed. Failures: the login box showed the previous
  person's email; the previous person's account page stayed on screen in another tab; "Welcome to Astro Pulse Pro"
  appeared for a free account in another tab (seen in the failure screenshot); a late 401 logged the new person out; an expired
  login and a late chart answer left the previous person's details in storage.
- During the fix, the suite also caught a regression introduced by the first attempt: keying two sibling components by
  the same email made React render the account page twice. Fixed with distinct key prefixes.
- After the fixes: 33 of 33 in three consecutive runs (about 45 s each), then 40 of 40 with the API-level checks added.
- Limits: fake API, so the real API is covered by the backend tests (`test_charts_are_private_to_their_owner` and the
  chat job owner check); Chromium only; push notifications blocked; not real phones.

## Q-012 · 2026-12-15 · Now tab and planet voices (AP-18, AP-11, AP-22)
- Build: `npm run build` passes. Account isolation suite `npm run e2e`: 40 of 40 (the "saved chart is hers" check now
  finds the birthplace on the Now tab, which names whose chart it is).
- Browser check (Chromium, emulated iPhone 12 Mini, 375 px; mocked API with the made-up Tamsin fixture computed by the
  real engine): the Now tab opens first; themes render in the order headline, notice, actions, when, alternative,
  expandable why; the current Antardasha and Mahadasha lords (Mars, Rahu for this fixture) speak; choosing Saturn opens
  its full lesson; no horizontal overflow; no page errors. Seven tabs fit at 375 px; below 361 px the tab bar scrolls
  sideways.
- Content review of all nine voices against directive section 0: removed or softened lines that promised outcomes
  ("I will put you in rooms...", "What you build, stays", "it will never curdle"). No line claims to know an event in
  the reader's life.
- Limits: no real phones, no beginner testing, no Jyotish expert review, no automated test of the text rules.

## Q-013 · 2026-12-15 · Mulank in depth (AP-17)
- `npm run build` passes; browser check on an emulated iPhone 12 Mini with the made-up Tamsin fixture (born on the
  21st): the card shows "21 → 2 + 1 = 3", the days 3rd, 12th, 21st and 30th, the digit shades, all sections for a Pro
  account, and the personal-year note; no horizontal overflow, no page errors.
- The day lists in `MULANK_DAYS` were checked by hand against the digit-sum rule for 1 to 31.
- Text reviewed against directive section 0 and AP-17: tendencies, not fixed traits; no profession presented as
  destined; no "unlucky number" fear; habits are everyday suggestions, not medical advice.
- Limits: no automated test; texts are our own and not yet tied to cited sources (G-3).

## Q-014 · 2026-12-15 · Quick questions (AP-10)
- `python -m pytest`: all backend tests pass, including the new `test_chart_context_is_optional_validated_and_private`
  (fixed choices only, duplicates removed, skipped answers left out, unknown fields and values refused, another account
  gets 404, the stored chart calculation is unchanged, clearing removes it). `cfn-lint template.yaml` clean (no new
  table or permission). `npm run build` passes; `npm run e2e` 40 of 40.
- Browser check (emulated iPhone 12 Mini, mocked API, made-up fixture): the card shows on the Now tab; choosing "Own
  business", "Married", "New to astrology" and "Money" then Save shows "Based on what you told us: …" with Edit, and the
  7th-house theme switches to spouse wording; no overflow, no page errors.
- Limits: the deployed backend does not accept `context` yet, so answers stay on the device until the deploy.

## Q-015 · 2026-12-15 · Reading depth (AP-05)
- `npm run build` passes; `npm run e2e` 40 of 40.
- Browser check (emulated iPhone 12 Mini, reduced motion, mocked API, made-up fixture): Chart tab in Simple shows the
  period card, "Your birth star", one insight, a single button for charts and expert details, and events without the
  technical summary; Standard shows the earlier layout; the choice survives a reload; no horizontal overflow; no page
  errors.
- Limits: lab only; no beginner testing; other tabs not yet depth-aware.

## Q-016 · 2026-12-15 · Life-area strengths (AP-12)
- `npm run build` passes. Browser check (emulated iPhone 12 Mini, mocked API) with both made-up fixtures: Tamsin's chart
  shows mostly "mixed" with Career and Daily work "well supported" (10th: 32 bindus, lord Mars in the 4th); Oskar's
  shows a spread of all three labels (2nd: 34 bindus, lord Moon in the 9th). Tapping a tile shows its reasons; no
  horizontal overflow; no page errors.
- Labels were checked by hand against the fixtures' bindus, dignities and placements for the tiles opened.
- Limits: no validation against reference interpretations; aspects, vargas and dashas deliberately excluded.

## Q-017 · 2026-12-15 · Planet lessons read aloud (AP-22)
- `npm run build` passes; `npm run e2e` 40 of 40. Browser check (emulated iPhone 12 Mini): each planet card shows
  "Listen to <planet>" and an "Ambient sound" switch; no overflow; no page errors. Headless Chromium has no speech
  voices, so pressing Listen ends at once without an error; the audio itself was not heard in this environment.
- Design: sentences are spoken one by one with per-planet rate, pitch and pause (Saturn 0.72 / 0.6 / 800 ms, Mercury
  1.18 / 1.25 / 150 ms, Ketu 0.8 / 0.95 / 1.1 s, and so on); the first sentence starts inside the tap, which iPhones
  require. The ambient tone is three quiet oscillators through a low-pass filter, faded in and out.
- Limits: voice quality and accent depend on the device's installed voices; needs a check on a real Android phone and
  iPhone.

## Q-018 · 2026-12-15 · Planet encounters, English text (AP-22, D-021)
- `npm test` (new, `frontend/tests/encounter.test.ts`, run in CI): for all nine planets x four roles x four life stages
  x six life areas (864 encounters) the spoken text has no chart jargon (house, dasha, nakshatra, ordinals and so on),
  no guarantee words, no fear words, no grown-up life details for students, five movements, a named story source and a
  length of 1,200 to 4,200 characters. Age, life stage, life area and visitor order have their own cases. 4 of 4 pass.
- `npm run build` passes; `npm run e2e` 40 of 40. Browser check (emulated iPhone 12 Mini, made-up fixture): the card
  opens with the arrival line, "Sit with <planet>" reveals one movement at a time, "Read it all" shows the whole
  encounter, "why this planet" holds the chart reasons and the story source; no overflow, no page errors.
- The device read-aloud from Q-017 is removed (owner rejected it). Recorded studio voices wait for the owner's voice
  choice. Not yet reviewed by the owner or by someone versed in Jyotish.

## Q-019 · 2026-12-15 · Planet voices rewritten about the user's life (AP-22, D-021)
- `npm test` 6 of 6: age and stage; visitor order (Sade Sati first, none once it ends); the main-period voice speaks
  the made-up person's own ages ("I took command of your years at 34. I hold them until you are 41.", "Before me, Moon
  held your years from 24 to 34") and the inside and next stretches; two made-up people hear different Mars text;
  Sade Sati phase and the planet's own move within 75 days are spoken, later moves are not; and for 9 planets x 4 roles
  x 4 stages x 6 areas x 2 period set-ups with rotating work, relationship and strength answers (1,728 cases) the
  spoken text has no chart jargon, guarantees or fear words, no "undefined", and a timeline whenever the planet runs a
  period.
- Read through for the two e2e fixtures (Saturn in Sade Sati and main period, Rahu sub-period, Mars sub-period, Rahu
  main period); a period that began before birth is spoken as "from birth". `npm run build`, `npm run e2e` 40 of 40,
  phone-size check without overflow or page errors.

## Q-020 · 2026-12-15 · Planet speech as one flowing talk (AP-22)
- `npm test` 7 of 7, including: the speech opens with the made-up person's first name, carries the planet's core
  teaching and its spoken links, and has no section titles; the jargon, promise and fear rules now run on the whole
  spoken text (bridges and teaching included) for all 1,728 cases.
- Browser check (emulated iPhone 12 Mini, made-up fixture): with motion allowed, only the paragraphs in view are
  revealed ("111000000000" after opening) and the rest rise in as you scroll; with reduced motion all are shown.
  No overflow, no page errors. `npm run build`; `npm run e2e` 40 of 40.

