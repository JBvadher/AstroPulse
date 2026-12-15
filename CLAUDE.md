# Astro Pulse: read this first

## Every session, before any work

1. Read `ASTRO_PULSE_MASTER_DIRECTIVE.md` completely. It holds the owner's permanent requirements (AP-01 to AP-20). It
   describes what the product must become; it is not proof of what is built.
2. Read `docs/astro/REQUIREMENTS_LEDGER.md` (status and evidence for every AP ID) and
   `docs/astro/SESSION_HANDOFF.md` (where the last session stopped).
3. Check `git status`, the current branch and the relevant code. Trust the code over these notes when they differ, and
   fix the notes.
4. Name the AP IDs the task touches and pick a bounded task. P0 items (security, account isolation, payments and
   entitlements, data loss) come before features.

Before context compaction, a handoff or the end of a session: update the ledger and the handoff with what changed, the
commands actually run and their results, and what is left. Record decisions in `docs/astro/DECISIONS.md`. If two
instructions conflict, stop that piece of work and record the conflict there; never choose silently.

## Rules for every change

- **This repository is public.** Never commit email addresses, names, birth details or payment ids of real people,
  secrets, keys or passwords. Tests and fixtures use synthetic people only (for example `asha@example.com`).
- Private values are SAM deploy parameters (`SenderEmail`, `AdminEmails`, `ReviewerEmail`, Razorpay and API secrets).
  Never hardcode them.
- Status words and evidence rules are in directive section 7. Never mark an AP ID `VERIFIED` without acceptance evidence
  or `RELEASED` without deployment evidence.
- The backend tests run on moto, which does not enforce IAM. When a handler starts touching another table or index,
  add the permission to `backend/template.yaml` and a row to `REQUIRED` in `backend/tests/test_template_permissions.py`.
- P0 fixes need regression tests. Astrology text must follow directive section 0: no invented observations,
  surveillance claims, guarantees or fear.
- Checks to run: `cd backend && python -m pytest && cfn-lint template.yaml`, `cd frontend && npm run build && npm test`,
  `cd frontend && npm run e2e` (browser test for account isolation; needs Python with `backend/src/requirements.txt`
  and Playwright's Chromium) and `python scripts/check_ledger.py` from the repository root. CI runs all four. Any
  change to sessions, login, logout or what the browser stores must keep `npm run e2e` passing.

## How it ships

- Frontend (`frontend/`, Vite + React + TypeScript) deploys to GitHub Pages on every merge to `main`.
- Backend (`backend/`, Python 3.12 Lambdas, SAM `template.yaml`, DynamoDB, SES, Razorpay) is deployed by the owner from
  their machine with `sam deploy`. A merged backend change is not live until then, so frontend changes must keep
  working with the backend that is currently deployed.
- More detail on the architecture and API is in `README.md`.
