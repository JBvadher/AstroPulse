"""Static Jyotish reference tables used across the engine.

Conventions
-----------
* Signs are 0-indexed: 0 = Aries ... 11 = Pisces.
* Longitudes are sidereal degrees in [0, 360).
* Houses are 1-indexed (1 = Lagna).
"""

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
SIGNS_SANSKRIT = [
    "Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
    "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena",
]

# Planet keys used everywhere in the engine.
SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN, RAHU, KETU = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu",
)
PLANETS = [SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN, RAHU, KETU]
SEVEN_PLANETS = [SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN]
LAGNA = "Lagna"

SIGN_LORDS = [MARS, VENUS, MERCURY, MOON, SUN, MERCURY, VENUS, MARS, JUPITER, SATURN, SATURN, JUPITER]

# Element of each sign (fire/earth/air/water) and modality.
SIGN_ELEMENT = ["fire", "earth", "air", "water"] * 3
SIGN_MODALITY = ["movable", "fixed", "dual"] * 4

# Exaltation sign and exact degree within it. Debilitation is the opposite sign/degree.
EXALTATION = {
    SUN: (0, 10.0), MOON: (1, 3.0), MARS: (9, 28.0), MERCURY: (5, 15.0),
    JUPITER: (3, 5.0), VENUS: (11, 27.0), SATURN: (6, 20.0),
    # Nodes: the most widely used (BPHS-based) convention.
    RAHU: (1, 20.0), KETU: (7, 20.0),
}
DEBILITATION = {p: ((s + 6) % 12, d) for p, (s, d) in EXALTATION.items()}

OWN_SIGNS = {
    SUN: [4], MOON: [3], MARS: [0, 7], MERCURY: [2, 5], JUPITER: [8, 11],
    VENUS: [1, 6], SATURN: [9, 10], RAHU: [10], KETU: [7],
}
# Moolatrikona sign and degree range.
MOOLATRIKONA = {
    SUN: (4, 0, 20), MOON: (1, 3, 30), MARS: (0, 0, 12), MERCURY: (5, 15, 20),
    JUPITER: (8, 0, 10), VENUS: (6, 0, 15), SATURN: (10, 0, 20),
}

# Naisargika (natural) friendships.
NATURAL_FRIENDS = {
    SUN: {MOON, MARS, JUPITER}, MOON: {SUN, MERCURY}, MARS: {SUN, MOON, JUPITER},
    MERCURY: {SUN, VENUS}, JUPITER: {SUN, MOON, MARS}, VENUS: {MERCURY, SATURN},
    SATURN: {MERCURY, VENUS},
}
NATURAL_ENEMIES = {
    SUN: {VENUS, SATURN}, MOON: set(), MARS: {MERCURY}, MERCURY: {MOON},
    JUPITER: {MERCURY, VENUS}, VENUS: {SUN, MOON}, SATURN: {SUN, MOON, MARS},
}

NATURAL_BENEFICS = {JUPITER, VENUS, MERCURY, MOON}
NATURAL_MALEFICS = {SUN, MARS, SATURN, RAHU, KETU}

# --- Nakshatras -------------------------------------------------------------
NAKSHATRA_SPAN = 360.0 / 27.0  # 13°20'
PADA_SPAN = NAKSHATRA_SPAN / 4.0  # 3°20'
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu",
    "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta",
    "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha",
    "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati",
]

# --- Vimshottari -------------------------------------------------------------
DASHA_ORDER = [KETU, VENUS, SUN, MOON, MARS, RAHU, JUPITER, SATURN, MERCURY]
DASHA_YEARS = {KETU: 7, VENUS: 20, SUN: 6, MOON: 10, MARS: 7, RAHU: 18, JUPITER: 16, SATURN: 19, MERCURY: 17}
NAKSHATRA_LORDS = [DASHA_ORDER[i % 9] for i in range(27)]
VIMSHOTTARI_TOTAL_YEARS = 120

# --- Combustion orbs (Surya Siddhanta / common usage) -------------------------
COMBUSTION_ORB = {MOON: 12.0, MARS: 17.0, MERCURY: 14.0, JUPITER: 11.0, VENUS: 10.0, SATURN: 15.0}
COMBUSTION_ORB_RETRO = {MERCURY: 12.0, VENUS: 8.0}

