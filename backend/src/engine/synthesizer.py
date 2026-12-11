"""Turns raw transit events into readable, chart-specific reports.

Two writers share one structure (the seven mandatory sections):

* ``deterministic`` (default, free): rule-based text built from the chart's
  functional lordships, Ashtakavarga, gochara and Dasha synchronisation.
* ``llm`` (behind ``LLM_PROVIDER``): sends the full structured payload to Claude
  (Anthropic API or Amazon Bedrock) for a deeper synthesis. Any failure falls
  back to the deterministic writer so an alert is never lost.

The LLM is called at most once per user per run, and only when at least one
event is due, which keeps token costs proportional to real triggers.
"""
from __future__ import annotations

import html
import json
import logging
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from .constants import (
    HOUSE_THEMES, JUPITER, KETU, MARS, MERCURY, MOON, PLANET_THEMES, RAHU, REMEDIES, SATURN,
    SIGNS, SUN, VENUS,
)
from .jyotish_core import compact_natal, sign_dignity
from .transit_scanner import Event, ordinal

log = logging.getLogger(__name__)

APP_NAME = "Astro Pulse"

DOS = {
    SUN: ["Take visible ownership of a project; ask for the role or recognition you have earned",
          "Deal with government, compliance and senior management proactively",
          "Anchor your day with an early start and sunlight"],
    MOON: ["Schedule rest and protect sleep", "Reconnect with family, especially mother figures",
           "Make decisions after a night's sleep, not in the moment"],
    MARS: ["Channel energy into a hard physical or technical task", "Start property, engineering or competitive initiatives with a clear plan",
           "Set firm boundaries early instead of letting tension build"],
    MERCURY: ["Write, negotiate, audit and organise paperwork", "Learn a skill or certify one you already have",
              "Back up data and re-read every contract clause"],
    JUPITER: ["Invest in education, mentoring and long-term assets", "Seek advice from a trusted elder or advisor",
              "Expand carefully where the house has high Ashtakavarga support"],
    VENUS: ["Invest in relationships, aesthetics and client experience", "Negotiate partnerships and creative deals",
            "Spend on quality, not volume"],
    SATURN: ["Commit to slow, disciplined, repeatable work", "Clear old debts and pending obligations",
             "Build systems, documentation and structure that outlast this transit"],
    RAHU: ["Explore technology, foreign markets and unconventional ideas – with research", "Use ambition, but verify every shortcut",
           "Keep a written plan so obsession has a direction"],
    KETU: ["Simplify, declutter and finish what is pending", "Do research, meditation and inward work",
           "Let go of what has clearly run its course"],
}
DONTS = {
    SUN: ["Avoid ego clashes with authority figures", "Don't over-commit your health to prove a point"],
    MOON: ["Avoid emotional or impulsive financial decisions", "Don't isolate yourself when mood dips"],
    MARS: ["Avoid arguments, rash driving and risky physical activity", "Don't start litigation or confrontations in anger"],
    MERCURY: ["Don't sign in a hurry or rely on verbal promises", "Avoid gossip and careless messaging"],
    JUPITER: ["Avoid over-expansion, over-eating and over-promising", "Don't lend large sums on trust alone"],
    VENUS: ["Avoid indulgence, impulse luxury purchases and flirtation that complicates commitments",
            "Don't mix money and romance carelessly"],
    SATURN: ["Don't cut corners, quit abruptly or expect quick results", "Avoid neglecting bones, teeth, joints and rest"],
    RAHU: ["Avoid speculation, get-rich-quick schemes and intoxicants", "Don't trust offers that look too good to be true"],
    KETU: ["Avoid abrupt renunciation of career or relationships", "Don't ignore small injuries or vague symptoms"],
}

