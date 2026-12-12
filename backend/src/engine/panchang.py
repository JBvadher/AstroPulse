"""Panchang and muhurta checks for a given moment and place.

* Tithi, nakshatra, yoga, karana and vara (the Vedic day runs sunrise to sunrise).
* Rahu kaal (one eighth of the daytime; Mon 2nd ... Sun 8th part).
* Tara bala and Chandra bala of the day for a native (Muhurta Chintamani).
* Nakshatra classes used to choose times: Kshipra/Laghu (light, quick: learning,
  exams, medicine), Mridu (soft: arts, friendships), Dhruva (fixed: long-term
  commitments, foundations, contracts), Chara (movable: travel, vehicles),
  Ugra (fierce), Mishra (mixed), Tikshna (sharp).
"""
from __future__ import annotations

from datetime import datetime

import swisseph as swe

from . import ephemeris as eph
from .constants import MOON, NAKSHATRAS, SIGNS, SUN

TITHIS = ["Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami", "Ashtami",
          "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima"]
YOGAS = ["Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti", "Shula",
         "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan",
         "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti"]
BAD_YOGAS = {"Vishkambha", "Atiganda", "Shula", "Ganda", "Vyaghata", "Vajra", "Vyatipata", "Parigha", "Vaidhriti"}
MOVABLE_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"]
VARA = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
VARA_LORD = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]
RAHU_KAAL_PART = {0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3, 6: 8}  # Python weekday -> 1-based eighth of the day

NAK_CLASS = {
    "Kshipra": {"Ashwini", "Pushya", "Hasta"},
    "Mridu": {"Mrigashira", "Chitra", "Anuradha", "Revati"},
    "Dhruva": {"Rohini", "Uttara Phalguni", "Uttara Ashadha", "Uttara Bhadrapada"},
    "Chara": {"Punarvasu", "Swati", "Shravana", "Dhanishta", "Shatabhisha"},
    "Ugra": {"Bharani", "Magha", "Purva Phalguni", "Purva Ashadha", "Purva Bhadrapada"},
    "Mishra": {"Krittika", "Vishakha"},
    "Tikshna": {"Ardra", "Ashlesha", "Jyeshtha", "Mula"},
}
CLASS_USE = {
    "Kshipra": "light and swift: learning, exams, trade, medicine, short trips",
    "Mridu": "soft: arts, friendships, romance, new clothes",
    "Dhruva": "fixed: long-term commitments, contracts, foundations, property",
    "Chara": "movable: travel, vehicles, starting journeys",
    "Ugra": "fierce: bold or destructive acts; avoid for auspicious starts",
    "Mishra": "mixed: routine work",
    "Tikshna": "sharp: separation, confrontation; avoid for auspicious starts",
}
TARAS = ["Janma", "Sampat", "Vipat", "Kshema", "Pratyak", "Sadhaka", "Naidhana", "Mitra", "Parama Mitra"]
GOOD_TARAS = {"Sampat", "Kshema", "Sadhaka", "Mitra", "Parama Mitra"}
CHANDRA_BALA_GOOD = {1, 3, 6, 7, 10, 11}
CHANDRA_BALA_BAD = {4, 8, 12}


def nak_class(name: str) -> str:
    for k, v in NAK_CLASS.items():
        if name in v:
            return k
    return "Mishra"


def _rise_set(jd: float, lat: float, lon: float) -> tuple[float | None, float | None]:
    """Sunrise at or before jd and the sunset after that sunrise (Hindu rising)."""
    flags = swe.BIT_HINDU_RISING
    try:
        res, t = swe.rise_trans(jd - 1.0, swe.SUN, swe.CALC_RISE | flags, (lon, lat, 0.0))
        if res != 0:
            return None, None
        rise = t[0]
        while True:
            res, t2 = swe.rise_trans(rise + 0.01, swe.SUN, swe.CALC_RISE | flags, (lon, lat, 0.0))
            if res != 0 or t2[0] > jd:
                break
            rise = t2[0]
        res, t3 = swe.rise_trans(rise, swe.SUN, swe.CALC_SET | flags, (lon, lat, 0.0))
        return rise, (t3[0] if res == 0 else None)
    except swe.Error:
        return None, None


