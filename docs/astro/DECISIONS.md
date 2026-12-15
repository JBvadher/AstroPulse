# Astro Pulse decision log

Dated architecture and product decisions, with rationale, alternatives and approval. Owner-requested scope changes go
here. Never weaken a directive acceptance criterion without an owner-approved entry.

**Approval words:** APPROVED (the product owner decided or asked for it), PROPOSED (Claude's reading or
recommendation, in effect until the owner says otherwise; reversible), OWNER DECISION NEEDED (not acted on, or only
the safe reversible part), DIRECTIVE (settled by `ASTRO_PULSE_MASTER_DIRECTIVE.md`).

Entries D-001 to D-003 were recorded on 2026-12-14 from the project history.

---

## D-001 · 2026-12-11 · Stack · APPROVED
AWS SAM in ap-south-1: Python 3.12 Lambdas behind an HTTP API, DynamoDB (users, alerts and plans, logs), SES for email,
EventBridge for the transit scan; frontend on GitHub Pages (Vite, React, TypeScript). Swiss Ephemeris through
`pyswisseph` for positions. Reference: PR #1. Licensing of the ephemeris is open: see D-012.

## D-002 · 2026-12-12 · Plans and prices · APPROVED
Plus ₹51 one time; Pro ₹151 as a 30-day pass with no automatic renewal (Razorpay orders, not Razorpay subscriptions);
a Deep answer ₹99 each for Pro members. Free access (complimentary) for friends and family, given by the admin.
References: PRs #12, #13, #14. See D-008 for renewals.

## D-003 · 2026-12-12 · Chat runs Claude on Amazon Bedrock in the owner's AWS account · APPROVED
The owner asked for Claude through AWS rather than a separate API key. Standard answers on Claude Opus 5.5, Deep
answers on Claude Fable 5.2. Reference: PR #16. Status: the account returned 403 for Opus 5.5 on 2026-12-12 (likely a
zero quota for new accounts). Superseded in direction by D-004 and AP-20 (knowledge-first, benchmark before choosing
models); kept until a benchmark result replaces it. An unfinished experiment with Claude Haiku 5.5 for conversation is
on branch `wip/flow-chat` and must not be merged before the AP-20 benchmark.

## D-004 · 2026-12-14 · Master directive adopted · APPROVED
The owner supplied `ASTRO_PULSE_MASTER_DIRECTIVE.md` and asked that it govern all future work, with this ledger,
handoff, decision log, knowledge registry and quality log. It is copied unchanged at the repository root
(sha256 `b5dd9ab47b9b64e60fae184b96b5d7073b4138961d4b3310e4907b5ab49ad2d6`). Changes to it need the owner.

## D-005 · 2026-12-14 · Email alerts switch on after payment · PROPOSED
- Context: feedback 8 asks to switch alerts on automatically when someone subscribes. AP-07 asks for in-app alerts on by
  default with disclosure and opt-out, and the required consent for email and push.
- Decision: paying (or receiving free access) switches **email** alerts on for saved charts, except charts the person
  switched off. Phone push stays opt-in through the browser's permission. Disclosed before paying (plans card and plans
  page), in the welcome, and every email has a one-click stop. The site has no in-app alert inbox yet, so email is the
  only alert channel that exists.
- Rationale: alerts are the service being bought; the email address is the verified login address; opt-outs are kept.
  This was already the behaviour for charts saved by paying members before this change.
- Alternative: ask in the welcome ("Switch alerts on?") and keep them off until the person agrees.
- Reference: PR #20. Owner may override; the change is reversible.

## D-006 · 2026-12-14 · A revealed chart is saved to the account by default · PROPOSED
- Context: AP-03 (persist canonical birth inputs server-side, open the blueprint directly) and feedback 4, 5, 28.
- Decision: the form's "Save to my account" box is ticked by default for the account's first chart and unticked for
  extra charts, with "(for someone else's chart, only with their permission)". A full account still shows the chart.
- Alternative: always preview and ask afterwards (the old behaviour that left new members with 0 saved charts).
- Reference: PR #20.

## D-007 · 2026-12-14 · Cross-account prefill: exposure and notification · OWNER DECISION NEEDED
- Finding: on a shared device the form showed the previous user's name and birth details (AP-03). Client-side only;
  no server-side exposure found. Contained in PR #20.