DOMAINS = [
    ("Career, Business & Authority", {10, 6, 3}, "10th house / D10"),
    ("Wealth, Cash Flow, Investments & Speculation", {2, 5, 8, 11}, "2nd / 5th / 8th / 11th"),
    ("Relationships, Partnerships & Domestic Peace", {4, 7, 12}, "4th / 7th / D9"),
    ("Health, Energy & Mental State", {1, 6, 8}, "1st / 6th / Moon"),
]


# --- tone -----------------------------------------------------------------------------

def _tone(event: Event, natal: dict) -> tuple[int, list[str]]:
    score, reasons = 0, []
    fn = natal["functional_nature"].get(event.planet, {})
    nature = fn.get("nature")
    if nature in ("Yogakaraka", "Functional Benefic"):
        score += 1
        reasons.append(f"{event.planet} is a {nature} for {natal['lagna']['sign']} Lagna")
    elif nature == "Functional Malefic":
        score -= 1
        reasons.append(f"{event.planet} is a Functional Malefic for {natal['lagna']['sign']} Lagna")
    ctx = event.details.get("context", {})
    if ctx:
        if ctx.get("sav", 28) >= 28:
            score += 1
            reasons.append(f"SAV {ctx['sav']} in the transited sign is supportive")
        elif ctx.get("sav", 28) < 25:
            score -= 1
            reasons.append(f"SAV {ctx['sav']} in the transited sign is weak")
        if "bav" in ctx:
            if ctx["bav"] >= 5:
                score += 1
            elif ctx["bav"] <= 3:
                score -= 1
        if ctx.get("gochara_from_moon") == "favourable":
            score += 1
            reasons.append(f"classical gochara from the Moon ({ordinal(ctx['house_from_moon'])}) is favourable")
        elif ctx.get("gochara_from_moon") == "challenging":
            score -= 1
            reasons.append(f"classical gochara from the Moon ({ordinal(ctx['house_from_moon'])}) is challenging")
    if event.type in ("eclipse", "gandanta") or "sade_sati" in event.tags or "shani_dosha_transit" in event.tags:
        score -= 1
    if event.type == "combustion" and event.target == "enters":
        score -= 1
    return score, reasons


def _tone_word(score: int) -> str:
    if score >= 2:
        return "supportive"
    if score <= -2:
        return "challenging"
    return "mixed"


def _fmt_local(iso: str | None, tz: str) -> str:
    if not iso:
        return "—"
    dt = datetime.fromisoformat(iso).astimezone(ZoneInfo(tz))
    return dt.strftime("%a %d %b %Y, %H:%M %Z")


# --- deterministic writer ---------------------------------------------------------------

