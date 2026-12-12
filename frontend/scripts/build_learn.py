"""Generate the static, crawlable guide pages in public/learn/ and the sitemap.

Run: python3 frontend/scripts/build_learn.py   (dates below were computed with the Astro Pulse
engine: Swiss Ephemeris, Lahiri ayanamsa, mean node, times in IST)
"""
from __future__ import annotations

import html
import json
import pathlib
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1] / "public"
BASE = "https://jbvadher.github.io/AstroPulse/"
TODAY = date.today().isoformat()

CSS = """
:root{--bg:#05040f;--ink:#ece9ff;--muted:#a39fc4;--line:rgba(160,150,255,.18);--a:#8b7dff;--c:#22d3ee;--p:#f472b6;--g:#ffcf6b}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(1000px 700px at 80% -10%,#1b1450,transparent 60%),radial-gradient(800px 600px at -10% 110%,#0c2a4a,transparent 55%),var(--bg);color:var(--ink);font:16px/1.7 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--c)}main{max-width:820px;margin:0 auto;padding:22px 18px 70px}
nav.top{display:flex;justify-content:space-between;align-items:center;padding:10px 16px;border:1px solid var(--line);border-radius:999px;background:rgba(10,8,30,.6);backdrop-filter:blur(12px)}
nav.top a{color:var(--ink);text-decoration:none;font-weight:600}nav.top .cta{background:linear-gradient(110deg,#7c5cff,#22d3ee 50%,#f472b6);padding:7px 14px;border-radius:10px;color:#fff;font-size:14px}
.crumbs{font-size:13px;color:var(--muted);margin:22px 0 0}.crumbs a{color:var(--muted)}
h1{font:700 clamp(32px,5vw,48px)/1.1 "Space Grotesk",Inter,sans-serif;margin:10px 0 14px;background:linear-gradient(110deg,#a99cff,#22d3ee 45%,#f9a8d4);-webkit-background-clip:text;background-clip:text;color:transparent}
h2{font:700 24px "Space Grotesk",Inter,sans-serif;margin:36px 0 10px}h3{font-size:17px;margin:22px 0 6px;color:var(--g)}
.lead{font-size:19px;color:#d9d5f5}.card{background:rgba(20,18,48,.55);border:1px solid var(--line);border-radius:16px;padding:18px 22px;margin:22px 0}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid var(--line);padding:8px;text-align:left}th{color:var(--muted);font-weight:500;font-size:12px;text-transform:uppercase;letter-spacing:.05em}
li{margin:6px 0}.muted{color:var(--muted);font-size:14px}.btn{display:inline-block;margin:10px 0;padding:12px 22px;border-radius:12px;background:linear-gradient(110deg,#7c5cff,#22d3ee 50%,#f472b6);color:#fff;font-weight:700;text-decoration:none}
footer{margin-top:50px;text-align:center;color:#6f6a96;font-size:13px}footer a{color:#a39fc4}
"""

PAGES = {}


def page(slug, title, description, h1, lead, body, faq=None):
    PAGES[slug] = dict(title=title, description=description, h1=h1, lead=lead, body=body, faq=faq or [])


