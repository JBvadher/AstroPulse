"""Divisional charts (vargas) of Parashara's Shodashavarga scheme.

Every function takes a sidereal longitude and returns the 0-based sign of the
point in that varga. The default method for each varga is the traditional
Parashara rule (the same defaults as Jagannatha Hora / PyJHora):

D1 Rasi, D2 Hora (Sun's hora Leo, Moon's hora Cancer), D3 Drekkana (1st/5th/9th),
D4 Chaturthamsa (1st/4th/7th/10th), D7 Saptamsa (odd from the sign, even from the
7th), D9 Navamsa, D10 Dasamsa (odd from the sign, even from the 9th),
D12 Dwadasamsa (from the sign), D16 Shodasamsa (movable Aries, fixed Leo,
dual Sagittarius), D20 Vimsamsa (movable Aries, fixed Sagittarius, dual Leo),
D24 Chaturvimsamsa (odd from Leo, even from Cancer), D27 Bhamsa (fire Aries,
earth Cancer, air Libra, water Capricorn), D30 Trimsamsa (unequal Parashara
parts), D40 Khavedamsa (odd Aries, even Libra), D45 Akshavedamsa (movable Aries,
fixed Leo, dual Sagittarius), D60 Shashtyamsa (from the sign).
"""
from __future__ import annotations

from .constants import SIGNS

# What each varga is read for (BPHS ch. 6-7), used in the question dossier.
VARGA_THEMES = {
    1: "body and the whole life (Rasi)",
    2: "wealth and resources (Hora)",
    3: "siblings, courage and initiative (Drekkana)",
    4: "property, home and fixed assets (Chaturthamsa)",
    7: "children and progeny (Saptamsa)",
    9: "spouse, partners, dharma and the inner strength of every planet (Navamsa)",
    10: "career, status and actions in society (Dasamsa)",
    12: "parents and lineage (Dwadasamsa)",
    16: "vehicles, comforts and happiness (Shodasamsa)",
    20: "spiritual practice and worship (Vimsamsa)",
    24: "education, learning and knowledge (Chaturvimsamsa / Siddhamsa)",
    27: "physical and mental strength, stamina (Bhamsa)",
    30: "misfortunes, illness and hidden weaknesses (Trimsamsa)",
    40: "maternal legacy, auspicious and inauspicious effects (Khavedamsa)",
    45: "paternal legacy and character (Akshavedamsa)",
    60: "past karma; the finest test of every planet (Shashtyamsa)",
}
SHODASHAVARGA = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]
# Vimshopaka weights for the 16-varga scheme (BPHS), total 20.
VIMSHOPAKA_WEIGHTS = {1: 3.5, 2: 1, 3: 1, 4: 0.5, 7: 0.5, 9: 3, 10: 0.5, 12: 0.5, 16: 2, 20: 0.5,
                      24: 0.5, 27: 0.5, 30: 1, 40: 0.5, 45: 0.5, 60: 4}

_MOVABLE, _FIXED, _DUAL = 0, 1, 2


def _sign_deg(lon: float) -> tuple[int, float]:
    lon %= 360.0
    s = int(lon // 30)
    return s, lon - s * 30


def _part(deg: float, n: int) -> int:
    p = int(deg * n / 30.0)
    return min(p, n - 1)


def _odd(sign: int) -> bool:  # Aries, Gemini, ... (0-based even index)
    return sign % 2 == 0


def d1(lon: float) -> int:
    return _sign_deg(lon)[0]


def d2(lon: float) -> int:
    s, d = _sign_deg(lon)
    first = d < 15
    return 4 if (first == _odd(s)) else 3  # Leo = Sun's hora, Cancer = Moon's hora


def d3(lon: float) -> int:
    s, d = _sign_deg(lon)
    return (s + 4 * _part(d, 3)) % 12


def d4(lon: float) -> int:
    s, d = _sign_deg(lon)
    return (s + 3 * _part(d, 4)) % 12


def d7(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = s if _odd(s) else s + 6
    return (start + _part(d, 7)) % 12


def d9(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = {0: 0, 1: 9, 2: 6, 3: 3}[s % 4]  # fire Aries, earth Capricorn, air Libra, water Cancer
    return (start + _part(d, 9)) % 12


def d10(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = s if _odd(s) else s + 8
    return (start + _part(d, 10)) % 12


def d12(lon: float) -> int:
    s, d = _sign_deg(lon)
    return (s + _part(d, 12)) % 12


def d16(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = {_MOVABLE: 0, _FIXED: 4, _DUAL: 8}[s % 3]
    return (start + _part(d, 16)) % 12


def d20(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = {_MOVABLE: 0, _FIXED: 8, _DUAL: 4}[s % 3]
    return (start + _part(d, 20)) % 12


def d24(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = 4 if _odd(s) else 3
    return (start + _part(d, 24)) % 12


def d27(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = {0: 0, 1: 3, 2: 6, 3: 9}[s % 4]
    return (start + _part(d, 27)) % 12


_D30_ODD = [(5, 0), (10, 10), (18, 8), (25, 2), (30, 6)]    # Mars, Saturn, Jupiter, Mercury, Venus
_D30_EVEN = [(5, 1), (12, 5), (20, 11), (25, 9), (30, 7)]   # Venus, Mercury, Jupiter, Saturn, Mars


def d30(lon: float) -> int:
    s, d = _sign_deg(lon)
    for end, sign in (_D30_ODD if _odd(s) else _D30_EVEN):
        if d < end:
            return sign
    return (_D30_ODD if _odd(s) else _D30_EVEN)[-1][1]


def d40(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = 0 if _odd(s) else 6
    return (start + _part(d, 40)) % 12


def d45(lon: float) -> int:
    s, d = _sign_deg(lon)
    start = {_MOVABLE: 0, _FIXED: 4, _DUAL: 8}[s % 3]
    return (start + _part(d, 45)) % 12


def d60(lon: float) -> int:
    s, d = _sign_deg(lon)
    return (s + _part(d, 60)) % 12


VARGA_FUNCS = {1: d1, 2: d2, 3: d3, 4: d4, 7: d7, 9: d9, 10: d10, 12: d12, 16: d16, 20: d20,
               24: d24, 27: d27, 30: d30, 40: d40, 45: d45, 60: d60}


def varga_sign(lon: float, n: int) -> int:
    return VARGA_FUNCS[n](lon)


def varga_chart(longitudes: dict[str, float], asc: float, n: int) -> dict:
    """Signs and houses (from the varga Lagna) of every point in varga Dn."""
    lagna = varga_sign(asc, n)
    out = {"n": n, "lagna_sign": lagna, "lagna": SIGNS[lagna], "planets": {}}
    for p, lon in longitudes.items():
        s = varga_sign(lon, n)
        out["planets"][p] = {"sign_index": s, "sign": SIGNS[s], "house": (s - lagna) % 12 + 1}
    return out