def deterministic_report(event: Event, natal: dict) -> dict:
    tz = natal["birth"]["timezone"]
    ctx = event.details.get("context", {})
    fn_all = natal["functional_nature"]
    fn = fn_all.get(event.planet, {})
    score, reasons = _tone(event, natal)
    tone = _tone_word(score)

    # 1. header
    header = {
        "severity": event.severity,
        "title": event.title,
        "position": ctx.get("position"),
        "nakshatra": f"{ctx.get('nakshatra')} pada {ctx.get('pada')}" if ctx.get("nakshatra") else None,
        "d1_house": ctx.get("house_from_lagna"), "d9_house": ctx.get("d9_house"), "d10_house": ctx.get("d10_house"),
        "house_from_moon": ctx.get("house_from_moon"), "sav": ctx.get("sav"), "bav": ctx.get("bav"),
        "kakshya": ctx.get("kakshya"),
        "orb_window": event.details.get("orb_window"),
    }

    # 2. mechanics
    mech = [event.summary]
    if fn:
        mech.append(f"For your {natal['lagna']['sign']} Lagna, {event.planet} rules house(s) {fn['houses_owned']} "
                    f"({', '.join(HOUSE_THEMES[h].split(',')[0] for h in fn['houses_owned'])}) and acts as a {fn['nature']}"
                    f"{' (' + ', '.join(fn['tags']) + ')' if fn.get('tags') else ''}.")
    elif event.planet in (RAHU, KETU):
        disp = ctx.get("sign_lord")
        if disp:
            mech.append(f"{event.planet} gives the results of its dispositor {disp} "
                        f"({fn_all.get(disp, {}).get('nature', 'n/a')} for your chart).")
    if ctx.get("sign"):
        d = sign_dignity(event.planet, SIGNS.index(ctx["sign"]))
        mech.append(f"In {ctx['sign']} transiting {event.planet} is {d}.")
    tgt = event.details.get("natal_target")
    if tgt and tgt in natal["planets"]:
        np_ = natal["planets"][tgt]
        tfn = fn_all.get(tgt, {})
        mech.append(f"Natal {tgt} sits at {np_['formatted']} in your {ordinal(np_['house'])} house ({np_['dignity']}; "
                    f"D9 {np_['d9_sign']}{', Vargottama' if np_['vargottama'] else ''}; D10 {np_['d10_sign']})"
                    f"{', ruling ' + str(tfn['houses_owned']) + ' as a ' + tfn['nature'] if tfn else ''}.")
    if "bav" in ctx:
        k = ctx.get("kakshya") or {}
        mech.append(f"Ashtakavarga: SAV {ctx['sav']}, {event.planet}'s BAV {ctx['bav']}/8; current Kakshya lord "
                    f"{k.get('lord')} {'gives' if k.get('has_bindu') else 'does not give'} a bindu.")
    if event.details.get("dasha_sync"):
        mech.append("Dasha synchronisation: this transit " + "; ".join(event.details["dasha_sync"]) +
                    ", so its effects are amplified and more likely to manifest as concrete events.")
    if event.details.get("sade_sati"):
        mech.append(f"Saturn's position from your natal Moon: {event.details['sade_sati'].get('phase')}.")
    mech.append(f"Overall tone: {tone}" + (f" ({'; '.join(reasons)})." if reasons else "."))

    # 3. manifestation by domain
    houses = {h for h in (ctx.get("house_from_lagna"),) if h}
    houses |= set(fn.get("houses_owned", []))
    if tgt and tgt in natal["planets"]:
        houses.add(natal["planets"][tgt]["house"])
    elif tgt == "Lagna":
        houses.add(1)
    domains = []
    for name, hs, label in DOMAINS:
        hit = sorted(houses & hs)
        if name.startswith("Health") and (event.planet == MOON or tgt == MOON):
            hit = hit or [1]
        if name.startswith("Career") and ctx.get("d10_house") in (1, 10):
            hit = hit or [10]
        if hit:
            themes = "; ".join(HOUSE_THEMES[h] for h in hit)
            if tone == "supportive":
                txt = f"Active and favourable – expect progress in {themes}, coloured by {event.planet}'s significations ({PLANET_THEMES[event.planet]})."
            elif tone == "challenging":
                txt = f"Active and testing – {themes} need care; {event.planet} ({PLANET_THEMES[event.planet]}) brings pressure and lessons here."
            else:
                txt = f"Active with mixed results – {themes} move, but outcomes depend on how deliberately you act; {event.planet} brings {PLANET_THEMES[event.planet].split(',')[0]}."
        else:
            txt = "Secondary – no direct trigger on these houses from this event."
        domains.append({"domain": name, "houses": label, "text": txt})

    # 4. timeline
    ow = event.details.get("orb_window")
    if ow:
        timeline = {"start": _fmt_local(ow["enter"], tz), "peak": _fmt_local(ow["exact"], tz), "end": _fmt_local(ow["leave"], tz)}
    else:
        timeline = {"start": _fmt_local(event.alert_utc, tz), "peak": _fmt_local(event.exact_utc, tz),
                    "end": _fmt_local(event.details.get("end"), tz) if event.details.get("end") else "effects settle over the following days"}

    # 5/6. do's and don'ts
    p = event.planet if event.planet in DOS else JUPITER
    dos = list(DOS[p])
    donts = list(DONTS[p])
    if tone == "challenging":
        dos.insert(0, "Treat this as a consolidation window: protect what you have before chasing more")
    if tone == "supportive":
        dos.insert(0, "Act on prepared plans close to the peak date – this is a window to capitalise on")
    if event.type in ("eclipse", "lunation"):
        donts.insert(0, "Avoid launching major new ventures within three days of the eclipse/lunation")
    if event.type == "station":
        donts.insert(0, f"Avoid finalising irreversible decisions ruled by {event.planet} on the station day itself")

    # 7. remedies
    rem = REMEDIES.get(event.planet, REMEDIES[JUPITER])
    remedies = [
        f"Mantra/Sankalpa: chant \"{rem['mantra']}\" 108 times, especially on {rem['day']}s.",
        f"Daana: offer {rem['daana']} on a {rem['day']}.",
        f"Behavioural: {rem['practice']}.",
    ]
    if event.details.get("dasha_sync"):
        lord = event.details.get("active_dasha", {}).get("md")
        if lord and lord in REMEDIES:
            remedies.append(f"Because your {lord} Mahadasha is involved, also strengthen {lord}: {REMEDIES[lord]['practice']}.")

    return {
        "header": header,
        "mechanics": mech,
        "domains": domains,
        "timeline": timeline,
        "dos": dos[:5],
        "donts": donts[:4],
        "remedies": remedies,
        "tone": tone,
    }


