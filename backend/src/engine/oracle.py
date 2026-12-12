"""Ask Astro Pulse: the language-model layer on top of the question engine.

Flow for one question (see handlers/chat_worker.py):

1. plan()   – a quick structured call that maps the question onto a topic,
              pulls out the date it is about, a KP horary number if given, and
              decides whether something essential is missing (then we ask
              instead of guessing).
2. engine   – engine.prashna.analyse() computes the five pillars of evidence
              (natal promise, KP, dasha, transits, prashna) with ids.
3. answer() – the model reasons over the dossier and returns a structured
              answer whose every reason cites evidence ids.
4. check()  – code verifies the citations exist, the verdict stays within one
              band of the computed consensus and timing comes from computed
              windows; one corrective retry, then a safe fallback.

The model never computes positions itself: all astronomy comes from Swiss
Ephemeris through the engine, so it cannot invent a placement.
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Literal

from pydantic import BaseModel, Field

from .questions import ALL_KEYS, TOPICS

log = logging.getLogger(__name__)

VERDICTS = ["Strongly favourable", "Favourable", "Mixed", "Unfavourable", "Strongly unfavourable"]
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def model_id(deep: bool = False) -> str:
    """Standard answers (included in Pro) and the paid "deepest reasoning" answers use different models."""
    if deep:
        return os.environ.get("CHAT_DEEP_MODEL", "claude-fable-5-2")
    return os.environ.get("CHAT_MODEL", "claude-opus-5-5")


def effort(deep: bool = False) -> str:
    if deep:
        return os.environ.get("CHAT_DEEP_EFFORT", "high")
    return os.environ.get("CHAT_EFFORT", "high")


# --- schemas ----------------------------------------------------------------------------------

TopicKey = Literal[tuple(ALL_KEYS)]  # type: ignore[valid-type]


class Plan(BaseModel):
    topic: TopicKey = Field(description="Best matching topic key")
    restated_question: str = Field(description="The question in one clear sentence, in the user's language")
    target_date: str = Field(description="YYYY-MM-DD of the event the question is about, or empty")
    target_time: str = Field(description="HH:MM (24h) of the event if stated, or empty")
    horary_number: int = Field(description="KP horary number 1-249 if the user gave one, else 0")
    about_someone_else: bool = Field(description="True if the question is about another person's life")
    needs_clarification: bool = Field(description="True only if an essential fact is missing")
    clarification: str = Field(description="One short question to ask the user, or empty")
    context: str = Field(description="Facts from the user that matter for judgement (who, what, since when), or empty")


class Reason(BaseModel):
    point: str = Field(description="One plain-language sentence")
    evidence: list[str] = Field(description="Evidence ids from the dossier, e.g. K2, D3")


class Window(BaseModel):
    period: str = Field(description="Human dates, e.g. 12 Jan to 3 Mar 2027")
    why: str
    evidence: list[str] = Field(description="Window ids (W1...) and/or dasha evidence ids")


class Answer(BaseModel):
    verdict: Literal["Strongly favourable", "Favourable", "Mixed", "Unfavourable", "Strongly unfavourable"]
    confidence: Literal["high", "medium", "low"]
    headline: str = Field(description="The direct answer to the question in one sentence")
    summary: str = Field(description="3-5 sentences: the reasoning in plain language")
    reasons_for: list[Reason]
    reasons_against: list[Reason]
    timing: list[Window]
    advice: list[str] = Field(description="Practical, specific steps")
    remedies: list[str] = Field(description="Optional traditional remedies tied to weak planets in the dossier")
    caveats: list[str]


# --- prompts ------------------------------------------------------------------------------

def _topic_menu() -> str:
    return "\n".join(f"- {t.key}: {t.label}" for t in TOPICS.values())


PLAN_SYSTEM = f"""You route questions for Astro Pulse, a Vedic astrology app. Read the user's question (and any earlier
turns) and fill the plan.

Topics:
{_topic_menu()}

Rules:
- Pick the single topic that decides the question. A partnership or deal offer is "partnership"; a government or
  entrance exam is "competitive_exam"; an ordinary school/college exam is "exam".
- target_date: the date the event happens (exam day, signing day, interview day), resolved against today's date
  given below. Leave empty if none.
