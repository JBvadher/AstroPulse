# Astro Pulse knowledge registry

Inventory of the sources the product relies on, with rights, versions, coverage and review gaps (directive section 4.1).
Nothing here asserts that a text is authoritative or free to reuse; a candidate becomes usable only after its rights
and edition are checked and recorded.

**Fields for every source:** ID · title · author or attribution · edition · translator · language · date ·
URL or bibliographic reference · chapter, verse or page used · access date · rights or licence · school ·
reliability notes · ingestion version. Unknown fields say "to verify", never a guess.

**Source hierarchy (directive):** 1) verified computational references; 2) primary texts in critical editions;
3) reputable scholarship; 4) documented practitioner interpretations; 5) low-confidence web material, excluded or
clearly marked. Schools are never silently merged; contradictions are recorded in section C.

Last updated: 2026-12-15. Ingestion version: none yet (no corpus has been ingested).

## A. In use today

| ID | Source | Used for | Version | Rights / licence | Notes |
|---|---|---|---|---|---|
| S-001 | Swiss Ephemeris (Astrodienst) through `pyswisseph` | Planet, node and house positions; eclipses; stations | `pyswisseph==2.10.3.2`; data files `sepl_18`, `semo_18`, `seas_18` (1800–2399) bundled in `backend/src/ephe` | AGPL-3.0 (package classifier) or the Swiss Ephemeris Professional License; choice still open (DECISIONS D-012) | Conventions: Lahiri ayanamsa, mean node by default, whole-sign houses plus Sripati bhava chalit, Vimshottari year of 365.25 days (README). Checked against published ayanamsa, ingress, station and eclipse values in `backend/tests` |
| S-002 | IANA time zone database through `tzdata`; coordinates to zone through `timezonefinder` | Historical time zones and offsets for birth times | `tzdata>=2026.1` (2026.6 installed locally); `timezonefinder==9.2.0` | tzdata package Apache-2.0; timezonefinder MIT (package metadata) | Handles local mean time before standard zones (Vivekananda test) and DST ambiguity warnings |
| S-003 | Photon geocoder by komoot (`photon.komoot.io`), OpenStreetMap data | Place search in the birth form (browser to komoot directly) | Public API, no version | OpenStreetMap data is under the ODbL, which needs attribution; komoot's usage terms to verify | Privacy: the place text a person types is sent to a third party. Attribution is not shown in the site yet (gap G-6) |
| S-004 | Classical rules written into the engine from general knowledge | Dignities, functional nature, yogas, Ashtakavarga, Vimshottari, Gochara with Vedha, Tara Bala, Murti Nirnaya, Sade Sati, KP star and sub lords, career rules (10th from Lagna and Moon in D9, Amatyakaraka, D10, KP 10th cusp), marriage and money rules | Code in `backend/src/engine`, `frontend/src/lib` | Methods are not copyrightable; no text was copied | No chapter or verse citations, no school labels per rule, no human review recorded (gaps G-1, G-5, G-7) |
| S-005 | Chaldean numerology conventions | Mulank (day of birth), Bhagyank (full date), name number, personal year | `frontend/src/lib/numerology.ts`, `numeroText.ts` | Own text | Conventions and planetary associations are not sourced yet (gap G-3, AP-17) |
| S-006 | Published birth data of public figures | Reference test charts (Indira Gandhi, Swami Vivekananda) | `backend/tests/test_natal.py` | Facts | Test comments say "widely published" without a specific source or reliability rating (gap G-4) |
| S-007 | Brihat Parashara Hora Shastra ch. 3 vv. 12-15 and 22 (planet roles, royal ranks, gunas); Phaladeepika (Mantreswara) ch. 2 (significations); the maxim "Rahu acts like Saturn, Ketu like Mars" | Planet lessons in each planet's voice (AP-22): character, tone and themes | `frontend/src/lib/planetVoice.ts` (2026-12-15) | Our own paraphrase of methods and symbolism; no translation quoted. Sanskrit verse checked at enjoylearningsanskrit.com (BPHS 3.12, accessed 2026-12-15); English readings consulted: R. Santhanam's BPHS translation (in copyright, not ingested) and V. Subrahmanya Sastri's Phaladeepika (2nd ed. 1950, wisdomlib; rights to verify) | BPHS edition and textual history not pinned (C-03); the nodes maxim's attribution varies; no expert review yet (G-7) |

