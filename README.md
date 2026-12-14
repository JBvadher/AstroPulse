# Astro Pulse

Astro Pulse tracks live **sidereal (Vedic) planetary transits** against a person's exact birth chart and emails them **before** every astrologically significant event, with a report written for their chart.

* **Natal Blueprint**: D1 / D9 / D10, Nakshatra and pada, dignity, Vargottama, Pushkara Navamsa, combustion, Neechabhanga, functional nature for the Lagna (Yogakaraka, Functional Benefic or Malefic, Maraka, Badhaka), full Ashtakavarga (BAV, SAV, prastara and Kakshya), and a Vimshottari MD/AD/PD tree.
* **Transit scanner**: solves for the **exact time** of each event (it doesn't just sample "now"), so short events between runs are not missed.
* **Email**: one digest per run per person, deduplicated, HTML and plain text, with RFC 8058 one-click unsubscribe. An LLM (Claude) can write a deeper report; this is optional and switched on by config.

```
frontend/  (GitHub Pages, Vite + React + TS)  ──POST /api/register-chart──▶  API Gateway (HTTP API, ap-south-1)
                                                                          │
                     EventBridge Scheduler (00/06/12/18 UTC) ──▶ TransitWorker Lambda
                                                                          │
                                   DynamoDB (Users, Alerts) ◀──┴──▶ Amazon SES (+ optional Claude)
```

## What gets detected

| Family | Details | Base severity (1–10) |
|---|---|---|
| Sign ingress | All of Sun to Ketu (the Moon is excluded as too fast), including retrograde re-entries. Includes house from Lagna and from the Moon, SAV, the planet's BAV, Kakshya bindu and gochara from the Moon | Jupiter, Saturn, Rahu, Ketu 7 · Mars 4 · others 3 |
| **Sade Sati / Ashtama / Kantaka Shani** | Saturn entering the 12th, 1st or 2nd from the Moon (all three phases plus the end), the 8th, or the 4th | 6–8 |
| Nakshatra ingress | Slow movers into any nakshatra; any planet into your **Janma Nakshatra** | 5 (+2 for Janma) |
| Gandanta | Entering the water–fire junctions (Revati–Ashwini, Ashlesha–Magha, Jyeshtha–Mula) | 3–5 |
| Stations | Mercury, Venus, Mars, Jupiter and Saturn turning retrograde or direct, alerted **48 h ahead**, with "stalls on natal X" when within 3° | 5–8 |
| Exact contacts | Conjunctions (≤1°30′ orb window), oppositions, **Saturn, Jupiter and nodal returns**, the nodal half-return, and Parashari special aspects (Saturn 3/7/10, Jupiter 5/7/9, Mars 4/7/8, Rahu 5/7/9, ≤2°) on all natal planets and the Lagna. Triple passes from retrograde motion are separate alerts | 3–8 |
| Eclipses | Every solar and lunar eclipse (type, degree, house). Severity rises when within 5° of a natal point or the Lagna–7th axis | 5–8 |
| Lunations | Amavasya or Purnima within 5° of a natal point | 4–5 |
| Combustion | Mars, Mercury, Jupiter, Venus and Saturn entering or leaving Asta (classical orbs, with retrograde orbs for Mercury and Venus) | 3–5 |
| Graha Yuddha | Two of Mars, Mercury, Jupiter, Venus and Saturn conjunct within 1° (winner by northern latitude) | 4 |
| Kakshya | Saturn and Jupiter entering a 3°45′ Kakshya, with or without a bindu | 3–4 |
| Dasha changes | MD (alert 14 days ahead), AD (7 days), PD | 9 / 7 / 3 |
| **Dasha–transit sync** | Any event that involves the running MD or AD lord, or activates a house it rules, is boosted by +1 to +3 and explained in the report | boost |

Emails go out for events at or above `MinSeverity` (default **5**). For a typical chart that is about 1–2 emails a week, with the important events batched together.

### Analysis written for every event

Each alert (and each upcoming event on the website, under "Full analysis") explains the event against your own chart: the mechanics (lordships, dignity, Ashtakavarga SAV/BAV and Kakshya, Dasha synchronisation), how it shows up in each area of life, and a begins / peak / settles timeline. On top of that it runs the classical transit checks:

- Gochara from the natal Moon with **Vedha** (obstruction) and **Vipareeta Vedha**, including the Sun–Saturn and Moon–Mercury exceptions
- **Tara Bala** of the transit nakshatra from your Janma nakshatra
- **Murti Nirnaya** (gold / silver / copper / iron) for sign ingresses
- the planet's **graha drishti** onto your houses and natal planets
- **double transit** of Jupiter and Saturn onto the activated house, from Lagna and Moon
- **Dasha linkage** to the running Maha, Antar and Pratyantar lords
- the planet's natal promise and the **dispositor** chain
- a primer on the event type and how long the planet stays

## Accuracy and reference tests

`backend/tests` checks the engine against published values: Lahiri ayanamsa at J2000; the 2025 Saturn→Pisces, Jupiter→Gemini, Jupiter→Cancer, Jupiter retrograde back into Gemini, and Rahu/Ketu ingress dates; Mercury, Venus, Jupiter and Saturn stations; the 2024–2026 solar and lunar eclipses (type and time of maximum); lunations; and published charts (Indira Gandhi: Cancer Lagna, Moon in Uttara Ashadha; Vivekananda's 1863 chart, which tests historical Kolkata time offsets). It also checks classical rules: navamsa and dasamsa mapping, nakshatra boundaries, Ashtakavarga totals (each BAV total and **SAV = 337**) over 200 random charts, Vimshottari balance and span, functional-nature cases, DST ambiguity, and that every reported contact is exact to within 0.01°.

The Swiss Ephemeris data files (`sepl_18`, `semo_18`, `seas_18`, covering 1800–2399) are bundled in `backend/src/ephe`, so Lambda never falls back to a missing ephemeris path.

**Conventions (configurable):** Lahiri ayanamsa; **mean** lunar node by default (`ASTROPULSE_NODE_TYPE=true` switches to the true node). Mean matches the Rahu/Ketu dates that Indian panchangs publish, and it does not wobble across boundaries. Whole-sign houses, plus Sripati bhava chalit. Vimshottari year = 365.25 days.

## Repository layout

```
backend/
  template.yaml          SAM: HTTP API, 6 Lambdas, 2 DynamoDB tables, EventBridge schedule, SES/IAM
  src/engine/            jyotish_core.py, transit_scanner.py, synthesizer.py, mailer.py, ephemeris.py, constants.py
  src/handlers/          register_chart.py (register, preview, sky), transit_worker.py, unsubscribe.py (unsubscribe + confirm)
  src/ephe/              Swiss Ephemeris data files
  tests/                 pytest suite (engine reference values + API/worker end-to-end with moto)
  dev_server.py          local API (preview + sky) with no AWS needed
frontend/                Vite + React + TypeScript SPA: chart form, #/login, #/account, #/admin
.github/workflows/       ci.yml, deploy-pages.yml, deploy-aws.yml (manual)
```

### API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/register-chart` | `{name, email, date: "YYYY-MM-DD", time: "HH:MM[:SS]", place, latitude?, longitude?, timezone?, ayanamsa?}`. Computes the chart, stores it as **pending**, and emails the welcome dossier with a confirm link. Returns the blueprint, live transits and the next 45 days of events |
| POST | `/api/preview-chart` | Same computation; nothing is stored or emailed |
| GET | `/api/sky` | Current sidereal positions |
| GET | `/api/confirm?u=&t=` | Double opt-in. Alerts start only after confirmation, which protects your SES reputation |
| GET or POST | `/api/unsubscribe?u=&t=` | GET shows a confirmation page, so link scanners can't unsubscribe people. POST (form button or RFC 8058 one-click) unsubscribes |

#### Accounts (passwordless) and admin

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/start` | `{email}` emails a 6-digit code (valid 10 minutes, 5 tries) |
| POST | `/api/auth/verify` | `{email, code}` returns `{token, email, is_admin}`. Send the token as `Authorization: Bearer …`. Sessions last 30 days (sliding) and are stored hashed |
| POST | `/api/auth/logout` | Revokes the session |
| GET | `/api/me` | Signed-in email and saved charts |
| GET, PATCH, DELETE | `/api/me/charts/{id}` | Open, edit (name, alert threshold, pause/resume, birth date/time) or delete a chart |
| POST | `/api/me/email/start`, `/api/me/email/verify` | Change the receiving email after proving the new address with a code; every chart moves to it |
| GET | `/api/admin/overview`, `/subscribers`, `/subscribers/{id}`, `/emails`, `/email`, `/audit`, `/runs` | Admin panel data (session email must be in `AdminEmails`) |
| POST | `/api/admin/run-worker` | Start a transit scan now |

When a signed-in user registers a chart with their own email, it is active at once (they already proved the address). Every email (with its HTML, kept 400 days), every account action and every worker run is written to the logs table. SES delivery feedback (delivered, bounced, complaint, delayed) arrives through an SNS topic and updates the log; permanent bounces and spam complaints stop alerts to that address automatically.

Protections: email validation, a per-IP rate limit (10 registrations an hour, 60 previews), a per-email rate limit, at most 5 charts per email, and API throttling (10 rps, burst 20).

## Local development (no AWS)

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest            # backend tests (API and worker end to end on moto)
python dev_server.py        # http://localhost:8787

cd ../frontend
npm install
VITE_API_URL=http://localhost:8787 npm run dev   # http://localhost:5173

npx playwright install chromium   # once
npm run e2e                 # browser test: no one's details shown to the next person on a shared device (made-up people)
```

---

## Deploying

Steps marked **🔑 needs your AWS credentials** must be run by you (or by the GitHub workflow, once you give it a role). Nothing in this repository has access to your AWS account.

### 0. Prerequisites

* An AWS account, the AWS CLI (`aws configure`), the [SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), and **Docker** running. `pyswisseph` has no prebuilt Linux wheels, so it is compiled in the Lambda build container.

### 1. Verify a sender in Amazon SES (ap-south-1) 🔑

AWS has no shared "free" sender address: SES only sends **from an address or domain you have verified**. There are two options.

**Option A: start with your personal Gmail (no domain needed).** This is free and takes two minutes. Use it for testing.

```bash
aws sesv2 create-email-identity --region ap-south-1 --email-identity you@gmail.com
# Click the link AWS emails you, then use that address as SenderEmail in step 2.
```

> ⚠️ **Deliverability caveat:** gmail.com publishes a strict DMARC policy. Mail that SES sends "from" a Gmail address fails DMARC alignment, so many inboxes put it in spam or reject it. Gmail recipients are affected too. AWS recommends against this setup for production. It is fine for testing with your own inbox, but switch to Option B before you invite real users.

**Option B: a domain you own (recommended for production).** Any cheap domain works, for example `astropulse.in`.

```bash
aws sesv2 create-email-identity --region ap-south-1 --email-identity yourdomain.com
```

1. Add the 3 DKIM CNAME records it prints to your DNS.
2. Add an SPF record. Optionally, set a custom MAIL FROM subdomain.
3. Add a DMARC record such as `_dmarc.yourdomain.com TXT "v=DMARC1; p=none; rua=mailto:you@yourdomain.com"`.
4. Send from `alerts@yourdomain.com`. You can still receive replies in Gmail by forwarding that address.

Keep your sender address out of committed files: this repository is public. Enter it at the `sam deploy --guided` prompt. SAM saves it in `backend/samconfig.toml`, which is git-ignored. Or set it as the `SENDER_EMAIL` Actions variable.

New SES accounts are in the **sandbox**: they can only send to verified addresses. To test, verify your own inbox too. To email the public, **request production access** in the console (SES → Account dashboard → *Request production access*). Mention transactional transit alerts, double opt-in, and one-click unsubscribe. Approval usually takes about a day.

### 2. Deploy the backend with SAM (ap-south-1) 🔑

```bash
cd backend
sam build --use-container
sam deploy --guided --region ap-south-1 --stack-name astro-pulse --capabilities CAPABILITY_IAM
```

Answer the prompts:

| Parameter | Value |
|---|---|
| `SenderEmail` | the verified address from step 1 |
| `AllowedOrigin` | `https://jbvadher.github.io` (or your custom domain, no trailing slash) |
| `LlmProvider` | `none` to start (built-in report writer), or `anthropic` / `bedrock`, see below |
| `MinSeverity` | `5` (raise it for fewer emails, lower it for more) |
| `EmailDryRun` | `true` logs emails instead of sending them, while waiting for SES production access |
| `AdminEmails` | comma-separated emails that may open the admin panel (`#/admin` on the site). Keep it out of the repo |

When it finishes, copy the **`ApiUrl`** output. Quick check:

```bash
curl "$API_URL/api/sky"
```

Run the worker once by hand: `aws lambda invoke --function-name <TransitWorkerName output> /dev/stdout`.

### 3. Publish the frontend on GitHub Pages

1. On GitHub, go to **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. Go to **Settings → Secrets and variables → Actions → Variables**, and add `VITE_API_URL` = the `ApiUrl` from step 2. A secret with that name also works.
3. Push to `main` (or run *Deploy frontend to GitHub Pages* manually). The site is published at `https://jbvadher.github.io/AstroPulse/`.

### 4. Optional: deep LLM synthesis

The built-in writer already produces all seven report sections (header and severity, mechanics, real-life manifestation, timeline, do's, don'ts, remedies) from the chart's lordships, Ashtakavarga and Dasha state. To have Claude write a deeper report:

* **Anthropic API** 🔑: create a secret, then redeploy with `LlmProvider=anthropic` and `AnthropicSecretArn=<arn>`.
  ```bash
  aws secretsmanager create-secret --region ap-south-1 --name astro-pulse/anthropic \
    --secret-string '{"ANTHROPIC_API_KEY":"sk-ant-..."}'
  ```
  The default model is `claude-opus-5-5` (`LlmModel` parameter), called with server-side refusal fallbacks enabled.
* **Amazon Bedrock** 🔑: enable Claude model access in a Bedrock region, then redeploy with `LlmProvider=bedrock`, `LlmModel=anthropic.claude-opus-5-5` and `BedrockRegion=<region>`.

The LLM is called **at most once per person per run**, and only when at least one event is due. Any LLM error or refusal falls back to the built-in writer, so an alert is never lost.

### Optional: deploy the backend from GitHub Actions 🔑

`deploy-aws.yml` runs `sam build --use-container && sam deploy` when you trigger it manually. One-time setup in your AWS account:

1. Add GitHub as an OIDC identity provider (`token.actions.githubusercontent.com`, audience `sts.amazonaws.com`).
2. Create an IAM role trusted for `repo:JBvadher/AstroPulse:*`, with permissions for CloudFormation, Lambda, API Gateway, DynamoDB, IAM (role creation), EventBridge Scheduler and S3 (SAM artifacts).
3. Add the secret `AWS_DEPLOY_ROLE_ARN` and the variables `SENDER_EMAIL` (plus optionally `ALLOWED_ORIGIN`, `LLM_PROVIDER`, `ANTHROPIC_SECRET_ARN` and `MIN_SEVERITY`).

## Payments (Razorpay) and push notifications

Plans: the first transit report is free; **Plus** (₹51, one-time) unlocks every report, alert emails and
phone notifications and the full Career and Love readings; **Pro** (₹151) is a 30-day pass that adds
Ask Astro Pulse (see below). Gating happens on the server (`handlers/plans.py`), admins always have everything.

1. In the Razorpay Dashboard copy the **Key ID** and **Key Secret** (Account & Settings → API Keys).
2. Add a webhook (Account & Settings → Webhooks) pointing to `<ApiUrl>/api/pay/webhook`, with the events
   `order.paid` and `payment.captured`, and a secret of your choice.
3. Deploy with `RazorpayKeyId=... RazorpayKeySecret=... RazorpayWebhookSecret=...` in `--parameter-overrides`.
   The two secrets are `NoEcho` parameters: type them in your terminal, never commit them.
4. Razorpay's website verification asks for a test account. Our login has no password, so deploy with
   `ReviewerEmail=<an address you own> ReviewerPassword=<12+ characters>` and give Razorpay those two values.
   That one account signs in with the password instead of an emailed code, gets no plan (so the reviewer sees
   checkout like a new customer), never has admin rights and can't change its email. Leave both empty to turn
   it off.

Push notifications need no setup: the VAPID key pair is created on first use and stored in the alerts table.

## Ask Astro Pulse (question answering)

Pro members ask a personal question ("I have an exam on 20 March, will I pass?", "should I take this partnership
offer?"), or up to three in one message, and get a plain-language answer: a clear lean (yes, likely yes, too close
to call, likely no, no) or the dates for a "when" question, the reasons in everyday words, the best timing and what
to do. Several questions in one message are answered one by one and count as one question. Every answer is built
in two layers:

1. **The engine** (`backend/src/engine`, no AI) computes five independent pillars of evidence from Swiss Ephemeris:
   the natal promise (Parashari houses, lords, karakas, D1 to D60 vargas, Vimshopaka, yogas), the KP promise
   (Placidus cusps, the cuspal sub lord read in four steps, ruling planets), the Vimshottari dasha on the date,
   transits and the panchang on that date (tara bala, chandra bala), and a KP Prashna chart for the moment of
   asking (or the 1 to 249 number the user gives). Every line of evidence gets an id (N1, K2, D3, T4, P5, W1).
   Scores are calibrated against 300 random charts (`engine/calibration.py`), so "Favourable" means better than
   a typical chart for that question, not a yes by construction.
2. **The model** reads that dossier, weighs the factors that pull both ways and writes the answer for someone who
   has never studied astrology. Code checks that every reason cites ids that exist, that timing comes from computed
   windows, that the verdict stays within one step of the engine's consensus and that the yes/no lean fits it. One
   corrective retry, then a plain engine-only reading (not counted against the user's quota). The technical lines
   stay one click away under "the astrology behind this".

Standard answers use `ChatModel` (default `claude-opus-5-5`) and are included in Pro (`ChatMonthlyLimit`, default
5 a month). A **Deep answer** costs ₹99 per answer through Razorpay and uses `ChatDeepModel` (default
`claude-fable-5-2`, the deepest reasoning model); if that model isn't enabled on the account, the standard model
writes it at maximum effort. A paid answer that ends in a refusal, an error or the engine-only fallback gives the
credit back. Admins ask free and without a limit, and see why an answer fell back. Answers run as a background job
(chat worker Lambda, up to 15 minutes) that the browser polls, because deep reasoning can outlast the 30-second API
limit.

### Where Claude runs: Amazon Bedrock (default) or the Anthropic API

`ChatProvider=bedrock` (the default) runs Claude in your own AWS account through Amazon Bedrock, so there is no
API key: the chat worker's IAM role calls `global.anthropic.claude-opus-5-5` and `global.anthropic.claude-fable-5-2`
(global cross-region inference, the only kind offered from ap-south-1), and AWS bills the tokens at the same price
as Anthropic's API. One-time setup in the AWS account:

1. **Turn the models on.** In the Bedrock console (region ap-south-1) open *Playgrounds → Chat*, pick
   *Claude Opus 5.5* and send any message. The first use subscribes the account through AWS Marketplace (it needs a
   valid payment method). Do the same for *Claude Fable 5.2* if you want Deep answers on it.
2. **Fable 5.2 only:** Bedrock serves it only to accounts in the `aws_review` data-retention mode, where AWS may
   keep prompts and answers for up to 30 days for abuse review (they are not shared with Anthropic):
   `aws bedrock put-account-data-retention --mode aws_review --region ap-south-1` (AWS CLI v2). Skip this and Deep
   answers are written by Opus 5.5 at maximum effort instead.

`ChatProvider=anthropic` uses the Anthropic API with `AnthropicApiKey`, typed in your terminal at deploy time (a
`NoEcho` parameter, never stored in the repo), or `AnthropicSecretArn` (a Secrets Manager secret).
`ChatProvider=none` answers from the engine alone.

Engine tooling, both offline and free to run:

* `python3 scripts/eval_engine.py`: 43 real-world questions on 12 charts (516 scenarios); checks routing, dates,
  evidence, calibration balance, timing windows, determinism and that the fallback answer passes the checks.
* `python3 scripts/calibrate.py --charts 300`: regenerates `engine/calibration.py`. Rerun it after changing how
  strength or any pillar is scored.

## Configuration reference (Lambda environment)

| Variable | Default | Meaning |
|---|---|---|
| `MIN_SEVERITY` | 5 | Lowest severity that triggers an email |
| `LOOKAHEAD_DAYS` | 16 | Scan window per run (must exceed the longest alert lead time, 14 days) |
| `MAX_EVENTS_PER_EMAIL` | 8 | The rest go out in the next run |
| `ASTROPULSE_NODE_TYPE` | mean | `mean` or `true` lunar node |
| `LLM_PROVIDER` / `LLM_MODEL` / `LLM_EFFORT` | none / claude-opus-5-5 / medium | Synthesis writer |
| `EMAIL_DRY_RUN` | false | Log instead of send |
| `ADMIN_EMAILS` | "" | Admin panel access |
| `LOG_RETENTION_DAYS` / `LOG_EMAIL_HTML` | 400 / true | Email and audit log retention, and whether to keep each email's HTML |
| `SESSION_DAYS` | 30 | Login session lifetime |
| `CHAT_PROVIDER` | bedrock | `bedrock` (this AWS account), `anthropic` (API key) or `none` (engine only) |
| `CHAT_MODEL` / `CHAT_DEEP_MODEL` | claude-opus-5-5 / claude-fable-5-2 | Standard (Pro) and Deep (₹99) answers |
| `CHAT_MAX_TOKENS` / `CHAT_DEEP_MAX_TOKENS` | 20000 / 32000 | Output cap per answer call (Bedrock reserves it against the per-minute quota) |
| `CHAT_EFFORT` / `CHAT_DEEP_EFFORT` | high / high | Reasoning effort for the two answer kinds |
| `CHAT_MONTHLY_LIMIT` | 5 | Questions included per Pro month |

Each user item can also carry its own `min_severity`.

## Costs at small scale

Lambda, API Gateway and DynamoDB on-demand stay within or near the free tier for hundreds of users. SES costs $0.10 per 1,000 emails. The LLM is the only meaningful variable cost, and it is off by default.

## Licensing note

`pyswisseph` and the Swiss Ephemeris are dual-licensed: **AGPL-3.0** or a paid Swiss Ephemeris Professional License from Astrodienst. Running a public web service on them under the AGPL means you must offer the service's source code to its users. This public repository plus a link in the site footer covers that, as long as the project's own license is AGPL-compatible. Otherwise, buy the professional license. Choose a `LICENSE` for this repository with that in mind.

## Roadmap

* **Phase 2:** Vedha (gochara obstruction), Tara Bala / Chandra Bala daily quality, Shadbala, Kakshya for Mars, per-user alert preferences, a weekly summary email, and SQS fan-out for large user counts.
* **Phase 3:** the full UI and design pass (Tailwind, chart interactivity, transit timeline), accounts, and editing birth data.
