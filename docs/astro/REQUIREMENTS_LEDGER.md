# Astro Pulse requirements ledger

The status of every requirement in `ASTRO_PULSE_MASTER_DIRECTIVE.md`, with evidence. The directive holds the full
acceptance criteria for each ID; the checklists below break them into testable items and never replace or weaken them.

**Status words:** REPORTED, INVESTIGATING, PLANNED, IN_PROGRESS, BLOCKED, IMPLEMENTED_UNVERIFIED, VERIFIED, RELEASED.
`VERIFIED` needs acceptance evidence. `RELEASED` needs deployment evidence. Every status change adds a dated history line
with its reference, evidence and remaining limitations. Reopen an ID on regression; never delete one.
`scripts/check_ledger.py` (run in CI) checks that every ID is here with a valid status and that VERIFIED or RELEASED
entries cite evidence. It checks this document's completeness, not whether the product is correct.

**Deployment note (2026-12-14):** the frontend deploys to GitHub Pages on merge. The backend is deployed by the product
owner with `sam deploy`; its last deploy was on 2026-12-12 and included PRs up to #18. Checked on 2026-12-14 at
19:51 UTC: the live API sends the `X-Content-Type-Options: nosniff` header that PR #17 added, and
`GET /api/pay/reconcile` (PR #23) returns 404. PR #19 changed only the frontend. Backend parts of PRs #20, #22 and #23
are therefore not live until the next deploy.

**Owner of every ID:** Claude sessions build and test; the product owner approves scope, cost and policy, deploys the
backend and does real-device checks.

Last updated: 2026-12-15.

## Feedback map (Round 8 feedback, 2026-12-14)

| # | Feedback (summary, no personal details) | AP IDs |
|---|---|---|
| — | Ask Astro Pulse: deep knowledge base, cheap model for writing, open-source options, top-quality answers for free | AP-20 |
| 1 | A member who paid ₹151 was missing from Admin → Subscribers | AP-01 |
| 2 | Couldn't give free access to someone before they subscribed | AP-02 |
| 3 | Mobile feels congested | AP-05 |
| 4 | Logging into another account on the same laptop showed the previous person's birth details | AP-03 |
| 5 | Every reload or "Reveal" opened the form; is the chart recomputed each time? | AP-03, AP-04 |
| 6 | A button overlapped other text (birth form) | AP-06 |
| 7 | Welcome popup after subscribing, listing what is unlocked and that alerts are on | AP-07 |
| 8 | Switch alerts on automatically when someone subscribes | AP-07 |
| 9 | Go to the top when changing tabs | AP-08 |
| 10 | Text keeps moving on mobile | AP-06 |
| 11 | Too much jargon and text for a beginner | AP-05 |
| 12 | Like, dislike or neutral on each part | AP-09 |
| 13 | Form choices: married or not, job or business, astrology knowledge | AP-10 |
| 14 | Research and improve mobile | AP-05 |
| 15 | Too much text for a busy business owner; show what ₹151 is worth; research how astrologers add value | AP-05, AP-11 |
| 16 | Chart and house ranking, comparing people, partnership questions, "who would win at cards" | AP-12 |
| 17 | The nakshatra (Anuradha) text means nothing to a beginner | AP-05, AP-11 |
| 18 | Remove "Use in form" | AP-13 |
| 19 | Admin "Open" should show the chart on the home page | AP-14 |
| 20 | How does a member cancel? | AP-15 |
| 21 | Career reading pointed to law for someone in a trading business; check for mistakes without forcing a match | AP-16 |
| 22 | Mulank needs much more depth | AP-17 |
| 23 | A first "live / current" tab: outcome first, then the reasoning | AP-18 |
| 24 | Everything far more granular (current period card) | AP-11, AP-18 |
| 25 | Transit alerts should say what changes in life, not the mechanics | AP-19 |
| 26 | Which clothing colours to wear for which occasion, each day | AP-21 (proposed) |
| 27 | Each planet's lessons, in its own voice | AP-22 (approved 2026-12-15) |
| 28 | A new member's chart wasn't saved (0 saved charts, not in admin) | AP-03, AP-01 (mapping by Claude; owner to confirm) |

Items 26 to 28 are not in the directive's register. The mappings and the proposed IDs are recorded in
`DECISIONS.md` (D-013) and need the owner's approval.

## Phase plan (directive section 8)

| Phase | IDs | Gate to leave the phase |
|---|---|---|
| 1. Containment and audit | AP-01, AP-02, AP-03, AP-15 | P0 regression tests pass; backend deployed; owner confirms the reported member is listed and a second account on the same device sees no one else's data |
| 2. Foundation | AP-04, AP-06, AP-08, AP-14, AP-16 (audit) | Recompute and cache policy measured; layout stable on real phones; career audit written; calculation reference fixtures and source registry started |
| 3. Product experience | AP-05, AP-07, AP-10, AP-11, AP-18, AP-19 | Mobile current-first prototype tested with beginners and business users; alert lifecycle complete |
| 4. Intelligence | AP-20, AP-17, deeper AP-16/18/19 | Source registry with rights checked; blinded evaluation set and thresholds agreed before choosing models; cost per subscriber approved |
| 5. Enhancements | AP-09, AP-12, AP-13 (done early) | Feedback loop, consent-based comparisons |
| 6. Continuous review | all | Compare task completion, usefulness, retention, cancellations, support and cost against the baseline |

Research for phase 4 (sources, model candidates, costs) may run alongside phases 1 to 3 without delaying P0 work.

---

### AP-01 — Subscriber reconciliation
- Severity: P0 · Phase: 1 · Feedback: 1, 28
- Status: IN_PROGRESS (2026-12-14, PRs #20, #23)
- Root cause (verified in code): the admin list was a scan of saved charts, so someone who paid without saving a chart
  appeared nowhere the admin looked. Payment and plan records were correct; they just weren't shown.
- Checklist:
  - [x] Every account is listed: a `people` index written at login, payment, chart save and free access, plus a 60-day
        backfill from the audit log, plan records and payment records. Evidence: `test_people_who_paid_or_logged_in_without_a_chart_are_listed`, `test_accounts_from_before_the_people_index_are_backfilled`.
  - [x] Admin shows plan state (Pro, Pro ended with Plus kept, Plus, free access, admin, free), end date, last payment
        (amount, plan, date, Razorpay payment id). Evidence: `test_admin_sees_payments_and_plan_state`.
  - [x] Paid access only from a server-verified payment: checkout signature (HMAC) and webhook signature checked, order
        must be `paid` with the full amount, grant is idempotent, a payment can't be claimed by another account.
        Evidence: `test_checkout_verify_and_webhook` (existing).
  - [x] Server reads every page of DynamoDB results for these lists (scan and query pagination in `admin.py`). Code only;
        not load-tested.
  - [x] Reconciliation with Razorpay (PR #23): Admin → Payments lists Razorpay payments of the last 35 days against the
        applied records, with the last check time; runs nightly at 03:00 IST and on demand. A captured payment that was
        never applied (for example a lost webhook) is applied with the webhook's rules (order paid in full, email and plan
        in the order notes), so nobody is charged again or gets unpaid access. Evidence: `test_payment_check_against_razorpay`
        (QUALITY_EVAL Q-010).
  - [x] Failed, refunded and paid-but-uncaptured payments are shown; a refund is recorded on the payment and tagged in
        the people list, without changing access automatically (DECISIONS D-015). Evidence: same test, Q-010.
  - [x] A second check applies nothing twice. Evidence: same test.
  - [ ] Pending checkouts (order created, never paid) are not listed; they are abandoned checkouts, not payments.
        "Cancelled at period end" does not apply because nothing renews (see AP-15).
  - [x] Out-of-order and repeated webhooks: `payment.captured` before the order is paid grants nothing; `order.paid`
        grants once; a repeated webhook and the browser's verify add nothing. Evidence:
        `test_webhooks_out_of_order_or_repeated_grant_once` (PR #23).
  - [ ] Confirm the Razorpay account captures payments automatically. Access is granted only when the order is `paid`;
        an authorized but uncaptured payment is never applied and Razorpay refunds it after the capture timeout.
  - [ ] Entitlements are keyed by the verified, normalized login email (an email change moves the plan, see
        `test_email_change_moves_plan_chat_and_devices`). The directive asks for stable internal user IDs: decide whether
        to add an account ID (DECISIONS D-011).
  - [ ] Production check after the backend deploy: the reported member appears in Admin with the right plan.
- Dependencies: backend deploy; Razorpay API access for reconciliation (existing key, no new cost).
- Next step: after the backend deploy, run Admin → Payments → Check now and confirm the result with the owner.
- History:
  - 2026-12-14 REPORTED → IN_PROGRESS · PR #20 · evidence: tests above, 196 backend tests pass · limitations: backend not
    deployed; reconciliation, failure and refund states not done.
  - 2026-12-14 IN_PROGRESS (unchanged) · PR #23 · reconciliation, refunds, failures, last check · evidence: Q-010 ·
    limitations: not deployed; not run against the live Razorpay account yet.

### AP-02 — Complimentary access
- Severity: P0 · Phase: 1 · Feedback: 2
- Status: IMPLEMENTED_UNVERIFIED (2026-12-14, PR #20)
- Root cause (verified in code): the free-access picker only listed people who already had a saved chart.
- Checklist:
  - [x] Any email can be given free access before it has an account or a chart. Evidence: `test_admin_free_access_for_friends`.
  - [x] Grant and revoke are audited, with an optional end date (7, 30, 90, 365 days or none) and a reason.
        Evidence: `test_free_access_with_an_end_date_and_reason`.
  - [x] Free access is separate from billing and never creates a charge or payment record. Evidence: same test.
  - [x] Expired free access stops on its own. Evidence: same test.
  - [x] Non-admins get 403. Evidence: `test_admin_free_access_for_friends`.
  - [x] The admin function may switch the person's alerts on in AWS (PR #22). Evidence: Q-009.
  - [x] Same name, different people stay separate; an email typed with capitals or spaces finds the right account.
        Evidence: `test_free_access_goes_by_email_not_name` (PR #23, which also trims the plan key).
  - [ ] Production check after the backend deploy (end dates and reasons need the new backend; the deployed one ignores them).
- Dependencies: backend deploy.
- Next step: verify in production after the backend deploy.
- History:
  - 2026-12-14 REPORTED → IMPLEMENTED_UNVERIFIED · PR #20 · evidence: tests above · limitations: not deployed.
  - 2026-12-14 IMPLEMENTED_UNVERIFIED (unchanged) · PR #22 · admin permission to switch alerts on · evidence: Q-009.

### AP-03 — Account isolation and durable chart ownership
- Severity: P0 · Phase: 1 · Feedback: 4, 5, 28
- Status: IMPLEMENTED_UNVERIFIED (2026-12-14, PRs #20 and #24)
- Root causes (verified in code):
  - The birth form was prefilled from one device-wide browser key (`astropulse.lastBirth`) that was never cleared at
    logout, so the next person to log in on that device saw the previous person's name and birth details.
  - The phone push subscription and the pending chat job also outlived logout on that device.
  - A chart revealed from the form was only previewed, never saved, unless the person pressed "Save this chart" (free)
    or switched alerts on (paid). So new members had 0 saved charts, and every visit opened the form again.
  - Found by the browser suite (PR #24), all client-side on the same device:
    - the login box remembered the last email typed for the whole device (`astropulse.lastEmail`), so the next person
      saw the previous person's email;
    - when someone logged in from another tab over an existing session, the open tabs kept showing the previous
      person's account page, and a late plan answer for the previous account could show its "Welcome to Pro" to the
      new person (pages kept their state; the plan hook applied answers after the account changed);
    - a late "please log in again" (401) for an earlier login ended the new person's session;
    - an expired login left that person's birth details and last chart on the device, and a chart answer that arrived
      after logout saved it again (the page that asked had been left, so it never saw the logout).
- Exposure assessment: client-side only, on the same device. The server checks ownership on every chart, reading and
  chat request (`account._own_chart`, chat job owner check, admin-only routes); no server-side cross-account exposure
  was found. API responses are `Cache-Control: no-store`; the service worker only handles push and caches nothing; no
  CDN or server-side rendering caches private data. How many other devices were affected can't be known (no client
  telemetry). Whether any notification duty applies is for the owner to assess (DECISIONS D-007).
- Checklist:
  - [x] Server ownership enforced. Evidence: `test_charts_are_private_to_their_owner`.
  - [x] Form memory, open chart and chat job are stored per account and removed at logout; the old device-wide key is
        deleted on load; responses that arrive for a previous account are dropped. Evidence: browser check 2026-12-14
        (QUALITY_EVAL Q-004): no prefill from the previous person; after logout only an anonymous welcome flag remains.
  - [x] This device's push subscription is removed at logout. Code only; push is blocked in the headless test browser.
  - [x] A revealed chart is saved to the account by default (the box is off by default for extra charts and says "only
        with their permission" for someone else's chart). Evidence: `test_every_revealed_chart_is_saved_and_only_the_first_is_emailed_on_free`, Q-004.
  - [x] Login and reload open the saved chart directly, without the form and without recomputing. Evidence: Q-004 (no
        compute call on reload; the main button makes no API call).
  - [x] A full account (5 charts) still shows the chart instead of failing. Evidence: `test_a_full_account_still_shows_the_chart`.
  - [x] Saved data is never silently replaced: the same birth details reuse the saved record; edits happen only in
        My account. Evidence: `test_reregister_active_does_not_email` (existing).
  - [x] Tested: A logout then B login on the same device; refresh; a fresh device restores the saved chart.
  - [x] Automated browser suite run in CI on every change (`frontend/e2e/`, job `e2e`): A logout then B login, reverse
        order, a new device, refresh, back navigation, two tabs with a login over the other session, direct URLs,
        offline logout and reconnect, expired login, and answers that arrive after the account changed. It searches page
        text, form fields, localStorage, sessionStorage and cookies for the other person's details, and the fake API's
        log for any request or answer crossing accounts. Evidence: QUALITY_EVAL Q-011 (40 of 40 after the fixes; 11
        failures on the code before them).
  - [x] On any change of account (logout, login over another session, expiry, email change) the previous account's
        device data is removed; pages holding account data restart for the new account; late answers for an earlier
        login are dropped and can't end the current one. Decision D-017.
  - [ ] Real Android and iOS check after deploy.
- Dependencies: backend deploy (saving on reveal works with the deployed backend too).
- Next step: after the frontend deploy, the owner checks on two real phones (or a phone and a laptop) that a second
  account sees nothing of the first; then VERIFIED can be considered. D-007 (incident assessment) stays with the owner.
- History:
  - 2026-12-14 REPORTED → IMPLEMENTED_UNVERIFIED · PR #20 · evidence: tests and Q-004 · limitations: scenarios above untested; not verified on real devices.
  - 2026-12-14 IMPLEMENTED_UNVERIFIED (unchanged) · PR #24 · browser suite added; it found the four client paths above, fixed in the same PR · evidence: Q-011 · limitations: fake API (the real API's ownership checks are covered by the backend tests), Chromium only, not real devices.

### AP-04 — Recompute and cache policy
- Severity: P1 · Phase: 2 · Feedback: 5
- Status: IN_PROGRESS (2026-12-14, PR #20)
- Findings: the natal chart is computed once and stored with its engine version; opening a saved chart recomputes the
  time-sensitive parts (transits, running periods, life readings) on the server, about 0.7 s locally. The browser now
  keeps the last opened chart per account and refreshes it quietly after 30 minutes. No server cache keyed by input hash,
  engine version and time window; no counts of computations or cache hits; no job deduplication.
- Checklist:
  - [x] Reload and login show the saved chart without a compute call (client cache per account). Evidence: Q-004.
  - [ ] Server cache keyed by chart identity, input hash, settings, engine version, knowledge version and time window.
  - [ ] Invalidate after birth edits and engine changes; mark stale readings and offer a controlled refresh.
  - [ ] Instrument computation and model call counts, latency and cache hits.
  - [ ] Deduplicate concurrent jobs.
- Next step: measure current compute counts per visit, then design the server cache.
- History:
  - 2026-12-14 REPORTED → IN_PROGRESS · PR #20 · evidence: Q-004 · limitations: client-side only.

### AP-05 — Mobile-first information architecture
- Severity: P1 · Phase: 3 (owner marked "Start now" on 2026-12-15) · Feedback: 3, 11, 14, 15, 17
- Status: IN_PROGRESS (2026-12-15, PRs "Now tab" and "Reading depth")
- Findings (audit): readings are long, equally weighted cards; Sanskrit and KP terms appear in beginner views; there is no
  simple / standard / expert setting. No user research has been done.
- Done:
  - A "Now" tab opens first with short, outcome-first cards (AP-18).
  - Reading depth: Simple, Standard or Expert, chosen under the tab bar and kept on the device. Until someone chooses,
    it follows their answer to "Astrology" (AP-10) and is Simple when unknown (busy beginners first). Simple shows the
    current period card, the birth star in plain words (feedback 17), one insight and the next events without the
    technical summary; the charts, planet tables, nakshatra detail, transit table and Ashtakavarga sit behind one
    "charts and expert details" button. Standard is the earlier layout. Expert also opens the "why" of every Now theme.
  - Seven tabs fit at 375 px; below 361 px the tab bar scrolls sideways.
- Checklist:
  - [x] Simple / standard / expert preference. Evidence: Q-015.
  - [x] Advanced charts, Sanskrit and KP detail behind an expandable view in Simple. Evidence: Q-015.
  - [ ] Research of mobile patterns and user validation with beginners (not done; needs real users).
  - [ ] Career, Money, Love and Numerology tabs adapted to the depth setting.
  - [ ] Real Android and iOS browsers, 320 px, landscape, slow network, text zoom, keyboard.
  - [ ] Time to first useful insight measured.
- History:
  - 2026-12-15 REPORTED → IN_PROGRESS · PRs "Now tab", "Reading depth" · evidence: Q-012, Q-015 · limitations: no user research; other tabs unchanged.

### AP-06 — Overlap and layout stability
- Severity: P1 · Phase: 2 · Feedback: 6, 10
- Status: IN_PROGRESS (2026-12-14, PR #20)
- Root cause for the overlap (verified): the form's modal rendered inside `<main>`, and the static footer after `<main>`
  painted over it. Fixed by rendering modals on `<body>`.
- Moving text: not reproduced. Hypothesis (unconfirmed): the rotating fact card changed height every few seconds and
  the hero line wrapped. Both were changed as a precaution.
- Checklist:
  - [x] Overlap gone. Evidence: Q-003 (old build: 448 of 1,400 sample points of the form covered by footer links on an
        emulated iPhone 12 Mini; new build: 0).
  - [x] Lab layout-shift check. Evidence: Q-002 (emulated iPhone 12 Mini and Pixel 7, 20 s on a reading: 0 movements,
        CLS 0.000 on both builds). Lab proxy only.
  - [ ] Real-device check of the moving text with the owner's phone.
  - [ ] Field CLS at p75 (no real-user monitoring yet), rotation, slow network, reduced motion, hit targets.
- Next step: real-device check; add privacy-safe layout-shift telemetry if the problem persists.
- History:
  - 2026-12-14 REPORTED → IN_PROGRESS · PR #20 · evidence: Q-002, Q-003 · limitations: moving text unconfirmed.

### AP-07 — Subscription welcome and alerts
- Severity: P1 · Phase: 3 · Feedback: 7, 8
- Status: IN_PROGRESS (2026-12-14, PR #20)
- Checklist:
  - [x] One-time welcome after a verified activation (payment, renewal or free access), dismissible, listing only what
        the plan unlocks and the real alert and phone-notification status. Evidence: Q-004 (shown once, not on reload).
  - [x] Paying or receiving free access switches email alerts on for saved charts, except charts the person switched
        off. Evidence: `test_paying_switches_alerts_on_for_saved_charts`, `test_switching_alerts_off_is_respected_when_paying_later`, `test_unsubscribed_charts_stay_off_after_paying`.
  - [x] Disclosed before paying (plans card and plans page) and in the welcome; every email has a one-click stop.
  - [x] The payments and admin functions have the AWS permissions to switch alerts on (missing in PR #20, found before
        deploy, fixed in PR #22). Evidence: `tests/test_template_permissions.py` (QUALITY_EVAL Q-009).
  - [ ] In-app alerts (an alert inbox inside the site) do not exist yet; the directive's default is in-app (AP-19).
  - [ ] Quiet hours and time-zone-aware sending (the worker runs at fixed UTC times).
  - [ ] Tests for renewal, cancellation, denied permission and duplicate webhooks for the welcome itself.
- Open decision: email alerts switching on after payment is Claude's reading of feedback 8 together with AP-07
  (DECISIONS D-005). The owner may prefer asking in the welcome instead.
- History:
  - 2026-12-14 REPORTED → IN_PROGRESS · PR #20 · evidence: tests above, Q-004 · limitations: no in-app alerts or quiet hours.
  - 2026-12-14 IN_PROGRESS (unchanged) · PR #22 · missing IAM permissions for switching alerts on fixed before deploy · evidence: Q-009.

### AP-08 — Tab navigation
- Severity: P1 · Phase: 2 · Feedback: 9
- Status: IMPLEMENTED_UNVERIFIED (2026-12-14, PR #20)
- Root cause (verified): scrolling the sticky tab bar into view did nothing once the bar was stuck.
- Checklist:
  - [x] Changing tabs jumps (no animation) to the top of the new tab and focuses its panel. Evidence: Q-004 (content
        starts 11 px below the tab bar after switching from the bottom of a long tab).
  - [x] Background refreshes keep the scroll position (they don't scroll). Code only.
  - [ ] Back-navigation restoration, keyboard use, real mobile browsers.
- History:
  - 2026-12-14 REPORTED → IMPLEMENTED_UNVERIFIED · PR #20 · evidence: Q-004 · limitations: lab only.

### AP-09 — Section-level feedback
- Severity: P2 · Phase: 5 · Feedback: 12
- Status: REPORTED

### AP-10 — Minimal contextual onboarding
- Severity: P1 · Phase: 3 (owner marked "Start now" on 2026-12-15) · Feedback: 13
- Status: IMPLEMENTED_UNVERIFIED (2026-12-15, PR "Quick questions")
- Note: relationship and work answers are user-provided context, never chart-derived facts; they must not change any
  calculation.
- Built: an optional "Make this more personal" card on the Now tab with quick choices: work (employed, own business or
  self-employed, studying, looking for work, retired, other), relationships (single, in a relationship, married,
  separated or divorced, widowed, prefer not to say), astrology familiarity (new, basics, knows it well) and what
  matters now (career, money, love, health, family, learning). Every question can be skipped; "Skip for now" hides the
  card for the browser session; answers can be edited from "Based on what you told us". The server stores them with
  the chart through `PATCH /api/me/charts/{id}` (`context`, fixed choices only, owner only); until the backend deploy,
  the site keeps them on the device for the signed-in account and removes them with the rest of the account's device
  data. Effect: examples for the 10th, 7th and 11th houses follow work and relationship answers, matching themes move
  up, "knows it well" opens the reasons by default, and each tailored theme says "You told us …" separately from the
  chart facts. No gender, sexuality, relationship goal or income is asked or assumed.
- Checklist:
  - [x] Optional quick choices with skip and later editing. Evidence: Q-014.
  - [x] Stored with fixed choices only, owner only, never changes the chart. Evidence:
        `test_chart_context_is_optional_validated_and_private`.
  - [x] User-provided facts labelled apart from chart facts. Evidence: Q-014.
  - [ ] Live after the backend deploy (until then answers stay on the device).
  - [ ] Use the answers in Career, Money and Love readings and in alert emails.
  - [ ] Tests for changed and conflicting answers across devices.
- History:
  - 2026-12-15 REPORTED → IMPLEMENTED_UNVERIFIED · PR "Quick questions" · evidence: test above, Q-014 · limitations: backend not deployed; Now tab only.

### AP-11 — Practical paid value
- Severity: P1 · Phase: 3 (owner marked "Start now" on 2026-12-15) · Feedback: 15, 17, 24
- Status: IN_PROGRESS (2026-12-15, PR "Now tab")
- Done: the Now tab's themes use the layered structure the directive asks for (plain headline, plausible
  manifestations, a low-risk action, timing, an alternative, expandable reasons). Evidence: Q-012.
- Still to do: apply the same structure to the Chart, Career, Money and Love tabs; reminders and "save insight";
  research on why people pay for astrology (labelled hypotheses); a beginner test of whether the value is clear.
- History:
  - 2026-12-15 REPORTED → IN_PROGRESS · PR "Now tab" · evidence: Q-012 · limitations: Now tab only.

### AP-12 — Chart strengths and comparisons
- Severity: P2 · Phase: 5 (owner marked "Start now" on 2026-12-15) · Feedback: 16
- Status: IN_PROGRESS (2026-12-15, PR "Life-area strengths")
- Note: the directive rules out predicting card-game winners (DECISIONS D-009). Saving someone else's chart now says
  "only with their permission" (PR #20); full consent, isolation and deletion for secondary profiles are still to do.
- Built: "Your 12 life areas" card on the Chart tab (`frontend/src/lib/houseStrength.ts`, `HouseStrengths.tsx`). Each
  house gets a qualitative label (well supported, mixed, asks for more effort) from four documented traditional
  indicators (Sarvashtakavarga bindus, lord's dignity, lord's house, occupants), with every reason shown on tap and the
  method under "how this is worked out" (DECISIONS D-020). No numeric score, no ranking of the person, no ordering of
  houses by "best"; house numbers are labelled as positions.
- Checklist:
  - [x] Transparent house/domain overview with documented formula, school, inputs and limitations. Evidence: Q-016.
  - [x] Qualitative labels instead of an unsupported score. Evidence: Q-016.
  - [ ] Validation of the labels against reference charts (none yet).
  - [ ] Consent-based secondary profiles: explicit permission to store another person's data, isolation, deletion.
  - [ ] Comparison view for relationships and business partnerships with practical due diligence and uncertainty
        (numerology compatibility exists; no chart comparison yet).
  - [ ] Tests for identical inputs, missing birth time, conflicting factors and ownership.
- History:
  - 2026-12-15 REPORTED → IN_PROGRESS · PR "Life-area strengths" · evidence: Q-016 · limitations: no comparisons yet; no validation set.

### AP-13 — Remove redundant Use in form
- Severity: P2 · Phase: 5 (pulled forward) · Feedback: 18
- Status: IMPLEMENTED_UNVERIFIED (2026-12-14, PR #20)
- Checked before removal: the button only copied a saved chart's details into the form. Opening, editing (name, alert
  level, birth date and time), pausing and deleting charts remain in My account; a new chart is still added from the
  home page form.
- History:
  - 2026-12-14 REPORTED → IMPLEMENTED_UNVERIFIED · PR #20 · evidence: Q-004 (no "Use in form" buttons; account flows work) · limitations: live check pending.

### AP-14 — Admin Open navigation
- Severity: P1 · Phase: 2 · Feedback: 19
- Status: IMPLEMENTED_UNVERIFIED (2026-12-14, PR #20)
- Checklist:
  - [x] Admin "Open chart and readings" shows the chart on the home page with a read-only banner and "Back to admin";
        no Ask tab, no actions, nothing changes the customer's account. Evidence: Q-004.
  - [x] New read-only route `GET /api/admin/charts/{id}`, admin only, audited as "Admin opened a chart". Evidence:
        `test_admin_chart_preview_is_read_only_and_audited`.
  - [ ] Deep links to a specific admin preview (the preview is passed within the browser tab, not in the URL).
  - [ ] Live check after the backend deploy (until then the site falls back to a read-only preview computed from the
        chart's birth details).
- History:
  - 2026-12-14 REPORTED → IMPLEMENTED_UNVERIFIED · PR #20 · evidence: test and Q-004 · limitations: not deployed.

### AP-15 — Subscription lifecycle self-service
- Severity: P0/P1 · Phase: 1 · Feedback: 20
- Status: IN_PROGRESS (2026-12-14, PRs #20, #23)
- Findings (verified in code): payments are Razorpay one-time orders. Pro (₹151) is a 30-day pass that stacks and never
  renews by itself, so there is nothing to cancel; Plus (₹51) is one-time and permanent. A reminder email goes 3 days
  before Pro ends (`test_pro_renewal_reminder`).
- Checklist:
  - [x] My account shows the plan, the end date, that nothing renews or needs cancelling, and "Add another month".
  - [x] Plans page and welcome say the same.
  - [x] Payment recovery (PR #23): a failed attempt no longer closes the purchase, so the buyer can retry in the same
        Razorpay window; if they close it after a failure, the message gives Razorpay's reason and says that money taken
        anyway is returned automatically, usually within a few working days (it used to say "No money was taken").
  - [ ] A way to report a payment id to support (needs a contact page, below).
  - [ ] Policy pages: the site has no terms, privacy, refund or contact pages. Razorpay's website details list asks for
        About, Contact, Pricing, Terms, Privacy and Refund policy links. Owner to provide or approve the text.
  - [ ] Any move to automatic renewal changes the subscription terms and needs the owner's approval (DECISIONS D-008).
- Next step: accurate failure copy and the policy pages (text approved by the owner).
- History:
  - 2026-12-14 REPORTED → IN_PROGRESS · PR #20 · evidence: account page copy, Q-004 · limitations: policy pages and payment recovery missing.
  - 2026-12-14 IN_PROGRESS (unchanged) · PR #23 · accurate failure wording and retry · evidence: code review, build · limitations: policy pages missing.

### AP-16 — Career interpretation correctness
- Severity: P1 · Phase: 2 (audit), 4 (deeper) · Feedback: 21
- Status: REPORTED
- Plan: re-run the reported chart locally only, blind (without the occupation) first; check inputs, time zone,
  ayanamsa, houses, lordships, D10, dashas and weighting of commerce and trading indicators (for example Mercury, the
  7th and 11th houses and their lords); then contextualize separately. No real birth details or business facts go into
  the repository; regression fixtures will be anonymized and synthetic, covering many occupations, including cases that
  contradict the prediction.

### AP-17 — Numerology depth
- Severity: P1 · Phase: 4 (owner marked "Start now" on 2026-12-15) · Feedback: 22
- Status: IN_PROGRESS (2026-12-15, PR "Mulank in depth")
- Findings: numerology uses the Chaldean name table, with Mulank from the day of birth and Bhagyank from the full date
  (`frontend/src/lib/numerology.ts`, `numeroText.ts`). No source is cited for the conventions or texts yet
  (KNOWLEDGE_REGISTRY gap G-3).
- Built: "Mulank in depth" card in the Numerology tab (`frontend/src/lib/mulank.ts`). It shows the working (for example
  "26 → 2 + 6 = 8"), which birth days share the number, the convention (Indian/Chaldean school, one digit, no master
  numbers for Mulank) and that the ruling planet is numerology's convention, not a chart placement. For Mulank 1 to 9:
  essence, strengths, challenges, work, money habits, relationships, everyday habits, reflection questions, what the
  two digits of a two-digit day add, and this personal year read through the Mulank. Mulank 8 says plainly that the
  "unlucky 8" belief is not used. Strengths and challenges are free; the rest is for Plus and Pro, like the existing
  numerology detail.
- Checklist:
  - [x] Calculation and assumptions shown; convention stated; numerology kept separate from astrology, no combined
        score. Evidence: Q-013.
  - [x] Mulank 8 and every number 1 to 9 covered across strengths, challenges, work, relationships, habits, reflective
        practice and the current cycle. Evidence: Q-013.
  - [ ] Source each convention (Cheiro 1926 and named Indian practitioners, rights checked; KNOWLEDGE_REGISTRY C-10,
        C-11, gap G-3).
  - [ ] Automated tests for every day 1 to 31 and month-end dates (no frontend unit test runner yet).
  - [ ] Bhagyank and name number at the same depth.
- History:
  - 2026-12-15 REPORTED → IN_PROGRESS · PR "Mulank in depth" · evidence: Q-013 · limitations: texts not yet sourced line by line; no unit tests.

### AP-18 — Current / Today / Now first tab
- Severity: P1 · Phase: 3 (owner marked "Start now" on 2026-12-15) · Feedback: 23, 24
- Status: IMPLEMENTED_UNVERIFIED (2026-12-15, PR "Now tab")
- Note: the request for readings "so real it is scary" is handled within the directive's limits: relevant and specific,
  never surveillance claims, fear or invented events (DECISIONS D-009).
- Built: a first tab labelled "Now" (`frontend/src/components/Now.tsx`, `frontend/src/lib/now.ts`), opened by default.
  Card order follows directive section 5: what matters now, what you might notice, what you can do, when, an
  alternative reading, and "why this appears in your chart" behind a tap. Up to four themes, ranked: the current
  Antardasha (houses its lord occupies and rules, whole-sign), an event within 21 days with severity 6 or more, Sade Sati
  or else Jupiter's gochara from the Moon, and a Career / Money / Love window that is open now. Shows the update time
  and time zone, marks themes as new (sub-period began in the last 45 days), coming (dated event) or continuing, and
  says when to look again (next sub-period change or event). Computed in the browser from data the deployed API already
  sends, so it needs no backend deploy.
- Checklist:
  - [x] Outcome first, reasons expandable; date, time zone and update time shown. Evidence: Q-012.
  - [x] New versus continuing influences labelled; no daily novelty when nothing changed (themes change only with
        periods, events and transits). Code review.
  - [x] No claim that something happened; every theme carries an alternative reading. Code review of `now.ts`.
  - [ ] Label chosen after usability testing ("Now" is a placeholder until then).
  - [ ] Optional "does this fit?" confirmation (needs storage; planned with AP-09).
  - [ ] Context from AP-10 (job or business, relationship) to pick examples.
  - [ ] Tests for time-zone boundaries, missing birth time and stale data.
- History:
  - 2026-12-15 REPORTED → IMPLEMENTED_UNVERIFIED · PR "Now tab" · evidence: Q-012 · limitations: no user testing, no confirmation control, no context yet.

### AP-19 — Transit intelligence and alerts
- Severity: P1 · Phase: 3 · Feedback: 25
- Status: REPORTED
- Findings: the scanner already solves exact event times, ranks severity and boosts dasha-linked events; emails explain
  mechanics in detail. Life-impact framing, plausible manifestations, alert history in the site and preferences are the gaps.

### AP-20 — Ask Astro Pulse knowledge-first AI
- Severity: P1 · Phase: 4 (research can start now) · Feedback: initial chat request
- Status: BLOCKED (2026-12-14)
- Findings: today's chat sends engine-computed chart facts to Claude through Amazon Bedrock (PR #16, live since the
  owner's 2026-12-12 deploy). The Bedrock account returned 403 for Claude Opus 5.5 on 2026-12-12 (likely a zero quota
  for new accounts); while that holds, every live answer falls back to the engine-only reading.
  No answer quality has been measured with a real model. The owner's quality reference is identifiable as Claude Fable
  5.2, which is in the Bedrock catalogue, so it can be benchmarked once access works.
- Blockers: Bedrock model access (owner to run the access check from 2026-12-12), and owner approval of a benchmark
  budget (DECISIONS D-010).
- Next step: build the source registry and the blinded evaluation set with acceptance thresholds before choosing models.
- History:
  - 2026-12-14 REPORTED → BLOCKED · reference: Bedrock 403 (2026-12-12) · limitations: no model measured.

## IDs added outside the directive (AP-21 proposed; AP-22 approved by the owner on 2026-12-15)

### AP-21 — Daily colour guidance (proposed)
- Severity: P2 (proposed) · Feedback: 26
- Status: REPORTED
- Note: would need a sourced, documented convention (weekday rulers, transits or numerology) and must stay optional
  and non-deterministic.

### AP-22 — Planet lessons in their own voice
- Severity: P2 · Feedback: 27 · Approved by the owner on 2026-12-15 (DECISIONS D-018)
- Status: IN_PROGRESS (2026-12-15, reopened after owner feedback)
- Owner feedback (2026-12-15 13:03Z): the first version is not acceptable. Device voices sound bad; the lessons read as
  stitched facts; a deity would never say "I am sitting in your 7th house". Wanted: real voices, storytelling,
  conversational language with deep knowledge, personalised by age, background and life stage. New design (Claude Doc
  "Planet encounters: research and plan", DECISIONS D-021): five-movement spoken encounters (arrival, recognition of the
  person's life stage, the planet's own Purana story, teaching, farewell), no chart jargon in spoken text, studio AI
  voices rendered once and served as static audio, real ambient sound, captions.
- Requirement (owner, 2026-12-15): lessons written as each planet speaking directly: what to do, how to behave, what to
  improve and what to learn. Research each graha's classical character and match the tone and energy to it so it feels
  authentic. Directive section 0 still applies: no guarantees, fear or surveillance-style claims.
- Built: `frontend/src/lib/planetVoice.ts` holds nine voices grounded in BPHS ch. 3 (roles, royal ranks, gunas) and
  Phaladeepika ch. 2 (significations), our own paraphrase (KNOWLEDGE_REGISTRY S-007). Sun regal and direct, Moon gentle
  and rhythmic, Mars blunt orders, Mercury quick and playful, Jupiter a patient teacher, Venus graceful, Saturn slow and
  sparse, Rahu restless and provocative, Ketu near-silent. Each has an introduction, "what I ask of you", "how to carry
  yourself", "where to grow", one core lesson and an optional traditional practice. Chart lines restate only computed
  placements: house, dignity (strong or debilitated), retrograde, combust. The Now tab shows the current Mahadasha and
  Antardasha lords (and Saturn during Sade Sati) speaking, and any of the nine on request; "why this voice" shows the
  classical basis, tone and chart facts, labelled as traditional symbolism.
- Checklist:
  - [x] Nine voices with distinct tone; text reviewed for guarantees, fear and claims about the reader. Evidence: Q-012.
  - [x] Chart lines grounded in computed placements only. Code review.
  - [x] Read aloud (owner request 2026-12-15): "Listen" on each planet card uses the device's own speech voice
        (Web Speech API, free, nothing sent anywhere), with pace, pitch and pauses set per planet and an optional quiet
        ambient tone per planet (Web Audio). Evidence: Q-017. Voice quality depends on the phone; not yet heard on a real
        device.
  - [x] Encounter scripts for all nine planets in the new form, per age band and life area, myths cited, English.
        `frontend/src/lib/encounter.ts` (engine), `frontend/src/lib/encounters/en.ts` (scripts),
        `frontend/src/components/Encounter.tsx` (shown one movement at a time on the Now tab). Evidence: Q-018.
        Device read-aloud (Q-017) removed.
  - [x] Owner feedback 2026-12-15 14:04Z: less about the planet's own life, more about the user's life, in the planet's
        own commanding energy, dynamic per user (dasha timing, past periods, age, life phase). Voices paused by the owner.
        Rewritten: each planet speaks in second person from its own voice kit; the engine adds the person's own period
        timeline (ages, the period before, the stretch inside it, the next stretch), Sade Sati phase, the planet's own
        move in the next 75 days, strength at birth, life area, life stage, and work and relationship answers. Myths
        removed from the spoken text. Evidence: Q-019.
  - [x] Owner feedback 2026-12-15 14:39Z: drop the parts, titles and Continue button; one full speech like a sage's
        talk that appears as you scroll; more personal. Done: one continuous speech (`Encounter.speech`) opening with
        the person's first name, each planet's core teaching (`wisdom`) and spoken links between thoughts (`bridge`);
        paragraphs rise into view on scroll (shown at once with reduced motion). Evidence: Q-020.
  - [ ] Owner's tone check on the rewrite, then Hindi (owner chose English and Hindi, 2026-12-15).
  - [ ] Studio voice chosen by the owner after a listening test; audio rendered once and played with captions.
  - [ ] Owner listens on their phone and accepts.
  - [ ] Human review of the voices by someone versed in Jyotish (KNOWLEDGE_REGISTRY gap G-7).
  - [ ] Reader feedback on whether the voices feel authentic and useful (AP-09).
- History:
  - 2026-12-15 REPORTED → IMPLEMENTED_UNVERIFIED · PR "Now tab" · evidence: Q-012 · limitations: no expert or reader review.
  - 2026-12-15 IMPLEMENTED_UNVERIFIED → IN_PROGRESS · owner rejected tone and device voice · redesign in D-021.