page("sade-sati", "Sade Sati: Meaning, Phases, Dates and Remedies (Vedic Astrology) – Astro Pulse",
     "What Sade Sati is, its three phases, which Moon signs are in Sade Sati now (Saturn in Pisces 2025–2027), Ashtama and Kantaka Shani, and practical remedies, with a check against your own chart.",
     "Sade Sati: Saturn's 7½-year transit over your Moon",
     "Sade Sati is the period when Saturn transits the 12th, 1st and 2nd signs from your natal Moon. It lasts about seven and a half years and is the most discussed transit in Vedic astrology.",
     """
<h2>The three phases</h2>
<table><tr><th>Phase</th><th>Saturn from your Moon</th><th>Typical themes</th></tr>
<tr><td>Rising (first)</td><td>12th sign</td><td>Expenses, sleep and rest, distant places, letting go of what no longer works</td></tr>
<tr><td>Peak (second)</td><td>Over the Moon sign</td><td>Pressure on the mind and body, responsibility, maturity, reality checks</td></tr>
<tr><td>Setting (third)</td><td>2nd sign</td><td>Family, finances, speech and food habits; consolidation of what was learned</td></tr></table>
<p>Each phase lasts roughly two and a half years, the time Saturn takes to cross one sign. Retrograde motion can make Saturn re-enter a sign, so the start and end dates are not always clean.</p>

<h2>Who is in Sade Sati now?</h2>
<p>Saturn entered sidereal <b>Pisces on 29 March 2025 (21:45 IST)</b>. It enters <b>Aries on 3 June 2027</b>, slips back into Pisces on 20 October 2027, and enters Aries for good on <b>23 February 2028</b>.</p>
<table><tr><th>Moon sign (Rashi)</th><th>Status while Saturn is in Pisces</th></tr>
<tr><td>Aquarius (Kumbha)</td><td>Sade Sati, setting phase</td></tr>
<tr><td>Pisces (Meena)</td><td>Sade Sati, peak phase</td></tr>
<tr><td>Aries (Mesha)</td><td>Sade Sati, rising phase</td></tr>
<tr><td>Leo (Simha)</td><td>Ashtama Shani (Saturn 8th from Moon)</td></tr>
<tr><td>Sagittarius (Dhanu)</td><td>Kantaka / Ardhashtama Shani (Saturn 4th from Moon)</td></tr>
<tr><td>Virgo (Kanya)</td><td>Kantaka Shani (Saturn 7th from Moon)</td></tr>
<tr><td>Gemini (Mithuna)</td><td>Kantaka Shani (Saturn 10th from Moon)</td></tr></table>
<p class="muted">Dates computed with the Swiss Ephemeris, Lahiri ayanamsa. Your Moon sign is the sidereal sign, which is usually one sign behind the Western "star sign" of the Moon.</p>

<h2>Why Sade Sati affects people differently</h2>
<p>The same Saturn transit can be productive for one person and exhausting for another. Classical texts and practising astrologers weigh:</p>
<ul>
<li><b>Saturn's role for your Lagna.</b> For Taurus and Libra ascendants Saturn is a Yogakaraka, and its transits are often constructive.</li>
<li><b>Ashtakavarga bindus.</b> If Saturn's own BAV in the transited sign is 4 or more, and the sign's SAV is 28 or more, the period is usually manageable.</li>
<li><b>Vedha and Vipareeta Vedha.</b> Other planets in specific houses from the Moon can block or soften Saturn's results.</li>
<li><b>Your running Dasha.</b> Transits deliver what the Dasha promises. Sade Sati during a strong benefic Dasha feels very different from one during a Saturn or Rahu period.</li>
<li><b>The Moon's strength.</b> A bright, well-placed natal Moon copes far better than a weak or afflicted one.</li>
</ul>

<h2>Practical remedies</h2>
<ul>
<li>Keep routines: sleep, work hours and exercise. Saturn rewards structure and punishes shortcuts.</li>
<li>Serve elders, workers and people with less; Saturn signifies them.</li>
<li>Chant the Shani mantra <i>"Om Sham Shanaishcharaya Namah"</i> or recite the Hanuman Chalisa on Saturdays.</li>
<li>Donate black sesame, mustard oil or iron items on Saturdays.</li>
<li>Avoid debt-fuelled risks and shortcuts in legal or tax matters during the peak phase.</li>
</ul>
""",
     [("How long does Sade Sati last?", "About seven and a half years: roughly two and a half years in each of the 12th, 1st and 2nd signs from the natal Moon."),
      ("Is Sade Sati always bad?", "No. Its results depend on Saturn's role for your Lagna, its Ashtakavarga bindus, Vedha, your running Dasha and the strength of your Moon. Many people achieve lasting success during Sade Sati."),
      ("When does Sade Sati end for Aquarius Moon?", "When Saturn leaves Pisces for Aries: first on 3 June 2027, and finally on 23 February 2028 after a retrograde return to Pisces.")])