def panchang(jd: float, lat: float, lon: float, tz, ayanamsa: str = eph.DEFAULT_AYANAMSA) -> dict:
    sun = eph.position(jd, SUN, ayanamsa)[0]
    moon = eph.position(jd, MOON, ayanamsa)[0]
    elong = (moon - sun) % 360.0
    t = int(elong // 12)                     # 0..29
    paksha = "Shukla" if t < 15 else "Krishna"
    tithi_name = TITHIS[t % 15] if t != 29 else "Amavasya"
    if t == 14:
        tithi_name = "Purnima"
    k = int(elong // 6)                      # 0..59 half-tithis
    if k == 0:
        karana = "Kimstughna"
    elif k >= 57:
        karana = ["Shakuni", "Chatushpada", "Naga"][k - 57]
    else:
        karana = MOVABLE_KARANAS[(k - 1) % 7]
    yoga = YOGAS[int(((sun + moon) % 360.0) * 27 // 360) % 27]
    nak = NAKSHATRAS[min(int(moon * 27 // 360), 26)]
    rise, sset = _rise_set(jd, lat, lon)
    vday_jd = rise if rise is not None else jd
    wd = eph.datetime_from_jd(vday_jd).astimezone(tz).weekday()
    rahu = None
    if rise is not None and sset is not None:
        part = (sset - rise) / 8.0
        n = RAHU_KAAL_PART[wd]
        a, b = rise + (n - 1) * part, rise + n * part
        rahu = {"start": eph.datetime_from_jd(a).astimezone(tz).isoformat(timespec="minutes"),
                "end": eph.datetime_from_jd(b).astimezone(tz).isoformat(timespec="minutes"),
                "now": a <= jd < b}
    tithi_num = t % 15 + 1
    rikta = tithi_num in (4, 9, 14)
    notes = []
    if rikta:
        notes.append(f"{tithi_name} is a Rikta (empty) tithi: avoided for new starts")
    if tithi_name == "Amavasya":
        notes.append("Amavasya (new Moon): low lunar strength, avoided for new starts")
    if karana == "Vishti":
        notes.append("Vishti (Bhadra) karana: avoided for auspicious work")
    if yoga in BAD_YOGAS:
        notes.append(f"{yoga} yoga is classed inauspicious for new beginnings")
    return {
        "tithi": f"{paksha} {tithi_name}", "tithi_number": t + 1, "paksha": paksha, "karana": karana, "yoga": yoga,
        "nakshatra": nak, "nakshatra_class": nak_class(nak), "nakshatra_use": CLASS_USE[nak_class(nak)],
        "moon_sign": SIGNS[int(moon // 30)], "vara": VARA[wd], "vara_lord": VARA_LORD[wd],
        "sunrise": eph.datetime_from_jd(rise).astimezone(tz).isoformat(timespec="minutes") if rise else None,
        "sunset": eph.datetime_from_jd(sset).astimezone(tz).isoformat(timespec="minutes") if sset else None,
        "rahu_kaal": rahu, "cautions": notes,
    }


def tara_bala(janma_nak_index: int, day_nak_index: int) -> dict:
    n = (day_nak_index - janma_nak_index) % 27
    name = TARAS[n % 9]
    return {"count": n + 1, "tara": name, "good": name in GOOD_TARAS}


def chandra_bala(natal_moon_sign: int, transit_moon_sign: int) -> dict:
    h = (transit_moon_sign - natal_moon_sign) % 12 + 1
    return {"house_from_moon": h, "good": h in CHANDRA_BALA_GOOD, "bad": h in CHANDRA_BALA_BAD}


def local_noon_jd(date_str: str, tz) -> float:
    y, m, d = (int(x) for x in date_str.split("-"))
    return eph.jd_from_datetime(datetime(y, m, d, 12, 0, tzinfo=tz))
