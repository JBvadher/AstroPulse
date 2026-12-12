"""Designed HTML email templates (dark "cosmos" look matching the website).

Email clients are hostile to modern CSS, so everything here is table based with
inline styles. Gradients have solid `bgcolor` fallbacks for Outlook, fonts fall
back to system sans-serif, and every email carries a hidden preheader.
"""
from __future__ import annotations

import html
import os
import re

SITE_URL = os.environ.get("SITE_URL", "https://jbvadher.github.io/AstroPulse/")

BG = "#07061a"
CARD = "#13112e"
CARD2 = "#1b1840"
LINE = "#2c2760"
INK = "#eeebff"
MUTED = "#a7a2cc"
ACCENT = "#8b7dff"
CYAN = "#22d3ee"
PINK = "#f472b6"
GOLD = "#ffcf6b"
# No quotes in family names: these strings go inside both '...' and "..." style attributes.
FONT = "Inter,Segoe UI,Roboto,Helvetica Neue,Helvetica,Arial,sans-serif"
DISPLAY = "Space Grotesk,Inter,Segoe UI,Roboto,Helvetica Neue,Helvetica,Arial,sans-serif"
GRAD = f"linear-gradient(110deg,{ACCENT} 0%,{CYAN} 50%,{PINK} 100%)"

SEV_COLORS = {  # (ring/background, text)
    "low": ("#3b3380", "#d9d4ff"), "mid": ("#5c4a12", "#ffe08a"), "high": ("#6a2f12", "#ffc29a"), "max": ("#6b1a24", "#ffb4bd"),
}
TONE_COLORS = {"supportive": ("#0f3b2a", "#86efac"), "challenging": ("#4a1520", "#fca5a5"), "mixed": ("#3d3410", "#fcd34d")}

e = html.escape


def sev_band(sev: int) -> str:
    return "max" if sev >= 9 else "high" if sev >= 7 else "mid" if sev >= 5 else "low"


def sev_badge(sev: int, size: int = 34) -> str:
    bg, fg = SEV_COLORS[sev_band(sev)]
    return (f"<table role='presentation' cellpadding='0' cellspacing='0' border='0'><tr><td align='center' valign='middle' width='{size}' height='{size}' "
            f"bgcolor='{bg}' style='width:{size}px;height:{size}px;border-radius:50%;background:{bg};border:1px solid {fg};"
            f"color:{fg};font:700 {13 if size < 40 else 18}px {DISPLAY};text-align:center'>{sev}</td></tr></table>")


def chip(text: str, bg: str = CARD2, fg: str = MUTED) -> str:
    return (f"<span style='display:inline-block;background:{bg};color:{fg};border:1px solid {LINE};border-radius:99px;"
            f"padding:3px 10px;font:600 11px {FONT};letter-spacing:.03em;margin:0 4px 4px 0'>{e(text)}</span> ")


def button(label: str, url: str) -> str:
    return (f"<table role='presentation' cellpadding='0' cellspacing='0' border='0' style='margin:18px 0'><tr>"
            f"<td align='center' bgcolor='{ACCENT}' style='border-radius:12px;background:{ACCENT};background-image:{GRAD}'>"
            f"<a href='{e(url)}' style='display:inline-block;padding:14px 26px;color:#ffffff;font:700 15px {FONT};"
            f"text-decoration:none;border-radius:12px'>{e(label)} &rarr;</a></td></tr></table>")


def h2(text: str) -> str:
    return (f"<h2 style='margin:30px 0 10px;font:700 20px {DISPLAY};color:{INK};letter-spacing:-.01em'>"
            f"<span style='color:{CYAN}'>&#9670;</span> {e(text)}</h2>")


def h3(text: str) -> str:
    return (f"<h3 style='margin:20px 0 8px;font:700 12px {FONT};color:{GOLD};text-transform:uppercase;"
            f"letter-spacing:.09em'>{e(text)}</h3>")


def p(text_html: str, muted: bool = False, size: int = 15) -> str:
    return f"<p style='margin:0 0 10px;font:{size}px/1.6 {FONT};color:{MUTED if muted else INK}'>{text_html}</p>"


