"""Text-to-SQL call to an LLM (OpenAI or Gemini). Only the schema description, a few example pairs and
the user's question are sent to the provider; query results never leave the server.

Provider choice: LLM_PROVIDER=openai|gemini. When unset, OpenAI is used if OPENAI_API_KEY is set,
otherwise Gemini.
"""
import os
from functools import lru_cache

from pydantic import BaseModel

from . import registry

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5-mini")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
CHART_TYPES = ("number", "bar", "line", "table")


class SqlAnswer(BaseModel):
    in_scope: bool = True
    sql: str
    chart: str
    explanation: str
    follow_ups: list[str] = []


class _StrictAnswer(BaseModel):
    """Same fields without defaults: OpenAI structured outputs require every field to be required."""
    in_scope: bool
    sql: str
    chart: str
    explanation: str
    follow_ups: list[str]


class LLMError(RuntimeError):
    pass


def provider() -> str:
    chosen = os.getenv("LLM_PROVIDER", "").strip().lower()
    if chosen in ("openai", "gemini"):
        return chosen
    return "openai" if os.getenv("OPENAI_API_KEY") else "gemini"


def model_name() -> str:
    return OPENAI_MODEL if provider() == "openai" else GEMINI_MODEL


def enabled() -> bool:
    key = "OPENAI_API_KEY" if provider() == "openai" else "GEMINI_API_KEY"
    return bool(os.getenv(key))


SYSTEM = """You translate questions about an online learning platform (LMS) into ONE ClickHouse SQL query.

{schema}

Return JSON with:
- in_scope: true if the question is about the LMS data below, otherwise false (see SCOPE).
- sql: a single read-only ClickHouse SELECT (or WITH ... SELECT). No semicolon, no comments.
- chart: how to show the result. "number" for a single value; "bar" for a label + value per row
  (label first column, numeric value second); "line" for a time series (time first column, value second);
  "table" for anything else.
- explanation: one or two short sentences, in {language}, saying what the query measures and any
  assumption you made (e.g. which time zone or which definition of revenue). Do not invent numbers.
- follow_ups: when in scope, ALWAYS exactly 3 short follow-up questions in {language} (max 60 characters
  each) that a business user would naturally ask next and that CAN be answered from these tables, e.g. a
  breakdown by category, a comparison with an earlier period, or the top items. Empty list if out of scope.

SCOPE: you only answer questions about the LMS data stored in the tables above (students, courses,
categories, enrollments, payments, lessons, exams, certificates). Set in_scope to false, sql to an empty
string and chart to "table" when the question:
- is general knowledge, chit-chat, maths, coding help, the current date/time/weekday, weather, news, etc.,
  even if you could compute it with a SQL function such as now() or today();
- needs data that is not in these tables;
- asks for personal data (email, password, username) or to change/delete data.
Never guess. If unsure whether the data exists, set in_scope to false."""


def _system(lang: str) -> str:
    language = "English" if lang == "en" else "Vietnamese"
    return SYSTEM.format(schema=registry.schema_prompt(), language=language)


def _prompt(question: str, lang: str, previous: tuple[str, str] | None, exclude_id: str | None) -> str:
    parts = ["Examples of correct queries:"]
    q_key = "question_en" if lang == "en" else "question_vi"
    for t in registry.similar_templates(question, exclude_id=exclude_id):
        parts.append(f"Q: {t[q_key]}\nchart: {t['chart']}\nSQL:\n{t['sql'].strip()}")
    parts.append(f"Now answer this question.\nQ: {question}")
    if previous:
        bad_sql, error = previous
        parts.append(
            "Your previous attempt failed. Fix it and return a corrected query.\n"
            f"Previous SQL:\n{bad_sql}\nError:\n{error[:800]}"
        )
    return "\n\n".join(parts)


# ---------- OpenAI ----------

@lru_cache(maxsize=1)
def _openai():
    from openai import OpenAI  # lazy import: the dashboard runs without the package or a key

    return OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=60, max_retries=2)


def _ask_openai(system: str, user: str) -> SqlAnswer:
    kwargs = {}
    effort = os.getenv("OPENAI_REASONING_EFFORT", "low" if OPENAI_MODEL.startswith(("gpt-5", "o")) else "")
    if effort:
        kwargs["reasoning_effort"] = effort  # reasoning models: keep latency and cost down
    try:
        resp = _openai().chat.completions.parse(
            model=OPENAI_MODEL,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format=_StrictAnswer,
            **kwargs,
        )
    except Exception as exc:  # network, quota, bad key, unknown model ...
        raise LLMError(f"OpenAI request failed: {exc}") from exc
    msg = resp.choices[0].message
    if getattr(msg, "refusal", None):
        return SqlAnswer(in_scope=False, sql="", chart="table", explanation=msg.refusal)
    if msg.parsed is None:
        raise LLMError("OpenAI returned an unreadable answer.")
    return SqlAnswer(**msg.parsed.model_dump())


# ---------- Gemini ----------

@lru_cache(maxsize=1)
def _gemini():
    from google import genai

    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def _ask_gemini(system: str, user: str) -> SqlAnswer:
    from google.genai import types

    try:
        resp = _gemini().models.generate_content(
            model=GEMINI_MODEL,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_schema=SqlAnswer,
                temperature=0,
            ),
        )
    except Exception as exc:
        raise LLMError(f"Gemini request failed: {exc}") from exc
    if isinstance(resp.parsed, SqlAnswer):
        return resp.parsed
    try:
        return SqlAnswer.model_validate_json(resp.text or "")
    except Exception as exc:
        raise LLMError("Gemini returned an unreadable answer.") from exc


def generate_sql(question: str, lang: str, previous: tuple[str, str] | None = None,
                 exclude_id: str | None = None) -> SqlAnswer:
    """exclude_id keeps a template out of the few-shot examples (used by eval_ask.py to avoid leaking the answer)."""
    system, user = _system(lang), _prompt(question, lang, previous, exclude_id)
    answer = _ask_openai(system, user) if provider() == "openai" else _ask_gemini(system, user)
    if answer.chart not in CHART_TYPES:
        answer.chart = "table"
    return answer