page("saturn-transit", "Saturn Transit in Pisces 2025–2028: Effects by House (Vedic) – Astro Pulse",
     "Saturn (Shani) transit in sidereal Pisces from 29 March 2025 to 2027/2028: exact dates, results through each house from your Lagna and Moon, Ashtakavarga and remedies.",
     "Saturn transit: how Shani works through your houses",
     "Saturn spends about two and a half years in each sign, so its transits shape long chapters of life. It entered sidereal Pisces on 29 March 2025 and moves into Aries in 2027–2028.",
     """
<h2>Key dates (sidereal, Lahiri)</h2>
<table><tr><th>Event</th><th>Date and time (IST)</th></tr>
<tr><td>Saturn enters Pisces</td><td>29 Mar 2025, 21:45</td></tr>
<tr><td>Saturn enters Aries</td><td>3 Jun 2027, 05:28</td></tr>
<tr><td>Saturn back into Pisces (retrograde)</td><td>20 Oct 2027, 07:12</td></tr>
<tr><td>Saturn enters Aries again</td><td>23 Feb 2028, 19:23</td></tr></table>

<h2>Results by house from the Moon (classical Gochara)</h2>
<p>Classical texts count transits from the natal Moon. Saturn gives good results in the <b>3rd, 6th and 11th</b> from the Moon and tests you in the others, especially the 12th, 1st and 2nd (Sade Sati), the 4th and 8th (Dhaiya), and the 7th and 10th.</p>
<table><tr><th>House</th><th>Saturn's transit tends to bring</th></tr>
<tr><td>1st</td><td>Heavy responsibility, fatigue, slow and serious personal growth</td></tr>
<tr><td>2nd</td><td>Strain on savings and family; careful speech and diet</td></tr>
<tr><td>3rd</td><td>Courage, persistence and gains through effort (favourable)</td></tr>
<tr><td>4th</td><td>Domestic pressure, property and vehicle matters, mother's health</td></tr>
<tr><td>5th</td><td>Delays in children's matters, investments and creative work</td></tr>
<tr><td>6th</td><td>Victory over competition and illness, debts cleared (favourable)</td></tr>
<tr><td>7th</td><td>Tests in marriage and partnerships, travel strain</td></tr>
<tr><td>8th</td><td>Ashtama Shani: obstacles, hidden problems, health vigilance</td></tr>
<tr><td>9th</td><td>Tests of faith, father and fortune; long-distance effort</td></tr>
<tr><td>10th</td><td>Workload and career restructuring; results through discipline</td></tr>
<tr><td>11th</td><td>Steady gains, fulfilment of long-held goals (favourable)</td></tr>
<tr><td>12th</td><td>Expenses, isolation, foreign connections; start of Sade Sati</td></tr></table>

<h2>What decides your actual result</h2>
<p>House position is only the starting point. Astro Pulse also checks Saturn's Bhinnashtakavarga (BAV) bindus and the sign's SAV, the Kakshya Saturn is passing through, Vedha from other planets, the Jupiter–Saturn double transit, Saturn's functional role for your Lagna, its natal dignity and your running Dasha. That is why two people with the same Moon sign can have very different Saturn years.</p>
<h2>Remedies</h2>
<ul><li>Discipline, patience and honest work are Saturn's main remedy.</li>
<li>Mantra: <i>"Om Sham Shanaishcharaya Namah"</i>, 108 times on Saturdays.</li>
<li>Donate black sesame, mustard oil or blankets on Saturdays; serve the elderly.</li></ul>
""",
     [("How long does Saturn stay in one sign?", "About two and a half years. Retrograde loops can make it re-enter the previous sign for a few months."),
      ("When does Saturn enter Aries?", "On 3 June 2027 (sidereal, Lahiri), then it returns to Pisces on 20 October 2027 and enters Aries again on 23 February 2028.")])

