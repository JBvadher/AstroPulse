# Session handoff

Read with `ASTRO_PULSE_MASTER_DIRECTIVE.md` and `REQUIREMENTS_LEDGER.md`. Check this note against the repository
before trusting it.

## Current state (2026-12-15)

- `main` after PRs #26 to #30 (this session). On 2026-12-15 the owner marked AP-05, AP-10, AP-11, AP-12, AP-17 and
  AP-18 "Start now" in the recheck document and approved AP-22 (planet lessons in their own voice); see D-018.
- Backend: still the owner's 2026-12-12 deploy (PRs up to #18). Waiting for the next `sam deploy`: PRs #20, #22, #23
  and the AP-10 server part of PR #28 (`context` on `PATCH /api/me/charts/{id}`). The frontend works with the deployed
  backend: AP-10 answers stay on the device until then.
- Other branches: `wip/flow-chat` (do not merge before the AP-20 benchmark; D-003, D-010).

## Done this session (2026-12-15)

- PR #26: Now tab first (AP-18, AP-11 structure) and nine planet voices (AP-22), `frontend/src/lib/now.ts`,
  `planetVoice.ts`, `components/Now.tsx`. Sources recorded as KNOWLEDGE_REGISTRY S-007.
- PR #27: Mulank in depth (AP-17), `frontend/src/lib/mulank.ts`.
- PR #28: quick optional questions (AP-10), `frontend/src/lib/context.ts`, backend `account.clean_context` with
  `test_chart_context_is_optional_validated_and_private`.
- PR #29: Simple / Standard / Expert reading depth (AP-05), `frontend/src/lib/depth.ts`.
- PR #30: life-area strengths (AP-12), `frontend/src/lib/houseStrength.ts`, `components/HouseStrengths.tsx` (D-020).
- PR #32: read-aloud with device speech (AP-22). The owner rejected it and the lesson style the same day; AP-22 is back to
  IN_PROGRESS. Redesign as spoken encounters (D-021), plan and two sample scripts (Surya, Shani) in the Claude Doc
  "Planet encounters: research and plan". Waiting for the owner's reaction to the samples and the language choice.

## Tests actually run

`python -m pytest` (all pass), `cfn-lint template.yaml` (clean), `npm run build`, `npm run e2e` (40 of 40),
`npm test` (encounter rules), `python scripts/check_ledger.py`; lab browser checks on an emulated iPhone 12 Mini with the made-up fixtures
(QUALITY_EVAL Q-012 to Q-016). CI green on each PR before merge.

## Waiting on the owner

1. Backend deploy (`sam deploy`, same parameters as last time), then: check Admin → Subscribers and Admin → Payments →
   Check now; try the moving-text page on the phone; two-device isolation check.
2. Decisions: D-005, D-007, D-010, D-011, D-013 (AP-21 colours and the mapping of item 28; AP-22 is approved),
   D-014 to D-017, D-019, D-020, whether Now and planet lessons stay free or move to Plus/Pro, and whether ₹99 Deep
   answers are open without Pro. D-012 deferred by the owner.
3. Razorpay: webhook, automatic capture, policy pages (AP-15; draft for approval), website verification form.
4. Bedrock: model access check output and a quota request (AP-20).

## Next actions (in order)

0. AP-22 encounters (owner priority): rewritten after the owner's second feedback as the planets speaking about the
   user's own life and timeline (PR "Planet voices about your life"); voices paused by the owner. Before that,
   English scripts, engine, tests (`npm test`) and the encounter card were built (PR "Planet encounters"). Next: owner's tone check, Hindi scripts (`encounters/hi.ts` + a language switch), the
   listening test, a render script that turns every segment into audio on the owner's Mac (key in Terminal only), and
   audio playback with captions and ambient sound. Cost answer given: no monthly cost, one-time recording about $22.
1. AP-15 policy pages, drafted for the owner's approval (P0/P1).
2. AP-11 and AP-05 on the Career, Money, Love and Numerology tabs (layered cards, depth-aware), and AP-10 answers used
   there and in alert emails (backend, needs a deploy).
3. AP-12 consent-based secondary profiles and chart comparison; AP-17 sources for numerology (G-3) and a frontend unit
   test runner for the text rules and Mulank days.
4. Phase 2 leftovers: AP-16 blind career audit (local only), AP-04 measurement and server cache, AP-06 real device.
5. AP-19 life-first alerts, AP-07 in-app alerts, then AP-20 once the benchmark budget and Bedrock access exist.

## Privacy reminders for the next session

- The repository is public. The customer behind feedback 1 to 28 must never appear in code, fixtures, docs or commits:
  no name, email, birth details or business details. Use synthetic people.
- Secrets and private deploy values are typed by the owner into the deploy command, never pasted into chat or files.