- The directive asks to follow applicable incident obligations. Whether this counts as a notifiable personal data
  breach (for example under India's Digital Personal Data Protection rules) is a legal question for the owner, ideally
  with advice; Claude can't make that call. The known case was on the owner's own laptop.

## D-008 · 2026-12-14 · Pro stays a one-time 30-day pass · APPROVED (existing terms)
Nothing renews automatically, so there is nothing to cancel; access lasts until the paid-through date; extra months
stack. Moving to automatic renewal (Razorpay subscriptions, card or UPI mandates) is a significant change to
subscription terms and needs the owner's approval first (directive section 2). Reference: AP-15.

## D-009 · 2026-12-14 · Requests the directive already settles · DIRECTIVE
- "So real that he should be scared", "stalking-level" detail (feedback 23): delivered as specific, relevant and
  well-reasoned readings within AP-18 and section 0: no surveillance claims, invented events or fear.
- "If we play cards now, who will win?" (feedback 16): not offered. AP-12 rules out predicting card-game winners or
  encouraging betting; comparisons stay reflective.
- "All the knowledge on the internet", "Fable-like answers but free" (chat request): AP-20 rules out promising all
  internet knowledge, zero operating cost or parity with a named model. The quality reference is identifiable as Claude
  Fable 5.2 and will be benchmarked (D-010); cheaper models and open-weight models are candidates, chosen only by the
  blinded evaluation in QUALITY_EVAL.

## D-010 · 2026-12-14 · Budget for the AP-20 model benchmark · OWNER DECISION NEEDED
Running the blinded evaluation set against Claude Fable 5.2 (the reference), Claude Sonnet 5.5, Claude Haiku 5.5 and any
open-weight candidates costs real money on Bedrock or other hosts. Before any run, Claude will give the owner a cost
estimate from the actual set size; nothing runs without approval. Also blocked on Bedrock model access (D-003).

## D-011 · 2026-12-14 · Account identity · OWNER DECISION NEEDED (low urgency)
Plans, charts and payments are keyed by the verified, lowercased login email; an email change moves everything. The
directive asks for stable internal user IDs rather than names or unverified emails. Verified emails meet the "not
unverified" part; adding an internal account ID would make email changes and reconciliation sturdier. Recommended in
the AP-01 reconciliation work, with a non-destructive migration.

## D-012 · 2026-12-14 · Swiss Ephemeris licence · OWNER DECISION NEEDED
Astrodienst offers the Swiss Ephemeris under the GNU AGPL or the Swiss Ephemeris Professional License, and asks for the
choice before a public service using it goes live. AGPL means placing the whole project under the AGPL or a compatible
licence (the code is already public, but the repository has no licence file). The professional licence is paid (listed
at CHF 700 for 6 years on astro.com when checked on 2026-12-14). The site is already live, so this is overdue. Source:
https://www.astro.com/swisseph/swephinfo_e.htm
- 2026-12-14: the owner chose "Decide later" on the decision card. Nothing changes until they decide.

## D-013 · 2026-12-14 · Feedback 26 to 28 and proposed IDs · OWNER DECISION NEEDED
The directive maps feedback 1 to 25. Claude mapped the rest: 28 (a new member's chart wasn't saved) to AP-03 and AP-01,
and proposed AP-21 (daily colour guidance, feedback 26) and AP-22 (planet lessons in their own voice, feedback 27) as
P2. Both proposals stay REPORTED until the owner approves them. Update 2026-12-15: AP-22 approved (D-018); AP-21 and
the mapping of 28 still wait.

## D-014 · 2026-12-14 · Admin chart view · PROPOSED
The admin sees a customer's chart through a read-only, audited server route shown on the home page with a banner; no
impersonation, no session switch, no billing identity change (AP-14). Reference: PR #20.

## D-015 · 2026-12-14 · Refunds are shown, not acted on automatically · PROPOSED
The payment check records a refund on the payment and tags it in Admin, but does not take Pro or Plus away by itself:
a refund may be partial, a goodwill gesture, or a dispute. The owner decides case by case (free access can be removed in
Admin; a Pro pass simply runs out). Alternative: end access automatically on a full refund. Reference: PR #23, AP-01.

## D-016 · 2026-12-14 · The nightly payment check applies missed payments · PROPOSED
Once a night (03:00 IST) and on demand, captured Razorpay payments that were never applied are applied with exactly the
webhook's rules: the order must be paid in full and carry the buyer's email and plan. Nothing is charged; there is no
new paid service (EventBridge Scheduler is already used by the transit scan). Reference: PR #23, AP-01.

## D-017 · 2026-12-14 · Device data when the account changes · PROPOSED
When the account signed in on a device changes (logout, someone logging in over the session, an expired login, an email
change), the previous account's remembered form details, last chart and pending question are removed from that device.
The login box keeps the typed email only in that tab, for 15 minutes, until the login succeeds. The cost: after a
login expires (30 days), the person types their email again and their chart loads from the server once instead of at
once. Alternative: keep each account's data on the device, partitioned, until that person logs out. Reference: PR #24,
AP-03.

## D-018 · 2026-12-15 · Planet lessons approved; "Start now" order · APPROVED
On 2026-12-15 the owner asked for lessons in each planet's own voice (feedback 27), with researched classical
characteristics and matching tone, which approves AP-22 (D-013 is answered for AP-22; AP-21 and item 28's mapping still
wait). The same day the owner marked AP-05, AP-10, AP-11, AP-12, AP-17 and AP-18 "Start now" in the recheck document,
ahead of the directive's phase order (phase 2 items and AP-20 are not finished). This is an owner-requested order
change, not a conflict: P0 work keeps priority whenever it comes up, and AP-12's consent rules are unchanged. Built in
the browser where possible so it goes live without waiting for a backend deploy. The Now tab and planet lessons are free
for everyone: the owner chose "Keep both free" on 2026-12-15. Reference: PR "Now tab".

## D-019 · 2026-12-15 · Where the quick answers live · PROPOSED
The AP-10 answers belong to a chart (a person may keep charts for family members), are stored on the chart record from
fixed choices only, and are never sent to model providers or shown in alert emails yet. Before the backend deploy they
stay on the device for the signed-in account, cleared with the account's other device data (D-017). Alternative: store
them per account rather than per chart. Reference: PR "Quick questions", AP-10.

## D-020 · 2026-12-15 · How life-area strength is shown · PROPOSED
AP-12 asks for transparent traditional indicators, not a destiny ranking, and qualitative labels where scoring is
unsupported. Each house is labelled from four Parashari indicators counted whole-sign from the Lagna: Sarvashtakavarga
bindus (30 or more supports, under 25 challenges; the transit tables already use these thresholds), the lord's dignity,
the lord's house (angles and trines support; 6, 8 and 12 challenge unless the house is itself 6, 8 or 12), and occupants
(natural benefics support; natural malefics challenge except in the upachaya houses 3, 6, 10 and 11). Net two or more
either way gives "well supported" or "asks for more effort", otherwise "mixed". No number is shown as a score.
Alternatives: Shadbala-based bhava bala (heavier, needs validation), or SAV alone (simpler but one-dimensional).
Reference: PR "Life-area strengths".

## D-021 · 2026-12-15 · Planet lessons become spoken encounters · PROPOSED
The owner rejected the first AP-22 version on 2026-12-15 (device voices sound bad; lessons read as stitched facts; a
deity would not recite house placements). Proposed design, shared as the Claude Doc "Planet encounters: research and
plan": each planet visit is a two to three minute encounter in five movements (arrival, recognition of the person's life
stage and current chapter in plain words, the planet's own Purana story told as memory with variants labelled, teaching,
farewell with one question and one practice). Personalised by age band (under 25, 25 to 39, 40 to 59, 60 and above),
AP-10 context, the planet's role (period, sub-period, Sade Sati, chosen) and one of six life areas. No houses, signs or
degrees in spoken text; the technical reasons stay in "why this planet". Audio from a studio AI voice rendered once by
the owner (key typed in Terminal, never committed) and served as static files with captions; no per-listen cost.
Recommended service: ElevenLabs, alternative Sarvam; a new paid service needs the owner's yes after a listening test.
Open: language (card posted, English and Hindi recommended), casting, and whether full encounters stay free (D-018 says
lessons are free). Alternatives: Amazon Polly Generative (three en-IN voices, planets would sound alike), Google Chirp 3
HD, device speech (rejected). Reference: AP-22.