page("jupiter-transit", "Jupiter Transit 2025–2028 (Vedic): Dates, Effects by House, Double Transit – Astro Pulse",
     "Jupiter (Guru) transit dates in the sidereal zodiac 2025–2028: Gemini, Cancer (exalted), Leo and Virgo. Effects through each house from your Moon and the Jupiter–Saturn double transit.",
     "Jupiter transit: when Guru opens doors",
     "Jupiter spends about a year in each sign and is the main planet of growth, wisdom, children and fortune. Its transit, combined with Saturn's, is the classic indicator of when major life events become ready to happen.",
     """
<h2>Jupiter's sign changes (sidereal, Lahiri, IST)</h2>
<table><tr><th>Jupiter enters</th><th>Date</th></tr>
<tr><td>Gemini</td><td>14 May 2025</td></tr>
<tr><td>Cancer (exaltation)</td><td>18 Oct 2025</td></tr>
<tr><td>Gemini (retrograde)</td><td>5 Dec 2025</td></tr>
<tr><td>Cancer</td><td>2 Jun 2026</td></tr>
<tr><td>Leo</td><td>31 Oct 2026</td></tr>
<tr><td>Cancer (retrograde)</td><td>25 Jan 2027</td></tr>
<tr><td>Leo</td><td>26 Jun 2027</td></tr>
<tr><td>Virgo</td><td>26 Nov 2027</td></tr>
<tr><td>Leo (retrograde)</td><td>28 Feb 2028</td></tr>
<tr><td>Virgo</td><td>24 Jul 2028</td></tr>
<tr><td>Libra</td><td>26 Dec 2028</td></tr></table>

<h2>Results by house from the Moon</h2>
<p>Classically Jupiter is favourable in the <b>2nd, 5th, 7th, 9th and 11th</b> from the natal Moon: income and family (2nd), children, learning and investments (5th), marriage and partnerships (7th), fortune, teachers and travel (9th) and gains and wishes fulfilled (11th). In the other houses its blessings are quieter or come with conditions. Each favourable position has a Vedha point; if another planet occupies it, the good result is blocked.</p>

<h2>The double transit</h2>
<p>A widely used rule says an event promised in the birth chart manifests when <b>both Jupiter and Saturn</b> influence the relevant house (by occupying it or aspecting it) from the Lagna or Moon, during a supporting Dasha. Jupiter aspects the 5th, 7th and 9th from itself; Saturn the 3rd, 7th and 10th. Astro Pulse checks this for every event it sends you.</p>
<h2>Remedies to strengthen Jupiter</h2>
<ul><li>Respect teachers and elders; study and teach.</li><li>Mantra: <i>"Om Brim Brihaspataye Namah"</i> on Thursdays.</li><li>Donate turmeric, yellow lentils or books on Thursdays.</li></ul>
""",
     [("Where is Jupiter now?", "Jupiter entered sidereal Leo on 31 October 2026, returns to Cancer on 25 January 2027 and re-enters Leo on 26 June 2027."),
      ("What is the Jupiter–Saturn double transit?", "When both Jupiter and Saturn occupy or aspect the same house from your Lagna or Moon, matters of that house become ready to manifest, especially in a supporting Dasha.")])

page("eclipses", "Solar and Lunar Eclipses 2026–2027 in Vedic Astrology (Grahan Dates) – Astro Pulse",
     "Surya and Chandra Grahan dates for 2026 and 2027 with sidereal signs, how eclipses affect your birth chart, and what to do and avoid.",
     "Eclipses (Grahan) and your birth chart",
     "Eclipses happen when the Sun and Moon meet near Rahu or Ketu. In Vedic astrology they are powerful triggers for the houses and natal planets they fall on, often marking turning points.",
     """
<h2>Eclipse dates 2026–2027 (IST, sidereal sign)</h2>
<table><tr><th>Date and time (IST)</th><th>Eclipse</th><th>Sign</th></tr>
<tr><td>17 Feb 2026, 17:41</td><td>Annular solar</td><td>Aquarius</td></tr>
<tr><td>3 Mar 2026, 17:03</td><td>Total lunar</td><td>Leo</td></tr>
<tr><td>12 Aug 2026, 23:15</td><td>Total solar</td><td>Cancer</td></tr>
<tr><td>28 Aug 2026, 09:42</td><td>Partial lunar</td><td>Aquarius</td></tr>
<tr><td>6 Feb 2027, 21:29</td><td>Annular solar</td><td>Capricorn</td></tr>
<tr><td>21 Feb 2027, 04:42</td><td>Penumbral lunar</td><td>Leo</td></tr>
<tr><td>18 Jul 2027, 21:33</td><td>Penumbral lunar</td><td>Capricorn</td></tr>
<tr><td>2 Aug 2027, 15:36</td><td>Total solar</td><td>Cancer</td></tr>
<tr><td>17 Aug 2027, 12:43</td><td>Penumbral lunar</td><td>Capricorn (29°49′, at the Aquarius cusp)</td></tr></table>
<p class="muted">Times are the moment of greatest eclipse, computed with the Swiss Ephemeris. Visibility depends on location; astrologically, an eclipse affects charts whether or not it is visible.</p>

<h2>How an eclipse affects your chart</h2>
<ul><li><b>The house it falls in</b> from your Lagna and Moon is shaken up: hidden issues surface and change is forced.</li>
<li><b>Natal planets within a few degrees</b> of the eclipse point are strongly activated, especially the Sun, Moon, Lagna lord and Dasha lords.</li>
<li><b>Eclipses on your Lagna–7th axis or on the Moon</b> are felt most personally.</li>
<li>Effects can show from a few weeks before to around six months after.</li></ul>
<h2>Traditional do's and don'ts</h2>
<ul><li>Avoid launching major ventures, signing important contracts or elective surgery within about three days of an eclipse.</li>
<li>Use the eclipse window for mantra, meditation, charity and reflection.</li>
<li>Pregnant women traditionally rest and avoid going out during the eclipse itself.</li></ul>
""",
     [("Do eclipses affect me if they are not visible where I live?", "In Vedic astrology the eclipse affects charts based on where it falls in the zodiac, so it matters even when not visible locally."),
      ("Which eclipses matter most for me?", "Those within a few degrees of your natal Sun, Moon, Lagna or Dasha lords, and those falling in your 1st, 4th, 7th or 10th house from Lagna or Moon.")])