def bullets(items: list[str], color: str = ACCENT) -> str:
    rows = "".join(
        f"<tr><td valign='top' style='padding:3px 10px 3px 0;color:{color};font:14px {FONT}'>&#9679;</td>"
        f"<td style='padding:3px 0;font:14px/1.6 {FONT};color:{INK}'>{i}</td></tr>" for i in items)
    return f"<table role='presentation' cellpadding='0' cellspacing='0' border='0' width='100%'>{rows}</table>"


def table(headers: list[str], rows: list[list[str]]) -> str:
    th = "".join(f"<th align='left' style='padding:8px 8px;font:600 11px {FONT};color:{MUTED};text-transform:uppercase;"
                 f"letter-spacing:.05em;border-bottom:1px solid {LINE}'>{e(h)}</th>" for h in headers)
    trs = "".join(
        "<tr>" + "".join(f"<td style='padding:7px 8px;font:13px {FONT};color:{INK};border-bottom:1px solid {LINE}'>{c}</td>" for c in r) + "</tr>"
        for r in rows)
    return (f"<table role='presentation' cellpadding='0' cellspacing='0' border='0' width='100%' "
            f"style='border-collapse:collapse;margin:6px 0 4px'><tr>{th}</tr>{trs}</table>")


def facts(pairs: list[tuple[str, str]], cols: int = 3) -> str:
    """Small label/value tiles in a grid."""
    pairs = [(k, v) for k, v in pairs if v not in (None, "", "None")]
    cells = [f"<td valign='top' width='{100 // cols}%' style='padding:4px'><div style='background:{CARD2};border:1px solid {LINE};"
             f"border-radius:10px;padding:9px 11px'><div style='font:600 10px {FONT};color:{MUTED};text-transform:uppercase;"
             f"letter-spacing:.06em'>{e(k)}</div><div style='font:600 14px {FONT};color:{INK};margin-top:2px'>{e(str(v))}</div>"
             f"</div></td>" for k, v in pairs]
    rows = ["".join(cells[i:i + cols]) for i in range(0, len(cells), cols)]
    return ("<table role='presentation' cellpadding='0' cellspacing='0' border='0' width='100%'>" +
            "".join(f"<tr>{r}</tr>" for r in rows) + "</table>")


def card(inner: str, accent: str = ACCENT) -> str:
    return (f"<table role='presentation' cellpadding='0' cellspacing='0' border='0' width='100%' style='margin:16px 0'>"
            f"<tr><td bgcolor='{CARD}' style='background:{CARD};border:1px solid {LINE};border-top:3px solid {accent};"
            f"border-radius:16px;padding:20px 22px'>{inner}</td></tr></table>")


def layout(*, preheader: str, eyebrow: str, title: str, subtitle: str, body: str, footer: str) -> str:
    """Full email document."""
    stars = "&#10022; &nbsp; &middot; &nbsp; &#10023; &nbsp; &middot; &nbsp; &#10022;"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="supported-color-schemes" content="dark">
