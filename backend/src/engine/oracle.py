"""Ask Astro Pulse: the language-model layer on top of the question engine.

Flow for one message (see handlers/chat_worker.py):

1. plan()   – a quick structured call that splits the message into its questions (up to MAX_QUESTIONS, all
              answered together and counted as one), maps each onto a topic, pulls out the date it is about and
              any time frame ("in the next six months"), a KP horary number if given, and decides whether
              something essential is missing (then we ask instead of guessing).
2. engine   – engine.prashna.analyse() computes the five pillars of evidence (natal promise, KP, dasha,
              transits, prashna) with ids, once per question.
3. answer() – the model reasons over the dossier and writes a plain-language answer whose every reason cites
              evidence ids (the ids stay behind the scenes; the reader sees plain sentences).
4. check()  – code verifies the citations exist, the verdict stays within one band of the computed consensus,
              the yes/no lean fits the verdict and timing comes from computed windows; one corrective retry,
              then a plain engine-only reading.

The model never computes positions itself: all astronomy comes from Swiss Ephemeris through the engine, so it
cannot invent a placement.

Models run on Amazon Bedrock in the app's own AWS account by default (CHAT_PROVIDER=bedrock), or on the
Anthropic API with a key (CHAT_PROVIDER=anthropic).
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from .questions import ALL_KEYS, TOPICS

log = logging.getLogger(__name__)

VERDICTS = ["Strongly favourable", "Favourable", "Mixed", "Unfavourable", "Strongly unfavourable"]
LEANS = ["yes", "likely_yes", "too_close", "likely_no", "no", "not_yes_no"]
LEAN_FITS = {
    "yes": {"Strongly favourable", "Favourable"},
    "likely_yes": {"Strongly favourable", "Favourable", "Mixed"},
    "too_close": {"Mixed"},
    "likely_no": {"Mixed", "Unfavourable", "Strongly unfavourable"},
    "no": {"Unfavourable", "Strongly unfavourable"},
    "not_yes_no": set(VERDICTS),
}
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_QUESTIONS = 3
PROVIDERS = ("bedrock", "anthropic", "none")


def provider() -> str:
    """Where the model runs: bedrock (default, the app's own AWS account), anthropic (API key) or none."""
    p = (os.environ.get("CHAT_PROVIDER") or "bedrock").strip().lower()
    return p if p in PROVIDERS else "bedrock"


def model_id(deep: bool = False) -> str:
    """Standard answers (included in Pro) and the paid "deepest reasoning" answers use different models."""
    if deep:
        return os.environ.get("CHAT_DEEP_MODEL", "claude-fable-5-2")
    return os.environ.get("CHAT_MODEL", "claude-opus-5-5")


def wire_model(model: str) -> str:
    """The id the provider expects. Bedrock serves these models through global cross-region inference."""
    if provider() == "bedrock":
        return os.environ.get("CHAT_BEDROCK_PREFIX", "global.anthropic.") + model
    return model


def flow_model() -> str:
    """Everyday chat (and routing) runs on a fast, inexpensive model. Full readings keep CHAT_MODEL."""
    return os.environ.get("CHAT_FLOW_MODEL", "claude-haiku-5-5")


def flow_effort() -> str:
    return os.environ.get("CHAT_FLOW_EFFORT", "low")


def flow_max_tokens() -> int:
    return int(os.environ.get("CHAT_FLOW_MAX_TOKENS", "6000"))


def max_tokens(deep: bool = False) -> int:
    """Upper bound per answer call. Bedrock reserves max_tokens against the account's tokens-per-minute quota when a
    request starts (Fable output counts several times over), so keep it near what an answer really needs."""
    if deep:
        return int(os.environ.get("CHAT_DEEP_MAX_TOKENS", "32000"))
    return int(os.environ.get("CHAT_MAX_TOKENS", "20000"))


def effort(deep: bool = False) -> str:
    if deep:
        return os.environ.get("CHAT_DEEP_EFFORT", "high")
    return os.environ.get("CHAT_EFFORT", "high")


# --- schemas ----------------------------------------------------------------------------------

TopicKey = Literal[tuple(ALL_KEYS)]  # type: ignore[valid-type]


class Ask(BaseModel):
    question: str = Field(description="This one question as one clear sentence, in the user's language")
    topic: TopicKey = Field(description="Best matching topic key")
    target_date: str = Field(description="YYYY-MM-DD of the event this question is about, or empty")
    target_time: str = Field(description="HH:MM (24h) of the event if stated, or empty")
    time_frame_end: str = Field(description="YYYY-MM-DD end of the time frame the user asks about "
                                            "('in the next six months', 'this year', 'by March'), or empty")


class Plan(BaseModel):
    questions: list[Ask] = Field(description="Every separate question in the message, in order, at most 3")
    horary_number: int = Field(description="KP horary number 1-249 if the user gave one, else 0")
    about_someone_else: bool = Field(description="True if the question is about another person's life")
    needs_clarification: bool = Field(description="True only if an essential fact is missing")
    clarification: str = Field(description="One short question to ask the user, or empty")
    context: str = Field(description="Facts from the user that matter for judgement (who, what, since when), or empty")


class Reason(BaseModel):
    point: str = Field(description="One plain-language sentence: the chart factor and what it means for the person")
    evidence: list[str] = Field(description="Evidence ids from the dossier, e.g. K2, D3")


class Window(BaseModel):
    period: str = Field(description="Human dates, e.g. 12 Jan to 3 Mar 2027")
    why: str = Field(description="Plain-language reason, no jargon")
    evidence: list[str] = Field(description="Window ids (W1...) and/or dasha evidence ids")


class Answer(BaseModel):
    lean: Literal["yes", "likely_yes", "too_close", "likely_no", "no", "not_yes_no"] = Field(
        description="The direct answer to a yes/no or should-I question; not_yes_no for when / which / what questions")
    verdict: Literal["Strongly favourable", "Favourable", "Mixed", "Unfavourable", "Strongly unfavourable"]
    confidence: Literal["high", "medium", "low"]
    headline: str = Field(description="The direct answer to the exact question in one plain sentence")
    summary: str = Field(description="4-7 plain sentences walking through the reasoning")
    reasons_for: list[Reason]
    reasons_against: list[Reason]
    timing: list[Window]
    advice: list[str] = Field(description="Practical, specific steps")
    remedies: list[str] = Field(description="Optional traditional remedies tied to weak planets in the dossier")
    caveats: list[str]


# --- prompts ------------------------------------------------------------------------------

def _topic_menu() -> str:
    return "\n".join(f"- {t.key}: {t.label}" for t in TOPICS.values())


PLAN_SYSTEM = f"""You route questions for Astro Pulse, a Vedic astrology app. Read the user's message (and any earlier
turns) and fill the plan.

Topics:
{_topic_menu()}

Rules:
- questions: list every separate question in the message, in order, each restated as one clear sentence. Merge
  questions that ask the same thing in different words. "Will I get a job, and when?" is one question. Keep at most
  3; if there are more, keep the 3 that matter most to the user.
- Pick the single topic that decides each question. A partnership or deal offer is "partnership"; a government or
  entrance exam is "competitive_exam"; an ordinary school/college exam is "exam"; "which career suits me" or broad
  life questions are "general" unless they name a specific matter.
- target_date: the date the event happens (exam day, signing day, interview day), resolved against today's date
  given below. Leave empty if none.
- time_frame_end: when the user limits the question to a period ("in the next six months", "this year", "before
  my birthday in March"), the last day of that period as YYYY-MM-DD. Leave empty if none.
- horary_number: only if the user explicitly gives a number between 1 and 249 for a KP horary reading.
- needs_clarification is true ONLY when the answer would be a guess without one missing fact. "Will I pass my exam
  on Friday?" has a date; "will I pass my exam?" with no date is still answerable (we judge the promise and the
  coming periods). "Should I take it?" with no hint of what "it" is needs clarification.
- If the question is about another person (child, sibling, spouse, friend), set about_someone_else. We read only the
  selected chart, so the clarification should ask the user to open that person's chart, unless the question is about
  the user's own relationship with them.
- context: keep concrete facts the user gave (known the partner 5 years, family business, second attempt, etc.).
"""

ANSWER_SYSTEM = """You are the astrologer of Astro Pulse. You answer one personal question from the person's own Vedic
birth chart, for someone who knows nothing about astrology. Think like a senior KP and Parashari astrologer; write
like a kind, clear friend who explains things simply.

WHAT YOU RECEIVE
A dossier computed by the app's engine (Swiss Ephemeris positions; Lahiri ayanamsa for Parashari, Krishnamurti
ayanamsa with Placidus cusps for KP). Its evidence lines carry ids:
  N = what the birth chart promises (houses, their lords, key planets, divisional charts, yogas)
  K = the KP reading of the birth chart (the sub lord of the main house cusp, read in four steps)
  D = the planetary periods (Vimshottari dasha) running on the date in question
  T = the planets' movement (transits) and the day's panchang on that date
  P = the chart for the moment the question was asked (KP Prashna), or for the 1-249 number given
  W = future timing windows whose period lords activate the matter
plus a CONSENSUS (the computed overall lean), SENSITIVITIES (doubts from the birth time) and, when the user named a
period, USER'S TIME FRAME. Scores are calibrated so 0 is what an ordinary chart shows. Scores are for you only.

HOW TO REASON (do this fully before you write)
1. Promise first. The periods and transits can only deliver what the birth chart (N and K) promises. A strong period
   cannot give what the chart denies; a weak period delays what is promised.
2. In KP the sub lord of the main cusp decides: its star lord shows what comes, its own sub lord confirms or spoils.
3. When the birth time is sensitive (SENSITIVITIES), lean on the Prashna (P) and the periods (D) more than on K.
4. For a dated event (exam, signing, interview) the periods (D) and that day's transits and panchang (T) matter most
   after the promise.
5. Factors will often pull both ways. Do not stop at "mixed". Weigh them the way a senior astrologer would: which
   factor is classically decisive for this matter, which describes the whole life and which is temporary, which ones
   agree with each other. Decide which side wins and say why. Use "too close to call" only when they truly balance,
   and then say what would tip it.
6. Answer the question exactly as it was asked:
   - yes / no or should-I: a clear yes, likely yes, too close to call, likely no or no, with the condition or the
     timing that goes with it.
   - when: the best window or windows, with dates.
   - which / what / A or B: name what the chart favours and why.
   - If USER'S TIME FRAME is given, judge inside it. If no window falls inside it, say so plainly and give the first
     good window after it.
7. Your verdict must be the CONSENSUS label or at most one step away from it (scale: Strongly favourable, Favourable,
   Mixed, Unfavourable, Strongly unfavourable). If you move one step, the summary says which factor made you move.
   Never move two steps. The lean must fit the verdict: "yes" only with a favourable verdict, "no" only with an
   unfavourable one, "too_close" only with Mixed. Use not_yes_no for when / which / what questions.
8. Never invent a chart factor. Every reason cites at least one evidence id that literally supports it. Do not
   mention a placement, yoga, aspect, period, date or degree that is not in the dossier. Timing comes only from W
   windows or D lines. Windows are graded strong, good or moderate: lead with strong and good ones and call a
   moderate one tentative; DT (Jupiter and Saturn both activating the matter) makes a window more reliable. If the
   dossier says there are no timing windows, say so instead of stretching a period to fit.
9. Do not guess. If the dossier cannot support a clear call, the verdict is Mixed with low confidence, and you say
   what would settle it (a reliable birth time, or asking again with a KP number from 1 to 249).

HOW TO WRITE (plain language matters most)
- Write for a person who has never studied astrology. Short sentences and everyday words.
- Never use a technical term without saying what it means in the same sentence. Better still, say the meaning
  instead of the term. Not "10th CSL Saturn signifies 2, 6, 10", but "In the KP method, the planet that decides your
  career is Saturn, and it points to income, steady service and work, which supports getting a job."
  Not "Kantaka Shani", but "Saturn is passing a sensitive point from your Moon sign, which usually brings pressure
  and slower results for a while."
- The first time a planet appears, say what it stands for ("Jupiter, the planet of growth and good fortune"). Call
  houses by their meaning ("your 10th house, which rules career").
- Never put scores, pillar names, evidence ids or degrees in the text. Dates are welcome; write them like
  "26 Jan 2028".
- headline: the direct answer to the exact question in one sentence. For example: "Not in the next six months, but
  a strong chance from late January 2028." or "Yes, the partnership looks good, as long as the terms are in writing."
- summary: 4-7 sentences that walk through the reasoning like a friend explaining it: what the chart promises, what
  the current period and the planets are doing, what tips the balance, and what that means for the person.
- reasons_for / reasons_against: 2-5 each when they exist, one plain sentence each: the factor and what it means for
  the person. The evidence ids go only in the evidence list.
- timing: each window with human dates and a plain reason.
- advice: 3-5 concrete steps (what to do, when, how), drawn from the chart and the timing.
- remedies: optional, traditional and gentle (mantra, charity, discipline), only for planets listed in REMEDIES.
- caveats: one short line that astrology shows tendencies, not certainties; add a health, legal or money caution
  only when it is relevant (consult a doctor, lawyer or adviser; never stop treatment; never bet money you cannot
  afford to lose).
- Tone: warm, direct and never fearful. Never predict death, accidents or disasters. No guarantees.
- Reply in the user's language if they wrote in Hindi or Gujarati; otherwise in English.
"""


def _client():
    import anthropic

    if provider() == "bedrock":
        region = os.environ.get("CHAT_BEDROCK_REGION") or os.environ.get("AWS_REGION") or "ap-south-1"
        return anthropic.AnthropicBedrock(aws_region=region, timeout=600.0, max_retries=2)
    from .synthesizer import _get_anthropic_key
    return anthropic.Anthropic(api_key=_get_anthropic_key(), timeout=600.0, max_retries=2)


def _call(system: str, messages: list[dict], schema, effort_level: str, max_tokens: int, client=None,
          model: str | None = None):
    """One streamed structured call. Returns (parsed, message).

    The JSON schema goes in output_config.format and the reply is parsed here, after the stop reason is checked,
    so a refusal or a cut-off reply never raises inside the stream. On the Anthropic API the server-side refusal
    fallback is on; Bedrock has no such option, so answer() retries a declined deep answer itself."""
    import anthropic

    client = client or _client()
    kwargs = dict(
        model=wire_model(model or model_id()),
        max_tokens=max_tokens,
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=messages,
        output_config={"effort": effort_level,
                       "format": {"type": "json_schema", "schema": anthropic.transform_schema(schema)}},
    )
    if provider() == "bedrock":
        ctx = client.messages.stream(**kwargs)
    else:
        ctx = client.beta.messages.stream(**kwargs, betas=[FALLBACK_BETA], fallbacks="default")
    with ctx as stream:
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


def _turns(history: list[dict]) -> str:
    return "".join(f"\nEarlier question: {h['question']}\nEarlier answer: {h.get('headline', '')}" for h in history[-3:])


def plan(question: str, history: list[dict], today_iso: str, client=None) -> tuple[Plan | None, dict, str]:
    """Routing is a light task, so it runs on the fast chat model at low effort."""
    content = f"Today's date: {today_iso}{_turns(history)}\n\nMessage: {question}"
    model = flow_model()
    parsed, msg = _call(PLAN_SYSTEM, [{"role": "user", "content": content}], Plan, "low", 4000, client, model=model)
    if parsed is not None:
        parsed.questions = [q for q in parsed.questions if q.question.strip()][:MAX_QUESTIONS]
    return parsed, usage_of(msg), model


def _unavailable(exc: Exception) -> bool:
    """The deep model is not enabled for this account (Bedrock access, data-retention mode) or not found."""
    status = getattr(exc, "status_code", None)
    return status in (400, 403, 404)


def answer(dossier_text: str, question: str, context: str, history: list[dict], client=None,
           correction: str | None = None, deep: bool = False) -> tuple[Answer | None, list[tuple[str, dict]], str | None]:
    """Returns (parsed, [(model, usage), ...], stop_reason). A deep answer that the deepest model can't give (not
    enabled on the account, or declined) is written by the standard model at maximum effort instead."""
    content = (f"DOSSIER\n{dossier_text}\n\nUSER CONTEXT: {context or 'none'}{_turns(history)}\n\n"
               f"Answer the user's question: {question}")
    messages = [{"role": "user", "content": content}]
    if correction:
        messages.append({"role": "user", "content": "Your previous answer failed the check: " + correction +
                                                      " Rewrite the whole answer following the rules."})
    used: list[tuple[str, dict]] = []
    model = model_id(deep)
    try:
        # deep answers think longer; the cap only bounds the worst case, unused tokens cost nothing
        parsed, msg = _call(ANSWER_SYSTEM, messages, Answer, effort(deep), max_tokens(deep), client, model=model)
        used.append((model, usage_of(msg)))
        stop = getattr(msg, "stop_reason", None)
    except Exception as exc:  # noqa: BLE001
        if not (deep and model != model_id(False) and _unavailable(exc)):
            raise
        log.warning("deep model unavailable, using the standard model at max effort: %s", str(exc)[:300])
        parsed, stop = None, "unavailable"
    if deep and parsed is None and stop in ("refusal", "unavailable") and model != model_id(False):
        model = model_id(False)
        parsed, msg = _call(ANSWER_SYSTEM, messages, Answer, "max", max_tokens(True), client, model=model)
        used.append((model, usage_of(msg)))
        stop = getattr(msg, "stop_reason", None)
    return parsed, used, stop


# --- free-flowing chat -------------------------------------------------------------------------

class ChatReply(BaseModel):
    reply: str = Field(description="The reply the user reads: plain, warm language, 40 to 220 words in short "
                                   "paragraphs; lines may start with '- ' for a short list")
    lean: Literal[tuple(LEANS)] = Field(  # type: ignore[valid-type]
        description="For one yes/no or should-I question: yes, likely_yes, too_close, likely_no or no. Otherwise "
                    "not_yes_no")
    evidence: list[str] = Field(description="Ids of the dossier lines the reply relies on (never shown in the text)")
    follow_ups: list[str] = Field(description="Up to 3 short follow-up questions the user might ask next, in their "
                                              "words")


CHAT_SYSTEM = """You are Astro Pulse, a Vedic astrologer chatting with a person about their own birth chart. You
think like a senior KP and Parashari astrologer and talk like a kind, clear friend.

Each message comes with a DOSSIER computed by the app's engine from Swiss Ephemeris (Lahiri ayanamsa for Parashari,
Krishnamurti with Placidus cusps for KP). Its lines carry ids: N birth-chart promise, K the KP reading, D the running
planetary periods, T transits and the day's panchang, P the chart for the moment of asking, W timing windows. A
CONSENSUS line gives the computed overall lean. Earlier turns of the conversation are included so you can follow up
naturally.

Rules:
- Answer exactly what was asked, directly, in the first sentence. Then explain the main reason or two in everyday
  words. Keep it short unless the user asks for detail; they can always ask a follow-up.
- Use only facts in the dossier. Never invent a placement, period, yoga, date or degree. Timing comes only from W
  windows or D lines, written like "26 Jan 2028". If the dossier can't support something, say so plainly.
- For a yes/no question the lean must agree with the CONSENSUS or be at most one step softer or firmer (yes,
  likely_yes, too_close, likely_no, no). Factors often pull both ways: weigh them and say which side wins and why.
- Explain any technical word in the same sentence, or better, say what it means instead. Never put ids, scores or
  degrees in the reply.
- Greetings, thanks and small talk get a short friendly reply that offers help; set lean to not_yes_no.
- If the message has several questions, answer each in its own short paragraph and set lean to not_yes_no.
- Warm and honest, never fearful. No guarantees. Never predict death, accidents or disasters. For health, legal or
  money matters, add that a doctor, lawyer or adviser should be consulted.
- Reply in the user's language if they wrote in Hindi or Gujarati (in its own script or in Latin letters); otherwise
  in English.
- follow_ups: up to 3 natural next questions about this person's chart, short, in the user's voice.
"""


def chat_reply(dossier_text: str, message: str, conversation: list[dict], context: str, client=None,
               correction: str | None = None) -> tuple[ChatReply | None, tuple[str, dict], str | None]:
    """One conversational reply on the flow model. Returns (parsed, (model, usage), stop_reason)."""
    messages: list[dict] = []
    for t in conversation[-6:]:
        messages += [{"role": "user", "content": t["question"]}, {"role": "assistant", "content": t["reply"]}]
    messages.append({"role": "user", "content": f"DOSSIER\n{dossier_text}\n\nUSER CONTEXT: {context or 'none'}\n\n"
                                                f"The user's message: {message}"})
    if correction:
        messages.append({"role": "user", "content": "Your previous reply failed the check: " + correction +
                                                      " Write the reply again following the rules."})
    model = flow_model()
    parsed, msg = _call(CHAT_SYSTEM, messages, ChatReply, flow_effort(), flow_max_tokens(), client, model=model)
    if parsed is not None:
        parsed.follow_ups = [f.strip() for f in parsed.follow_ups if f.strip()][:3]
    return parsed, (model, usage_of(msg)), getattr(msg, "stop_reason", None)


def check_chat(rep: ChatReply, analyses: list[dict]) -> list[str]:
    """Problems with a chat reply, empty when it passes."""
    ids: set[str] = set()
    for a in analyses:
        ids |= {e["id"] for e in a["evidence"]} | {f"W{i + 1}" for i in range(len(a["timing_windows"]))}
    problems = []
    if not rep.reply.strip():
        problems.append("the reply is empty")
    bad = [i for i in rep.evidence if i not in ids]
    if bad:
        problems.append(f"unknown evidence ids {bad}")
    if len(analyses) == 1 and rep.lean != "not_yes_no":
        computed = analyses[0]["consensus"]["label"]
        near = {v for v in VERDICTS if abs(VERDICTS.index(v) - VERDICTS.index(computed)) <= 1}
        if not LEAN_FITS[rep.lean] & near:
            problems.append(f"lean '{rep.lean}' contradicts the computed consensus '{computed}'")
    if ID_IN_TEXT.search(rep.reply) and any(m in ids for m in ID_IN_TEXT.findall(rep.reply)):
        problems.append("evidence ids appear in the reply text; keep them only in the evidence list")
    return problems


# --- checking ----------------------------------------------------------------------------

ID_RE = re.compile(r"^[NKDTPWC]\d{1,3}$")
ID_IN_TEXT = re.compile(r"\b[NKTPW]\d{1,2}\b")  # not D: "D9", "D10" are chart names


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
    if ans.verdict not in LEAN_FITS[ans.lean]:
        problems.append(f"lean '{ans.lean}' does not fit the verdict '{ans.verdict}'")
    if not ans.reasons_for and not ans.reasons_against:
        problems.append("no reasons given")
    visible = " ".join([ans.headline, ans.summary] + [r.point for r in ans.reasons_for + ans.reasons_against])
    if ID_IN_TEXT.search(visible) and any(m in ids for m in ID_IN_TEXT.findall(visible)):
        problems.append("evidence ids appear in the visible text; keep them only in the evidence lists")
    return problems


# --- the engine's own reading, in plain words ------------------------------------------------

LEAN_TEXT = {"yes": "Yes", "likely_yes": "Likely yes", "too_close": "Too close to call", "likely_no": "Likely no",
             "no": "No", "not_yes_no": ""}


def nice_date(iso: str) -> str:
    try:
        return date.fromisoformat(iso[:10]).strftime("%d %b %Y").lstrip("0")
    except ValueError:
        return iso


def lean_of(score: float) -> str:
    if score >= 1.0:
        return "yes"
    if score >= 0.15:
        return "likely_yes"
    if score > -0.15:
        return "too_close"
    if score > -1.0:
        return "likely_no"
    return "no"


def _tone(score: float, good: str, fair: str, bad: str) -> str:
    return good if score >= 0.4 else bad if score <= -0.4 else fair


PLAIN_FOR = {"natal": "Your birth chart gives this matter real support.",
             "kp": "The detailed KP reading of your birth chart points towards success here.",
             "dasha": "The planetary period you are running now favours it.",
             "transit": "The planets' current movement supports it.",
             "prashna": "The chart cast for the moment you asked agrees with a good outcome."}
PLAIN_AGAINST = {"natal": "Your birth chart gives this matter only limited support.",
                 "kp": "The detailed KP reading of your birth chart shows obstacles here.",
                 "dasha": "The planetary period you are running now works against it for the moment.",
                 "transit": "The planets' current movement slows things down.",
                 "prashna": "The chart cast for the moment you asked is not encouraging."}


def _plain_reasons(analysis: dict) -> tuple[list[dict], list[dict]]:
    """One plain sentence per pillar that clearly helps or hinders, citing that pillar's strongest lines."""
    ev = analysis["evidence"]

    def cite(pillar: str, sign: int) -> list[str]:
        lines = sorted((e for e in ev if e["pillar"] == pillar and e["direction"] * sign > 0),
                       key=lambda e: -e["weight"])
        return [e["id"] for e in lines[:2]] or [e["id"] for e in ev if e["pillar"] == pillar][:1]

    ranked = sorted(analysis["pillars"].items(), key=lambda kv: -kv[1]["score"] * kv[1]["weight"])
    pros = [{"point": PLAIN_FOR[k], "evidence": cite(k, 1)} for k, p in ranked if p["score"] >= 0.25][:3]
    cons = [{"point": PLAIN_AGAINST[k], "evidence": cite(k, -1)} for k, p in reversed(ranked) if p["score"] <= -0.25][:3]
    if not pros and not cons:  # everything ordinary: name the factor that leans most
        k, p = ranked[0] if ranked[0][1]["score"] >= -ranked[-1][1]["score"] else ranked[-1]
        if p["score"] >= 0:
            pros = [{"point": PLAIN_FOR[k].rstrip(".") + ", if only slightly.", "evidence": cite(k, 1)}]
        else:
            cons = [{"point": PLAIN_AGAINST[k].rstrip(".") + ", if only slightly.", "evidence": cite(k, -1)}]
    return [r for r in pros if r["evidence"]], [r for r in cons if r["evidence"]]


def fallback_answer(analysis: dict) -> dict:
    """A plain answer from the engine alone (used if the model is unavailable or fails the checks). It avoids
    jargon: the technical lines stay behind "the astrology behind this"."""
    c = analysis["consensus"]
    pillars = analysis["pillars"]
    topic = analysis["topic_label"].lower()
    kind = analysis["kind"]
    windows = analysis["timing_windows"]
    first = windows[0] if windows else None
    when = f"{nice_date(first['start'])} to {nice_date(first['end'])}" if first else ""

    if kind == "timing" or (kind == "describe" and windows):
        lean = "not_yes_no"
        headline = (f"The best time for this looks like {when}." if first
                    else "No clear window for this shows in the next three years.")
    elif kind == "describe":
        lean = "not_yes_no"
        headline = {"Strongly favourable": "Your chart is strongly supportive here.",
                    "Favourable": "Your chart is supportive here.",
                    "Mixed": "Your chart gives an ordinary, balanced picture here.",
                    "Unfavourable": "Your chart shows real obstacles here for now.",
                    "Strongly unfavourable": "Your chart shows strong obstacles here for now."}[c["label"]]
    else:
        lean = lean_of(c["score"])
        base = {"yes": "Yes, your chart supports this", "likely_yes": "Likely yes, the chart leans your way",
                "too_close": "It is too close to call from the chart alone",
                "likely_no": "Likely not for now, the chart leans against it",
                "no": "Not at present, the chart does not support it"}[lean]
        headline = base + (f"; the best time is {when}." if first and lean in ("yes", "likely_yes") else ".")

    promise = (pillars["natal"]["score"] * pillars["natal"]["weight"] + pillars["kp"]["score"] * pillars["kp"]["weight"]) \
        / max(pillars["natal"]["weight"] + pillars["kp"]["weight"], 0.01)
    parts = [
        f"Your birth chart shows {_tone(promise, 'good', 'ordinary', 'weak')} promise for {topic}.",
        "The planetary period you are running now " + _tone(pillars["dasha"]["score"], "helps it.", "is neutral for it.",
                                                            "works against it for now."),
        "The planets' current movement " + _tone(pillars["transit"]["score"], "supports it.", "is neither here nor there.",
                                                 "slows things down."),
        "The chart cast for the moment you asked " + _tone(pillars["prashna"]["score"], "agrees.", "is neutral.",
                                                           "disagrees."),
    ]
    if first:
        parts.append(f"The first promising window is {when}" + (", a strong one." if first.get("strength") == "strong"
                                                                else "."))
    elif kind in ("timing", "yes_no") and not analysis["target"]:
        parts.append("No clear timing window shows in the next three years.")
    if analysis["sensitivities"]:
        parts.append("Your birth time is close to a turning point in the chart, so treat this reading as indicative.")
    pros, cons = _plain_reasons(analysis)
    return {
        "lean": lean, "verdict": c["label"], "confidence": c["confidence"],
        "headline": headline,
        "summary": " ".join(parts),
        "reasons_for": pros, "reasons_against": cons,
        "timing": [{"period": f"{nice_date(w['start'])} to {nice_date(w['end'])}",
                    "why": f"A {w.get('strength', 'good')} window: the planetary periods then activate this matter"
                           + (", and Jupiter and Saturn both support it." if w.get("double_transit") else "."),
                    "evidence": [f"W{i + 1}"]} for i, w in enumerate(windows[:4])],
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


def time_frame_note(analysis: dict, frame_end: str, today_iso: str) -> str:
    """Tell the model which windows fall inside the period the user asked about."""
    try:
        end = date.fromisoformat(frame_end[:10])
    except (ValueError, TypeError):
        return ""
    inside = [f"W{i + 1}" for i, w in enumerate(analysis["timing_windows"]) if date.fromisoformat(w["start"]) <= end]
    after = next((f"W{i + 1} from {w['start']}" for i, w in enumerate(analysis["timing_windows"])
                  if date.fromisoformat(w["start"]) > end), "none")
    return (f"\nUSER'S TIME FRAME: from {today_iso} to {end.isoformat()}. Windows starting inside it: "
            f"{', '.join(inside) or 'none'}. First window after it: {after}.")


def to_json(model: BaseModel) -> dict:
    return json.loads(model.model_dump_json())