# --- LLM writer ------------------------------------------------------------------------

SYSTEM_PROMPT = f"""You are the senior Jyotish analyst for {APP_NAME}, a Vedic astrology transit service.
You receive a JSON payload with a person's natal chart (sidereal, Lahiri unless stated: D1/D9/D10, functional
lordships, Ashtakavarga SAV/BAV, Kakshya, active Vimshottari dasha) and a list of transit events computed
precisely by Swiss Ephemeris. Each event already contains the deterministic facts and a rule-based draft.

Write one report per event, in Markdown, using exactly these headings for each event:
## <event title>
### 1. Event header & severity
### 2. The mechanics – why this matters for this chart
### 3. How it manifests – Career; Wealth; Relationships; Health
### 4. Timeline & peak window
### 5. Tactical do's
### 6. Strict don'ts
### 7. Remedial alignment

Rules:
- Use only the facts in the payload; never invent positions, dates or bindu counts.
- Be specific to this chart: cite lordships, houses, D9/D10 placements, SAV/BAV and Dasha synchronisation.
- Give dates in the person's local timezone as provided.
- Be practical and non-fatalistic. Do not predict death, guarantee outcomes, or give medical, legal or
  investment instructions; suggest consulting a professional where health or money is at stake.
- Order events by severity, highest first. Keep each event under ~450 words.
"""


def _payload(natal: dict, events: list[Event], drafts: list[dict]) -> dict:
    return {
        "person": {"name": natal.get("name"), "timezone": natal["birth"]["timezone"]},
        "natal": compact_natal(natal),
        "events": [
            {"event": e.to_dict(), "draft": d} for e, d in zip(events, drafts)
        ],
    }


def _get_anthropic_key() -> str | None:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    arn = os.environ.get("ANTHROPIC_SECRET_ARN")
    if not arn:
        return None
    import boto3
    sm = boto3.client("secretsmanager")
    val = sm.get_secret_value(SecretId=arn)["SecretString"]
    try:
        return json.loads(val).get("ANTHROPIC_API_KEY") or json.loads(val).get("api_key")
    except json.JSONDecodeError:
        return val.strip()