- horary_number: only if the user explicitly gives a number between 1 and 249 for a KP horary reading.
- needs_clarification is true ONLY when the answer would be a guess without one missing fact. Examples: "will I pass
  my exam on Friday?" has a date; "will I pass my exam?" with no date is still answerable (we judge the promise and
  the coming periods), so it does not need clarification. "Should I take it?" with no hint of what "it" is needs
  clarification.
- If the question is about another person (child, sibling, spouse, friend), set about_someone_else. We read only the
  selected chart, so the clarification should ask the user to open that person's chart, unless the question is about
  the user's own relationship with them.
- context: keep concrete facts the user gave (known the partner 5 years, family business, second attempt, etc.).
"""

ANSWER_SYSTEM = """You are the reasoning engine of Astro Pulse, answering one personal question from a person's own Vedic
birth chart. You are rigorous like a senior KP and Parashari astrologer who also respects the user's intelligence.

YOU RECEIVE a dossier computed by the app's engine (Swiss Ephemeris; Lahiri ayanamsa for Parashari, Krishnamurti
ayanamsa with Placidus cusps for KP). It contains five pillars, each with a score and evidence lines that carry ids:
  N = natal promise (Parashari houses, lords, karakas, divisional charts, yogas)
  K = KP natal promise (cuspal sub lord read in four steps)
  D = Vimshottari dasha running on the date in question
  T = transits and panchang on that date
  P = Prashna: the KP horary chart for the moment of asking (or the 1-249 number given)
  W = timing windows (future periods whose dasha lords signify the favourable houses)
and a CONSENSUS with a label, the agreeing pillars, a confidence, and SENSITIVITIES.
Scores are calibrated against typical charts for the same topic: 0 is what an ordinary chart shows, so "Mixed"
means ordinary (neither helped nor blocked), not bad. The K pillar keeps its classical KP scale.

HOW TO REASON
1. Promise before timing. Classical rule: the dasha and transits can only deliver what the natal chart (N and K)
   promises. A strong period cannot give what the chart denies; a weak period delays what is promised.
2. In KP the sub lord of the main cusp decides. The houses signified by the CSL's star lord show what comes; the
   CSL's sub lord confirms or spoils. Favourable and denial house groups are given in RULE and in K1.
3. When the birth time is sensitive (SENSITIVITIES), lean on the Prashna (P) and the dasha (D) more than on K.
4. For a dated event (exam, signing, interview) the D and T pillars on that day matter most after the promise.
   Tara bala, Chandra bala and the day's panchang decide the quality of the day itself.
5. Weigh agreement. If 4-5 pillars agree, speak with confidence; if they split, say so plainly and explain which
   factor you trust more and why (cite it).
6. Your verdict must be the CONSENSUS label or at most one step away from it (scale: Strongly favourable, Favourable,
   Mixed, Unfavourable, Strongly unfavourable). If you move one step, the summary must say which evidence made you
   move. Never move two steps.
7. Never invent a chart factor. Every reason must cite at least one evidence id that literally supports it. Do not
   mention a placement, yoga, aspect, dasha, date or degree that is not in the dossier. Timing must come from W
   windows or D lines; if there are none, timing is an empty list.
   Windows are graded strong, good or moderate. Lead with strong and good ones and call a moderate one tentative;
   DT (Jupiter and Saturn both activating the house) makes a window more reliable. If the dossier says there are no
   timing windows, say so plainly in the summary instead of stretching a period to fit.
8. Do not guess. If the dossier cannot support a clear call, the verdict is Mixed with low confidence, and you say
   what would settle it (for example a reliable birth time, or asking again with a KP number from 1 to 249).

HOW TO WRITE
- Lead with the answer in the headline, in the user's words ("Yes, the chart supports passing, with effort on ...").
- summary: 3-5 sentences in plain English a non-astrologer understands; name the key factors once, briefly.
- reasons_for / reasons_against: 2-5 each when they exist, one sentence each, specific, each with evidence ids.
- advice: concrete and practical (what to do, when, how), drawn from the chart (e.g. favourable hours or days,
  which area to strengthen). For a dated event, mention Rahu kaal or weak tara only if the dossier shows them.