# --- Ashtakavarga (BPHS) -----------------------------------------------------
# For each planet's Bhinnashtakavarga: contributor -> houses (counted from the
# contributor's sign) in which it donates a bindu.
ASHTAKAVARGA_RULES = {
    SUN: {
        SUN: [1, 2, 4, 7, 8, 9, 10, 11], MOON: [3, 6, 10, 11], MARS: [1, 2, 4, 7, 8, 9, 10, 11],
        MERCURY: [3, 5, 6, 9, 10, 11, 12], JUPITER: [5, 6, 9, 11], VENUS: [6, 7, 12],
        SATURN: [1, 2, 4, 7, 8, 9, 10, 11], LAGNA: [3, 4, 6, 10, 11, 12],
    },
    MOON: {
        SUN: [3, 6, 7, 8, 10, 11], MOON: [1, 3, 6, 7, 10, 11], MARS: [2, 3, 5, 6, 9, 10, 11],
        MERCURY: [1, 3, 4, 5, 7, 8, 10, 11], JUPITER: [1, 4, 7, 8, 10, 11, 12],
        VENUS: [3, 4, 5, 7, 9, 10, 11], SATURN: [3, 5, 6, 11], LAGNA: [3, 6, 10, 11],
    },
    MARS: {
        SUN: [3, 5, 6, 10, 11], MOON: [3, 6, 11], MARS: [1, 2, 4, 7, 8, 10, 11],
        MERCURY: [3, 5, 6, 11], JUPITER: [6, 10, 11, 12], VENUS: [6, 8, 11, 12],
        SATURN: [1, 4, 7, 8, 9, 10, 11], LAGNA: [1, 3, 6, 10, 11],
    },
    MERCURY: {
        SUN: [5, 6, 9, 11, 12], MOON: [2, 4, 6, 8, 10, 11], MARS: [1, 2, 4, 7, 8, 9, 10, 11],
        MERCURY: [1, 3, 5, 6, 9, 10, 11, 12], JUPITER: [6, 8, 11, 12],
        VENUS: [1, 2, 3, 4, 5, 8, 9, 11], SATURN: [1, 2, 4, 7, 8, 9, 10, 11],
        LAGNA: [1, 2, 4, 6, 8, 10, 11],
    },
    JUPITER: {
        SUN: [1, 2, 3, 4, 7, 8, 9, 10, 11], MOON: [2, 5, 7, 9, 11], MARS: [1, 2, 4, 7, 8, 10, 11],
        MERCURY: [1, 2, 4, 5, 6, 9, 10, 11], JUPITER: [1, 2, 3, 4, 7, 8, 10, 11],
        VENUS: [2, 5, 6, 9, 10, 11], SATURN: [3, 5, 6, 12], LAGNA: [1, 2, 4, 5, 6, 7, 9, 10, 11],
    },
    VENUS: {
        SUN: [8, 11, 12], MOON: [1, 2, 3, 4, 5, 8, 9, 11, 12], MARS: [3, 5, 6, 9, 11, 12],
        MERCURY: [3, 5, 6, 9, 11], JUPITER: [5, 8, 9, 10, 11], VENUS: [1, 2, 3, 4, 5, 8, 9, 10, 11],
        SATURN: [3, 4, 5, 8, 9, 10, 11], LAGNA: [1, 2, 3, 4, 5, 8, 9, 11],
    },
    SATURN: {
        SUN: [1, 2, 4, 7, 8, 10, 11], MOON: [3, 6, 11], MARS: [3, 5, 6, 10, 11, 12],
        MERCURY: [6, 8, 9, 10, 11, 12], JUPITER: [5, 6, 11, 12], VENUS: [6, 11, 12],
        SATURN: [3, 5, 6, 11], LAGNA: [1, 3, 4, 6, 10, 11],
    },
}
BAV_TOTALS = {SUN: 48, MOON: 49, MARS: 39, MERCURY: 54, JUPITER: 56, VENUS: 52, SATURN: 39}
SAV_TOTAL = 337

# Kakshya (3°45' slices of each sign) lords, in order from 0°.
KAKSHYA_LORDS = [SATURN, JUPITER, MARS, SUN, VENUS, MERCURY, MOON, LAGNA]
KAKSHYA_SPAN = 30.0 / 8.0