def llm_markdown(natal: dict, events: list[Event], drafts: list[dict]) -> str | None:
    """Return Markdown from the configured LLM, or None if disabled/failed."""
    provider = os.environ.get("LLM_PROVIDER", "none").lower()
    if provider in ("", "none") or not events:
        return None
    payload = json.dumps(_payload(natal, events, drafts), default=str)
    messages = [{"role": "user", "content": f"Payload:\n```json\n{payload}\n```"}]
    try:
        import anthropic

        if provider == "anthropic":
            client = anthropic.Anthropic(api_key=_get_anthropic_key(), timeout=120.0)
            resp = client.beta.messages.create(
                model=os.environ.get("LLM_MODEL", "claude-opus-5-5"),
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                messages=messages,
                output_config={"effort": os.environ.get("LLM_EFFORT", "medium")},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        elif provider == "bedrock":
            from anthropic import AnthropicBedrockMantle

            client = AnthropicBedrockMantle(aws_region=os.environ.get("BEDROCK_REGION", "us-east-1"), timeout=120.0)
            resp = client.messages.create(
                model=os.environ.get("LLM_MODEL", "anthropic.claude-opus-5-5"),
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                messages=messages,
                output_config={"effort": os.environ.get("LLM_EFFORT", "medium")},
            )
        else:
            log.warning("Unknown LLM_PROVIDER %s", provider)
            return None
        if resp.stop_reason == "refusal":
            log.warning("LLM declined the request; using deterministic report")
            return None
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        return text.strip() or None
    except Exception:  # noqa: BLE001 - never lose an alert because the LLM failed
        log.exception("LLM synthesis failed; falling back to deterministic report")
        return None


# --- rendering ---------------------------------------------------------------------------

def _md_inline(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    return s


def markdown_to_html(md: str) -> str:
    """Tiny Markdown subset (headings, bullets, paragraphs, bold/italic)."""
    out, in_list = [], False
    for line in md.splitlines():
        stripped = line.strip()
        if re.match(r"^[-*] ", stripped):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_md_inline(stripped[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        m = re.match(r"^(#{1,4}) (.*)", stripped)
        if m:
            lvl = len(m.group(1)) + 1
            out.append(f"<h{lvl}>{_md_inline(m.group(2))}</h{lvl}>")
        elif stripped:
            out.append(f"<p>{_md_inline(stripped)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def report_to_markdown(event: Event, r: dict) -> str:
    h = r["header"]
    lines = [f"## {event.title}", "", "### 1. Event header & severity",
             f"- **Severity:** {h['severity']}/10 ({r['tone']})"]
    for label, key in (("Position", "position"), ("Nakshatra", "nakshatra"), ("D1 house", "d1_house"),
                       ("D9 house", "d9_house"), ("D10 house", "d10_house"), ("House from Moon", "house_from_moon"),
                       ("SAV", "sav"), ("BAV", "bav")):
        if h.get(key) is not None:
            lines.append(f"- **{label}:** {h[key]}")
    if h.get("kakshya"):
        k = h["kakshya"]
        lines.append(f"- **Kakshya:** {k['index']}/8 ruled by {k['lord']} – {'bindu present' if k['has_bindu'] else 'no bindu'}")
    lines += ["", "### 2. The mechanics – why this matters for your chart"] + [f"- {m}" for m in r["mechanics"]]
    lines += ["", "### 3. How it manifests"] + [f"- **{d['domain']}** ({d['houses']}): {d['text']}" for d in r["domains"]]
    t = r["timeline"]
    lines += ["", "### 4. Timeline & peak window", f"- **Begins:** {t['start']}", f"- **Peak:** {t['peak']}", f"- **Settles:** {t['end']}"]
    lines += ["", "### 5. Tactical do's"] + [f"- {x}" for x in r["dos"]]
    lines += ["", "### 6. Strict don'ts"] + [f"- {x}" for x in r["donts"]]
    lines += ["", "### 7. Remedial alignment"] + [f"- {x}" for x in r["remedies"]]
    return "\n".join(lines)


EMAIL_CSS = """
body{margin:0;background:#f5f3ee;font-family:Georgia,'Times New Roman',serif;color:#1d1b16}
.wrap{max-width:680px;margin:0 auto;background:#fff;padding:28px 32px}
h1{font-size:24px;margin:0 0 4px;color:#3b2a6b} h2{font-size:20px;color:#3b2a6b;border-top:1px solid #e6e1d6;padding-top:18px}
h3{font-size:15px;text-transform:uppercase;letter-spacing:.04em;color:#7a5c12;margin-bottom:6px}
h4{font-size:14px} li{margin:4px 0;line-height:1.5} p{line-height:1.55}
.muted{color:#6b6559;font-size:13px} table{border-collapse:collapse;width:100%;font-size:13px}
td,th{border:1px solid #e6e1d6;padding:4px 6px;text-align:left} .sev{display:inline-block;background:#3b2a6b;color:#fff;border-radius:10px;padding:1px 8px;font-size:12px}
"""


def wrap_email(title: str, body_html: str, footer_html: str) -> str:
    return (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            f"<style>{EMAIL_CSS}</style></head><body><div class='wrap'><h1>{html.escape(title)}</h1>{body_html}"
            f"<hr><div class='muted'>{footer_html}</div></div></body></html>")


def html_to_text(s: str) -> str:
    s = re.sub(r"(?s)<head>.*?</head>", "", s)
    s = re.sub(r"<(br|/p|/li|/h\d|/tr|/ul)>", "\n", s)
    s = re.sub(r"</t[dh]>", "  ", s)
    s = re.sub(r"<li>", "  • ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = re.sub(r"\n\s*\n(\s*•)", r"\n\1", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


FOOTER = ("Astrology describes tendencies, not certainties. Nothing here is medical, legal or financial advice. "
          "Calculations: Swiss Ephemeris, sidereal zodiac ({ayanamsa}).<br>"
          "<a href='{unsub}'>Unsubscribe from transit alerts</a>")


def render_digest(natal: dict, events: list[Event], unsubscribe_url: str) -> tuple[str, str, str, str]:
    """Return (subject, html, text, writer) for a batch of due events."""
    events = sorted(events, key=lambda e: -e.severity)
    drafts = [deterministic_report(e, natal) for e in events]
    md = llm_markdown(natal, events, drafts)
    writer = "llm" if md else "deterministic"
    if not md:
        md = "\n\n".join(report_to_markdown(e, r) for e, r in zip(events, drafts))
    who = natal.get("name") or "you"
    intro = (f"<p>Hello {html.escape(who)}, {len(events)} significant transit "
             f"{'event is' if len(events) == 1 else 'events are'} now active or approaching in your chart "
             f"({natal['lagna']['sign']} Lagna, Moon in {natal['moon_sign']}).</p>"
             "<ul>" + "".join(f"<li><span class='sev'>{e.severity}</span> {html.escape(e.title)}</li>" for e in events) + "</ul>")
    body = intro + markdown_to_html(md)
    top = events[0]
    subject = f"{APP_NAME}: {top.title}" + (f" (+{len(events) - 1} more)" if len(events) > 1 else "")
    page = wrap_email(f"{APP_NAME} transit alert", body,
                      FOOTER.format(ayanamsa=natal.get("ayanamsa", "lahiri"), unsub=html.escape(unsubscribe_url)))
    return subject[:180], page, html_to_text(page), writer


def render_welcome(natal: dict, transits: dict, upcoming: list[Event], confirm_url: str | None, unsubscribe_url: str) -> tuple[str, str, str]:
    tz = natal["birth"]["timezone"]
    p = natal["planets"]
    av = natal["ashtakavarga"]
    rows = "".join(
        f"<tr><td>{k}</td><td>{v['formatted']}{' (R)' if v['retrograde'] and k not in ('Rahu', 'Ketu') else ''}</td>"
        f"<td>{v['nakshatra']['name']} {v['nakshatra']['pada']}</td><td>{v['house']}</td><td>{v['dignity']}</td>"
        f"<td>{v['d9_sign']}{' ★' if v['vargottama'] else ''}</td><td>{v['d10_sign']}</td></tr>"
        for k, v in p.items()
    )
    fn_rows = "".join(f"<tr><td>{k}</td><td>{v['nature']}</td><td>{v['houses_owned']}</td><td>{', '.join(v['tags'])}</td></tr>"
                      for k, v in natal["functional_nature"].items())
    sav_row = "".join(f"<td>{SIGNS[i][:3]}<br><b>{av['sav'][i]}</b></td>" for i in range(12))
    ad = transits["active_dasha"]
    dasha = " / ".join(f"{v['lord']} ({k.title()}, until {_fmt_local(v['end'], tz)[:16]})" for k, v in ad.items())
    tr_rows = "".join(
        f"<tr><td>{k}</td><td>{v['position']}{' (R)' if v['retrograde'] and k not in ('Rahu', 'Ketu') else ''}</td>"
        f"<td>{v['house_from_lagna']}</td><td>{v['house_from_moon']}</td><td>{v['sav']}</td><td>{v.get('bav', '–')}</td></tr>"
        for k, v in transits["planets"].items()
    )
    ss = transits.get("sade_sati")
    up = "".join(f"<li><span class='sev'>{e.severity}</span> {_fmt_local(e.exact_utc, tz)[:16]} – {html.escape(e.title)}</li>"
                 for e in sorted(upcoming, key=lambda e: e.exact_utc)[:15])
    confirm = (f"<p><a href='{html.escape(confirm_url)}'><b>Confirm your email to start receiving transit alerts →</b></a></p>"
               if confirm_url else "")
    body = f"""
{confirm}
<p class='muted'>Born {natal['birth']['local_iso']} ({tz}) at {natal['birth']['latitude']:.4f}, {natal['birth']['longitude']:.4f}.
Ayanamsa {natal['ayanamsa']} = {natal['ayanamsa_value']:.4f}°.</p>
<h2>Natal Blueprint</h2>
<p><b>Lagna:</b> {natal['lagna']['formatted']} ({natal['lagna']['nakshatra']['name']} pada {natal['lagna']['nakshatra']['pada']}),
lord {natal['lagna']['lord']}. <b>Moon:</b> {p['Moon']['formatted']} ({p['Moon']['nakshatra']['name']}).</p>
<table><tr><th>Graha</th><th>Position</th><th>Nakshatra</th><th>House</th><th>Dignity</th><th>D9</th><th>D10</th></tr>{rows}</table>
<h3>Functional nature for {natal['lagna']['sign']} Lagna</h3>
<table><tr><th>Graha</th><th>Nature</th><th>Rules</th><th>Tags</th></tr>{fn_rows}</table>
<h3>Sarvashtakavarga (total {av['sav_total']})</h3><table><tr>{sav_row}</tr></table>
<h3>Running Vimshottari Dasha</h3><p>{dasha}</p>
<h2>Active Current Transits</h2>
<table><tr><th>Graha</th><th>Now at</th><th>From Lagna</th><th>From Moon</th><th>SAV</th><th>BAV</th></tr>{tr_rows}</table>
<p><b>Saturn from Moon:</b> {ss['phase'] if ss else 'No Sade Sati / Ashtama / Kantaka Shani currently.'}</p>
<h2>Coming up (next weeks)</h2><ul>{up or '<li>No major events in the scan window.</li>'}</ul>
"""
    title = f"{APP_NAME}: your Natal Blueprint" + (f", {natal['name']}" if natal.get("name") else "")
    page = wrap_email(title, body, FOOTER.format(ayanamsa=natal.get("ayanamsa", "lahiri"), unsub=html.escape(unsubscribe_url)))
    return title, page, html_to_text(page)