## B. Research candidates (not ingested; rights to verify)

| ID | Work | Why it matters | Rights and edition notes |
|---|---|---|---|
| C-01 | Vedanga Jyotisha (attributed to Lagadha) | Origins: calendar and astronomy, not horoscopy; keeps later methods from being attributed to the Vedas | Sanskrit text not in copyright; modern critical editions and translations likely are. Edition to choose |
| C-02 | Vedic nakshatra lists and deities (Taittiriya Samhita and Brahmana) | Nakshatra names and deities at their earliest attestation | Sanskrit not in copyright; translations to verify. Character traits come from later texts and must be labelled so |
| C-03 | Brihat Parashara Hora Shastra | Core Parashari rules, dashas, vargas | The circulating text is a late compilation with variant editions; edition and textual history must be recorded. Modern English translations are in copyright |
| C-04 | Brihat Jataka (Varahamihira) | Early horoscopy; career rule used today (S-004) | Early 20th-century English translations exist; copyright status to verify per edition |
| C-05 | Phaladeepika (Mantreswara) | Yogas, transits, bhava results | Translations to verify |
| C-06 | Saravali (Kalyana Varma) | Planetary combinations | Modern translations in copyright |
| C-07 | Jataka Parijata (Vaidyanatha Dikshita) | Yogas, longevity, bhava results | Translations to verify |
| C-08 | Jaimini Upadesa Sutras and commentaries | Chara karakas (Amatyakaraka), Jaimini dashas | Schools and commentaries differ widely; record which is followed |
| C-09 | K. S. Krishnamurti, KP Readers | KP sub-lord theory and significators | In copyright; methods may be implemented, text may not be ingested without permission |
| C-10 | Cheiro, *Cheiro's Book of Numbers* (1926) | Chaldean numerology | Old enough that public-domain status is likely in many countries; verify for India and the edition used |
| C-11 | Modern Indian numerology practice (Mulank, Bhagyank) | Conventions that users expect | Practitioner material; provenance and quality to assess source by source |
| C-12 | Academic history of Jyotisha (for example David Pingree's studies of Sanskrit astral literature and the Yavanajataka) | Provenance, dating and transmission history | In copyright; cite, don't ingest |

## C. Gaps and contradictions

| ID | Gap | Linked IDs |
|---|---|---|
| G-1 | Engine rules have no chapter or verse citations or school labels | AP-16, AP-19, AP-20 |
| G-2 | No versioned corpus, ingestion pipeline or rule store; no retrieval | AP-20 |
| G-3 | Numerology conventions and texts are unsourced | AP-17 |
| G-4 | Reference-chart birth data lacks a cited source and reliability rating | AP-16 |
| G-5 | Contradictions between schools (for example KP and Parashari career indications) are not recorded | AP-16, AP-20 |
| G-6 | Geocoder: OpenStreetMap attribution missing; third-party processing of place text needs a privacy review | AP-03, directive section 6 |
| G-7 | No human review of high-impact rules (career, marriage timing, money) has been recorded | AP-16, AP-20 |
| G-8 | Swiss Ephemeris licence choice not made | D-012 |

## D. How to add a source

1. Add a row with every field above; write "to verify" where unknown.
2. Record rights before ingesting anything. Do not ingest full copyrighted translations without permission; respect
   site terms and robots rules.
3. Keep original terminology and note translation uncertainty.
4. Bump the ingestion version and record what changed in QUALITY_EVAL with the regression results.