page("vimshottari-dasha", "Vimshottari Dasha Explained: Mahadasha, Antardasha and Transits – Astro Pulse",
     "How the 120-year Vimshottari Dasha system works, the order and length of each Mahadasha, how Antardasha and Pratyantardasha divide it, and why transits deliver what the Dasha promises.",
     "Vimshottari Dasha: the clock of your chart",
     "Vimshottari is the main timing system of Vedic astrology. It divides a 120-year cycle among the nine grahas, starting from the nakshatra your Moon occupied at birth.",
     """
<h2>Order and length of the Mahadashas</h2>
<table><tr><th>Lord</th><th>Years</th><th>Lord</th><th>Years</th></tr>
<tr><td>Ketu</td><td>7</td><td>Rahu</td><td>18</td></tr>
<tr><td>Venus</td><td>20</td><td>Jupiter</td><td>16</td></tr>
<tr><td>Sun</td><td>6</td><td>Saturn</td><td>19</td></tr>
<tr><td>Moon</td><td>10</td><td>Mercury</td><td>17</td></tr>
<tr><td>Mars</td><td>7</td><td></td><td></td></tr></table>
<p>Your first Mahadasha is ruled by the lord of your birth nakshatra, and only the portion of it that the Moon had still to travel through that nakshatra remains at birth. Each Mahadasha is divided into nine Antardashas in the same order, beginning with its own lord, and each Antardasha into nine Pratyantardashas.</p>
<h2>Why Dasha and transit work together</h2>
<p>The Dasha shows <b>what</b> is promised now; transits show <b>when</b> it is triggered. A transit over a house or planet connected to your running Mahadasha and Antardasha lords produces concrete events; the same transit with no Dasha link is usually mild. Astro Pulse alerts you when a Dasha period changes and raises the severity of transits that involve your current Dasha lords.</p>
<h2>Reading a Dasha period</h2>
<ul><li>Which houses the lord rules and occupies for your Lagna, and whether it is a functional benefic or malefic.</li>
<li>Its dignity in D1 and D9, combustion, retrogression and aspects received.</li>
<li>Its relationship with the Antardasha lord (friend, enemy, mutual placement).</li>
<li>The transits of the Dasha lord itself and of Jupiter and Saturn over its natal position.</li></ul>
""",
     [("How long is the Vimshottari Dasha cycle?", "120 years, divided among the nine planets: Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7, Rahu 18, Jupiter 16, Saturn 19 and Mercury 17 years."),
      ("How is the first Dasha decided?", "By the nakshatra of the Moon at birth: its lord rules the first Mahadasha, and the balance depends on how far the Moon had travelled through that nakshatra.")])


