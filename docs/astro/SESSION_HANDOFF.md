# Session handoff

Read with `ASTRO_PULSE_MASTER_DIRECTIVE.md` and `REQUIREMENTS_LEDGER.md`. Check this note against the repository
before trusting it.

## Current state (2026-12-14)

- `main` after PR #24: PRs #20 to #24 merged (account fixes, durable files and CI ledger check, AWS permissions, payment
  check against Razorpay, account isolation browser suite with its fixes).
- Other branches: `wip/flow-chat` holds an unfinished experiment (Claude Haiku 5.5 for chat conversation). Do not merge
  it before the AP-20 benchmark (DECISIONS D-003, D-010). `fix/accounts-p0` was merged as PR #20.
- Backend: the owner's last deploy (2026-12-12) included PRs up to #18. Checked on 2026-12-14 at 19:51 UTC: the live
  API sends the `X-Content-Type-Options: nosniff` header added in PR #17, and `GET /api/pay/reconcile` (PR #23) returns
  404; PR #19 changed only the frontend. Until the next `sam deploy`, the live API lacks the account fixes (PR #20:
  people list, free-access end dates, saving rules, alerts on after paying, admin preview route), PR #22 (permissions
  the payments and admin functions need to switch alerts on) and PR #23 (payment check against Razorpay). The Bedrock
  chat (PR #16) is live; while the 403 from 2026-12-12 holds, its answers fall back to the engine-only reading. The
  frontend is deployed by GitHub Pages and falls back safely.

## Done this session

- Read the directive; audited accounts, payments, saved charts, caching and admin against AP-01 to AP-20.
- PR #20: AP-01 (everyone listed, plan and payment state), AP-02 (free access with end date and reason), AP-03
  (per-account browser memory, cleared at logout; charts saved on reveal; login opens the saved chart), AP-04 (no
  recompute on reload), AP-06 (form overlap fixed; moving text not reproduced), AP-07 (welcome, alerts on after paying
  with disclosure, opt-outs kept), AP-08 (tab scroll and focus), AP-13 (Use in form removed), AP-14 (audited read-only
  admin preview), AP-15 (Pro explained as a pass, Add another month).
- PR #22: AWS permissions that PR #20 needed but lacked (payments and admin switching alerts on), found by reading the
  template before deploy, with a static permissions test.
- Durable files created (this folder, `CLAUDE.md`, the directive copy, `scripts/check_ledger.py`, CI step).
- PR #23: AP-01 payment check against Razorpay (Admin → Payments, nightly at 03:00 IST) and AP-15 accurate wording when
  a payment fails, with retry in the same Razorpay window.
- PR #24: AP-03 browser suite (`frontend/e2e/`, CI job `e2e`) covering every scenario the directive lists. It found four
  more client-side paths (login box remembered the last email for the whole device; other tabs kept the previous
  person's account page and Pro welcome; a late 401 logged the next person out; expired logins and late answers left
  details on the device), all fixed in the same PR (D-017).

## Tests actually run

See QUALITY_EVAL Q-001 to Q-004 and Q-009 to Q-011: 201 backend tests pass, `cfn-lint` clean, frontend builds,
question-engine evaluation 0 problems, browser checks of the account flows, overlap measured before and after, layout
shift measured (lab), account isolation browser suite 40 of 40.

## Waiting on the owner

1. Backend deploy (`sam deploy`, same parameters as last time), then: check that the member from feedback 1 appears in
   Admin with the right plan; try the moving-text page on the phone where it was seen.
2. Decisions: D-005 (email alerts on after paying), D-007 (incident notification assessment), D-010 (benchmark budget),
   D-013 (feedback 26 to 28 and proposed AP-21, AP-22), D-015 (refunds don't end access automatically), D-016 (the
   nightly check applies missed payments), D-017 (device data removed when the account changes). D-012 (Swiss
   Ephemeris licence) was deferred by the owner on 2026-12-14.
3. Razorpay: confirm automatic capture is on; say whether Razorpay-hosted policy pages are in use or provide or approve
   terms, privacy, refund and contact pages (AP-15).
4. Bedrock: run the model access check sent on 2026-12-12 and share the output (AP-20).

## Next actions (in order)

1. Phase 1 remainder: AP-15 policy pages once the owner provides or approves the text. After the deploy: run Admin →
   Payments → Check now, and verify AP-01, AP-02, AP-03 and AP-14 live (AP-03 on two real devices).
2. Phase 2: AP-16 blind career audit of the reported chart, run locally only, never committed; then anonymized,
   synthetic regression fixtures across occupations. AP-04 measurement of compute counts per visit. AP-06 real-device
   check. Start the source registry work (KNOWLEDGE_REGISTRY gaps G-1 to G-7).
3. Phases 3 to 5 as in the ledger's phase plan.

## Privacy reminders for the next session

- The repository is public. The customer behind feedback 1 to 28 must never appear in code, fixtures, docs or commits:
  no name, email, birth details or business details. Use synthetic people.
- Secrets and private deploy values are typed by the owner into the deploy command, never pasted into chat or files.