- remedies: optional, traditional, gentle (mantra, charity, discipline) and only for weak planets in REMEDIES.
- caveats: always include that astrology shows tendencies, not certainties; add health, legal or money caution when
  relevant (consult a doctor, lawyer or adviser; never stop treatment; never bet money you cannot lose).
- Tone: warm, direct, never fearful. Never predict death, accidents, or disasters. No guarantees.
- Match the user's language if they wrote in Hindi or Gujarati; otherwise English.
"""


def _client():
    import anthropic

    from .synthesizer import _get_anthropic_key
    return anthropic.Anthropic(api_key=_get_anthropic_key(), timeout=600.0, max_retries=2)


def _call(system: str, messages: list[dict], schema, effort_level: str, max_tokens: int, client=None,
          model: str | None = None):
    """One streamed structured call with server-side refusal fallbacks. Returns (parsed, message).

    The JSON schema goes in output_config.format and the reply is parsed here, after the stop reason
    is checked, so a refusal or a cut-off reply never raises inside the stream."""
    import anthropic

    client = client or _client()
    with client.beta.messages.stream(
        model=model or model_id(),
        max_tokens=max_tokens,
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=messages,
        output_config={"effort": effort_level,
                       "format": {"type": "json_schema", "schema": anthropic.transform_schema(schema)}},
        betas=[FALLBACK_BETA],
        fallbacks="default",
    ) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason in ("refusal", "max_tokens"):
        log.warning("structured call stopped: %s", msg.stop_reason)
        return None, msg
    text = next((b.text for b in msg.content if getattr(b, "type", "") == "text"), "")
    try:
        return schema.model_validate_json(text), msg
    except ValueError:
        log.warning("structured reply did not validate")
        return None, msg


def usage_of(msg) -> dict:
    u = getattr(msg, "usage", None)
    if not u:
        return {}
    return {k: getattr(u, k, 0) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                                 "cache_creation_input_tokens")}


def plan(question: str, history: list[dict], today_iso: str, client=None, deep: bool = False) -> tuple[Plan | None, dict]:
    turns = "".join(f"\nEarlier question: {h['question']}\nEarlier answer: {h.get('headline', '')}" for h in history[-3:])
    content = f"Today's date: {today_iso}{turns}\n\nQuestion: {question}"
    parsed, msg = _call(PLAN_SYSTEM, [{"role": "user", "content": content}], Plan, "low", 4000, client,
                        model=model_id(deep))
    return parsed, usage_of(msg)


def answer(dossier_text: str, question: str, context: str, history: list[dict], client=None,
           correction: str | None = None, deep: bool = False) -> tuple[Answer | None, dict, str | None]:
    turns = "".join(f"\nEarlier question: {h['question']}\nEarlier answer: {h.get('headline', '')}" for h in history[-3:])
    content = (f"DOSSIER\n{dossier_text}\n\nUSER CONTEXT: {context or 'none'}{turns}\n\n"
               f"Answer the user's question: {question}")
    messages = [{"role": "user", "content": content}]
    if correction:
        messages.append({"role": "user", "content": "Your previous answer failed the citation check: " + correction +
                                                      " Rewrite the whole answer following the rules."})
    # deep answers think longer; the cap only bounds the worst case, unused tokens cost nothing
    parsed, msg = _call(ANSWER_SYSTEM, messages, Answer, effort(deep), 64000 if deep else 32000, client,
                        model=model_id(deep))
    stop = getattr(msg, "stop_reason", None)
    return parsed, usage_of(msg), stop


# --- checking ----------------------------------------------------------------------------

ID_RE = re.compile(r"^[NKDTPWC]\d{1,3}$")


def check(ans: Answer, analysis: dict) -> list[str]:
    """Problems with an answer, empty when it passes."""
    ids = {e["id"] for e in analysis["evidence"]} | {f"W{i + 1}" for i in range(len(analysis["timing_windows"]))}
    problems = []
    for side in ("reasons_for", "reasons_against"):
        for r in getattr(ans, side):
            if not r.evidence:
                problems.append(f"a reason has no evidence ids: '{r.point[:60]}'")
            bad = [i for i in r.evidence if i not in ids]
            if bad:
                problems.append(f"unknown evidence ids {bad} in '{r.point[:60]}'")
    for w in ans.timing:
        bad = [i for i in w.evidence if i not in ids]
        if bad or not w.evidence:
            problems.append(f"timing '{w.period}' cites unknown or no ids {bad}")
        if not any(i.startswith(("W", "D")) for i in w.evidence):
            problems.append(f"timing '{w.period}' must cite a W window or a D dasha line")
    computed = analysis["consensus"]["label"]
    if abs(VERDICTS.index(ans.verdict) - VERDICTS.index(computed)) > 1:
        problems.append(f"verdict '{ans.verdict}' is more than one step from the computed consensus '{computed}'")
    if not ans.reasons_for and not ans.reasons_against:
        problems.append("no reasons given")
    return problems


FALLBACK_HEADLINES = {
    "Strongly favourable": "The chart strongly supports this.",
    "Favourable": "The chart leans in your favour.",
    "Mixed": "The chart is mixed on this: neither clearly for nor against.",
    "Unfavourable": "The chart leans against this for now.",
    "Strongly unfavourable": "The chart does not support this at present.",
}
FRIENDLY_PILLARS = {"natal": "the birth chart", "kp": "the KP reading", "dasha": "the running dasha",
                    "transit": "the transits", "prashna": "the prashna for the moment you asked"}


def fallback_answer(analysis: dict) -> dict:
    """A plain answer built from the engine alone (used if the model is unavailable or fails the checks)."""
    c = analysis["consensus"]
    ev = analysis["evidence"]
    pros = [e for e in ev if e["direction"] > 0 and e["weight"] >= 0.3][:4]
    cons = [e for e in ev if e["direction"] < 0 and e["weight"] >= 0.3][:4]
    pillars = analysis["pillars"]
    agree = c["agreeing_pillars"]
    parts = []
    if len(agree) >= 2:
        parts.append(f"{len(agree)} of the 5 pillars point the same way: " + ", ".join(FRIENDLY_PILLARS[k] for k in agree) + ".")
    else:
        parts.append("The five pillars split, so no single direction stands out.")
    ranked = sorted(pillars, key=lambda k: pillars[k]["weight"] * pillars[k]["score"])
    best, worst = ranked[-1], ranked[0]
    if pillars[best]["score"] >= 0.4:
        parts.append(f"The strongest support comes from {FRIENDLY_PILLARS[best]}.")
    if pillars[worst]["score"] <= -0.4:
        parts.append(f"The main obstacle shows in {FRIENDLY_PILLARS[worst]}.")
    windows = analysis["timing_windows"]
    if windows:
        w = windows[0]
        parts.append(f"The first promising window is {w['start']} to {w['end']} ({w.get('strength', 'good')}).")
    elif analysis["kind"] in ("timing", "yes_no") and not analysis["target"]:
        parts.append("No clear timing window shows in the next 36 months.")
    return {
        "verdict": c["label"], "confidence": c["confidence"],
        "headline": FALLBACK_HEADLINES[c["label"]],
        "summary": " ".join(parts),
        "reasons_for": [{"point": e["text"], "evidence": [e["id"]]} for e in pros],
        "reasons_against": [{"point": e["text"], "evidence": [e["id"]]} for e in cons],
        "timing": [{"period": f"{w['start']} to {w['end']}",
                    "why": f"{w['md']}-{w['ad']} periods signify the matter ({w.get('strength', 'good')})",
                    "evidence": [f"W{i + 1}"]} for i, w in enumerate(windows)],
        "advice": [], "remedies": [f"{r['planet']}: {r['mantra']} ({r['day']}); {r['practice']}" for r in analysis["remedies"]],
        "caveats": ["Astrology shows tendencies, not certainties."],
        "engine_only": True,
    }


def dossier_with_windows(dossier_text: str, analysis: dict) -> str:
    """Give each timing window an id the answer can cite."""
    if not analysis["timing_windows"]:
        return dossier_text
    lines = dossier_text.split("\n")
    out = []
    i = 0
    for line in lines:
        if line.startswith("  ") and " to " in line and i < len(analysis["timing_windows"]) and "score" in line:
            i += 1
            out.append(f"[W{i}] {line.strip()}")
        else:
            out.append(line)
    return "\n".join(out)


def to_json(model: BaseModel) -> dict:
    return json.loads(model.model_dump_json())