# Pushkara bhaga: one especially auspicious degree in each sign (common list).
PUSHKARA_BHAGA = [21, 14, 18, 8, 19, 9, 24, 11, 23, 14, 19, 9]

# --- Parashari special aspects (counted as houses from the planet) ----------
GRAHA_DRISHTI = {
    SUN: [7], MOON: [7], MERCURY: [7], VENUS: [7],
    MARS: [4, 7, 8], JUPITER: [5, 7, 9], SATURN: [3, 7, 10],
    RAHU: [5, 7, 9], KETU: [5, 7, 9],
}

# --- Significations used by the deterministic report writer --------------
HOUSE_THEMES = {
    1: "self, body, vitality, overall direction",
    2: "family, accumulated wealth, speech, food",
    3: "courage, initiative, siblings, short journeys, communication",
    4: "home, mother, property, vehicles, inner peace",
    5: "intelligence, children, creativity, speculation, mantra",
    6: "debts, disease, enemies, competition, service",
    7: "spouse, partnerships, contracts, public dealings",
    8: "sudden events, longevity, hidden matters, inheritance, research",
    9: "fortune, dharma, father, teachers, long journeys",
    10: "career, status, authority, karma in the world",
    11: "gains, income, networks, fulfilment of desires",
    12: "expenses, losses, foreign lands, sleep, liberation",
}
PLANET_THEMES = {
    SUN: "authority, father, government, vitality, self-confidence",
    MOON: "mind, emotions, mother, public, fluids and sleep",
    MARS: "energy, courage, property, siblings, surgery, conflict",
    MERCURY: "intellect, commerce, communication, analysis, skin and nerves",
    JUPITER: "wisdom, wealth, children, teachers, expansion, grace",
    VENUS: "relationships, comforts, art, luxury, vehicles, reproductive health",
    SATURN: "discipline, delay, labour, longevity, structure, karmic debts",
    RAHU: "obsession, foreign things, technology, sudden rise, illusion",
    KETU: "detachment, spirituality, loss, research, sudden cuts",
}
REMEDIES = {
    SUN: {"mantra": "Om Hraam Hreem Hraum Sah Suryaya Namah", "day": "Sunday",
          "daana": "wheat, jaggery or copper to someone in need", "practice": "Surya arghya at sunrise; respect father and mentors"},
    MOON: {"mantra": "Om Shraam Shreem Shraum Sah Chandraya Namah", "day": "Monday",
           "daana": "rice, milk or white cloth", "practice": "regular sleep, time near water, care for mother"},
    MARS: {"mantra": "Om Kraam Kreem Kraum Sah Bhaumaya Namah", "day": "Tuesday",
           "daana": "red lentils (masoor) or blood donation", "practice": "physical exercise to discharge aggression; Hanuman Chalisa"},
    MERCURY: {"mantra": "Om Braam Breem Braum Sah Budhaya Namah", "day": "Wednesday",
              "daana": "green moong or educational material", "practice": "double-check contracts and messages; Vishnu Sahasranama"},
    JUPITER: {"mantra": "Om Graam Greem Graum Sah Gurave Namah", "day": "Thursday",
              "daana": "chana dal, turmeric or books to students", "practice": "honour teachers; keep promises; study scripture"},
    VENUS: {"mantra": "Om Draam Dreem Draum Sah Shukraya Namah", "day": "Friday",
            "daana": "white sweets, rice or perfume to women in need", "practice": "keep relationships clean and courteous; Lakshmi worship"},
    SATURN: {"mantra": "Om Praam Preem Praum Sah Shanaischaraya Namah", "day": "Saturday",
             "daana": "black sesame, mustard oil or iron; serve labourers and elders", "practice": "patience, punctuality and honest hard work"},
    RAHU: {"mantra": "Om Bhraam Bhreem Bhraum Sah Rahave Namah", "day": "Saturday",
           "daana": "blankets, black gram or coconut", "practice": "avoid intoxicants and shortcuts; Durga worship"},
    KETU: {"mantra": "Om Sraam Sreem Sraum Sah Ketave Namah", "day": "Tuesday",
           "daana": "multicoloured blanket or feed dogs", "practice": "meditation, detachment from outcomes; Ganesha worship"},
}