<title>{e(title)}</title>
<style>
@media (max-width:620px){{.px{{padding-left:16px!important;padding-right:16px!important}} .h1{{font-size:26px!important}}}}
a{{color:{CYAN}}}
</style></head>
<body style="margin:0;padding:0;background:{BG}" bgcolor="{BG}">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:{BG}">{e(preheader)}{'&#847; &zwnj; ' * 40}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{BG}" style="background:{BG}">
<tr><td align="center" style="padding:24px 10px">
<!--[if mso]><table role="presentation" width="600" align="center"><tr><td><![endif]-->
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px">
  <tr><td class="px" bgcolor="#1a1150" style="border-radius:22px 22px 0 0;padding:30px 34px 28px;background:#1a1150;
      background-image:radial-gradient(circle at 85% 0%,rgba(244,114,182,.35),transparent 45%),radial-gradient(circle at 0% 100%,rgba(34,211,238,.30),transparent 50%),linear-gradient(135deg,#1d1160,#0b0a2a)">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>
      <td style="font:700 16px {DISPLAY};color:{INK}"><span style="display:inline-block;width:14px;height:14px;border-radius:50%;
        background:{CYAN};background-image:{GRAD};vertical-align:-2px;margin-right:8px"></span>Astro Pulse</td>
      <td align="right" style="font:12px {FONT};color:{MUTED};letter-spacing:.2em">{stars}</td></tr></table>
    <div style="font:600 11px {FONT};color:{CYAN};letter-spacing:.14em;text-transform:uppercase;margin:26px 0 8px">{e(eyebrow)}</div>
    <div class="h1" style="font:700 30px/1.15 {DISPLAY};color:#ffffff;letter-spacing:-.02em">{e(title)}</div>
    <div style="font:15px/1.55 {FONT};color:#cfc9f5;margin-top:10px">{subtitle}</div>
  </td></tr>
  <tr><td class="px" bgcolor="{BG}" style="background:#0d0b24;border:1px solid {LINE};border-top:0;border-radius:0 0 22px 22px;padding:8px 30px 30px">
    {body}
  </td></tr>
  <tr><td style="padding:22px 20px;font:12px/1.6 {FONT};color:#7d78a8;text-align:center">{footer}</td></tr>
</table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>"""


def footer_html(ayanamsa: str, unsubscribe_url: str | None) -> str:
    unsub = (f" &middot; <a href='{e(unsubscribe_url)}' style='color:#9a94c8'>Unsubscribe from transit alerts</a>"
             if unsubscribe_url else "")
    return (f"Astrology describes tendencies, not certainties. Nothing here is medical, legal or financial advice.<br>"
            f"Calculated with Swiss Ephemeris, sidereal zodiac ({e(ayanamsa)}).<br>"
            f"<a href='{e(SITE_URL)}' style='color:#9a94c8'>Open Astro Pulse</a> &middot; "
            f"<a href='{e(SITE_URL)}#/account' style='color:#9a94c8'>Manage your charts</a>{unsub}")


# ---------------------------------------------------------------- markdown (LLM writer output)

def _inline(s: str) -> str:
    s = e(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong style='color:#ffffff'>\1</strong>", s)
    return re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)


def styled_markdown(md: str) -> str:
    out, items = [], []

    def flush():
        if items:
            out.append(bullets(items[:]))
            items.clear()
    for line in md.splitlines():
        s = line.strip()
        if re.match(r"^[-*] ", s):
            items.append(_inline(s[2:]))
            continue
        flush()
        m = re.match(r"^(#{1,4}) (.*)", s)
        if m:
            out.append(h2(m.group(2)) if len(m.group(1)) <= 2 else h3(m.group(2)))
        elif s:
            out.append(p(_inline(s)))
    flush()
    return "\n".join(out)


# ---------------------------------------------------------------- structured event report

def event_card(event, report: dict) -> str:
    """One transit event rendered from the deterministic report dict (any extra sections are rendered too)."""
    h = report["header"]
    tone = report.get("tone", "mixed")
    tbg, tfg = TONE_COLORS.get(tone, TONE_COLORS["mixed"])
    band_color = SEV_COLORS[sev_band(event.severity)][1]
    k = h.get("kakshya") or {}
    head = (f"<table role='presentation' cellpadding='0' cellspacing='0' border='0' width='100%'><tr>"
            f"<td width='46' valign='top'>{sev_badge(event.severity, 40)}</td>"
            f"<td valign='top' style='padding-left:12px'><div style='font:700 18px/1.3 {DISPLAY};color:#ffffff'>{e(event.title)}</div>"
            f"<div style='margin-top:6px'>{chip(f'Severity {event.severity}/10', SEV_COLORS[sev_band(event.severity)][0], band_color)}"
            f"{chip(tone.title(), tbg, tfg)}{chip(event.type.replace('_', ' ').title())}</div></td></tr></table>")
    tl = report["timeline"]
    timeline = ("<table role='presentation' cellpadding='0' cellspacing='0' border='0' width='100%' style='margin:6px 0'><tr>"
                + "".join(f"<td width='33%' valign='top' style='padding:4px'><div style='border-left:3px solid {c};padding:4px 10px'>"
                          f"<div style='font:600 10px {FONT};color:{MUTED};text-transform:uppercase;letter-spacing:.06em'>{lbl}</div>"
                          f"<div style='font:600 13px {FONT};color:{INK}'>{e(str(v))}</div></div></td>"
                          for lbl, v, c in (("Begins", tl["start"], CYAN), ("Peak", tl["peak"], GOLD), ("Settles", tl["end"], PINK)))
                + "</tr></table>")
    parts = [head,
             h3("1. Event header & severity"),
             facts([("Position", h.get("position")), ("Nakshatra", h.get("nakshatra")), ("House (D1)", h.get("d1_house")),
                    ("From Moon", h.get("house_from_moon")), ("D9 house", h.get("d9_house")), ("D10 house", h.get("d10_house")),
                    ("SAV", h.get("sav")), ("BAV", f"{h['bav']}/8" if h.get("bav") is not None else None),
                    ("Kakshya", f"{k['lord']} ({'bindu' if k.get('has_bindu') else 'no bindu'})" if k else None)]),
             h3("2. The mechanics – why this matters for your chart"), bullets([e(m) for m in report["mechanics"]]),
             h3("3. How it manifests"),
             bullets([f"<strong style='color:#fff'>{e(d['domain'])}</strong> <span style='color:{MUTED}'>({e(d['houses'])})</span>: {e(d['text'])}"
                      for d in report["domains"]]),
             h3("4. Timeline & peak window"), timeline]
    for block in report.get("deep") or []:  # optional extra analysis sections
        parts += [h3(block["title"]), bullets([e(x) for x in block["items"]], CYAN)]
    parts += [h3("5. Tactical do's"), bullets([e(x) for x in report["dos"]], "#4ade80"),
              h3("6. Strict don'ts"), bullets([e(x) for x in report["donts"]], "#f87171"),
              h3("7. Remedial alignment"), bullets([e(x) for x in report["remedies"]], GOLD)]
    return card("".join(parts), band_color)


def code_email(code: str, purpose: str) -> tuple[str, str]:
    """(title, html) for a one-time login / email-change code."""
    title = "Your login code" if purpose == "login" else "Confirm your new email"
    digits = "".join(f"<td align='center' width='46' height='58' bgcolor='{CARD2}' style='width:46px;height:58px;background:{CARD2};"
                     f"border:1px solid {ACCENT};border-radius:12px;font:700 28px {DISPLAY};color:#ffffff'>{d}</td>"
                     f"<td width='8'></td>" for d in code)
    body = (p("Enter this code on Astro Pulse. It works once and expires in 10 minutes.", size=15) +
            f"<table role='presentation' cellpadding='0' cellspacing='0' border='0' style='margin:18px 0'><tr>{digits}</tr></table>" +
            p("If you didn't ask for this code, you can ignore this email; nobody can sign in without it.", muted=True, size=13))
    sub = "Use it to sign in and reach your saved charts." if purpose == "login" else "Use it to move your alerts to this address."
    return title, layout(preheader=f"{code} is your Astro Pulse code", eyebrow="One-time code", title=title,
                         subtitle=sub, body=body, footer=footer_html("lahiri", None).split("<br>")[0])


def renewal_email(until_text: str) -> tuple[str, str]:
    """(subject, html) reminding a Pro member that their 30-day pass ends soon."""
    url = SITE_URL.rstrip("/") + "/#/plans"
    body = (p(f"Your Astro Pulse Pro pass ends on <b>{until_text}</b>. Pro doesn't renew by itself, so nothing will be charged.", size=15) +
            p("Add another month to keep asking Astro Pulse about your exams, work, partnerships and relationships. "
              "Plus features (every report, alerts and phone notifications) stay with you either way.", size=15) +
            button("Add another month", url))
    return (f"Your Astro Pulse Pro ends on {until_text}",
            layout(preheader=f"Your Pro pass ends on {until_text}.", eyebrow="Astro Pulse Pro", title="Your Pro pass ends soon",
                   subtitle="Extra months stack, so you never lose days.", body=body,
                   footer=footer_html("lahiri", None).split("<br>")[0]))