def render(slug, d):
    others = "".join(f"<li><a href='./{s}.html'>{html.escape(p['h1'].split(':')[0])}</a></li>" for s, p in PAGES.items() if s != slug)
    faq_html = "".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q, a in d["faq"])
    url = f"{BASE}learn/{slug}.html"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": d["h1"], "description": d["description"], "url": url, "inLanguage": "en",
         "dateModified": TODAY, "author": {"@type": "Organization", "name": "Astro Pulse", "url": BASE},
         "publisher": {"@type": "Organization", "name": "Astro Pulse", "url": BASE}, "image": BASE + "og.png",
         "mainEntityOfPage": url},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Astro Pulse", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "Guides", "item": BASE + "learn/"},
            {"@type": "ListItem", "position": 3, "name": d["h1"].split(":")[0], "item": url}]}]
        + ([{"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                                               for q, a in d["faq"]]}] if d["faq"] else [])}
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(d['title'])}</title>
<meta name="description" content="{html.escape(d['description'])}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#05040f">
<meta property="og:type" content="article"><meta property="og:site_name" content="Astro Pulse">
<meta property="og:title" content="{html.escape(d['h1'])}"><meta property="og:description" content="{html.escape(d['description'])}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}og.png">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{BASE}og.png">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="./learn.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body><main>
<nav class="top"><a href="../">✦ Astro Pulse</a><a class="cta" href="../">Check my chart</a></nav>
<p class="crumbs"><a href="../">Astro Pulse</a> › <a href="./">Guides</a> › {html.escape(d['h1'].split(':')[0])}</p>
<article><h1>{html.escape(d['h1'])}</h1><p class="lead">{html.escape(d['lead'])}</p>
{d['body']}
{('<h2>Frequently asked questions</h2>' + faq_html) if faq_html else ''}
</article>
<div class="card cta-card"><b>See it for your own chart.</b> Astro Pulse reads this against your exact birth chart: the houses involved, your running Dasha and what to do. Your chart and first report are free; alerts before every event come with Astro Pulse Plus.<br><a class="btn" href="../">Check my chart →</a></div>
<div class="card"><h2 style="margin-top:0">More guides</h2><ul>{others}</ul></div>
<footer>Calculated with the Swiss Ephemeris, sidereal zodiac (Lahiri). Astrology describes tendencies, not certainties.<br><a href="../">Astro Pulse home</a></footer>
</main></body></html>
"""


def index_page():
    items = "".join(f"<li><a href='./{s}.html'><b>{html.escape(p['h1'])}</b></a><br><span class='muted'>{html.escape(p['description'])}</span></li>"
                    for s, p in PAGES.items())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vedic Astrology Transit Guides – Astro Pulse</title>
<meta name="description" content="Guides to Sade Sati, Saturn and Jupiter transits, eclipses and Vimshottari Dasha, with exact sidereal dates computed with the Swiss Ephemeris.">
<link rel="canonical" href="{BASE}learn/"><meta name="theme-color" content="#05040f">
<meta property="og:title" content="Vedic astrology transit guides"><meta property="og:image" content="{BASE}og.png">
<link rel="icon" href="../favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="./learn.css">
</head><body><main><nav class="top"><a href="../">✦ Astro Pulse</a><a class="cta" href="../">Check my chart</a></nav>
<h1>Vedic astrology transit guides</h1><p class="lead">Plain-language guides to the transits Astro Pulse tracks, with exact sidereal dates.</p>
<ul>{items}</ul><footer><a href="../">Astro Pulse home</a></footer></main></body></html>
"""


def main():
    out = ROOT / "learn"
    out.mkdir(parents=True, exist_ok=True)
    (out / "learn.css").write_text(CSS.strip() + "\n")
    for slug, d in PAGES.items():
        (out / f"{slug}.html").write_text(render(slug, d))
    (out / "index.html").write_text(index_page())
    urls = [(BASE, "1.0", "weekly"), (BASE + "learn/", "0.7", "monthly")] + [(f"{BASE}learn/{s}.html", "0.8", "monthly") for s in PAGES]
    sm = "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod><changefreq>{c}</changefreq><priority>{p}</priority></url>\n" for u, p, c in urls)
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')
    print("wrote", len(PAGES), "guides")


if __name__ == "__main__":
    main()
