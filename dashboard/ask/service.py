"""Question -> LLM SQL -> guard -> ClickHouse -> JSON for the UI, with one self-correction retry.

Every answer carries a `trace` (what context was retrieved, how long each step took, what the guard said)
so the UI can show the user exactly how the answer was produced.
"""
import time
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from . import llm, registry, sql_guard

MAX_ATTEMPTS = 2

# runner(sql, settings) -> (column_names, rows). Injected by app.py so this module has no ClickHouse client.
Runner = Callable[[str, dict], tuple[list[str], list[tuple]]]


class AskError(RuntimeError):
    def __init__(self, message: str, sql: str = "", attempts: int = 0, trace: list | None = None):
        super().__init__(message)
        self.sql, self.attempts, self.trace = sql, attempts, trace or []


def _jsonable(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat(sep=" ") if isinstance(v, datetime) else v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, UUID):
        return str(v)
    return v


OUT_OF_SCOPE = {
    "vi": "Câu hỏi này nằm ngoài phạm vi dữ liệu LMS nên tôi không biết câu trả lời. "
          "Hãy hỏi về học viên, khóa học, doanh thu, thanh toán, bài thi hoặc chứng chỉ.",
    "en": "This question is outside the scope of the LMS data, so I don't know the answer. "
          "Ask about students, courses, revenue, payments, exams or certificates.",
}


def _ms(t0: float) -> int:
    return round((time.perf_counter() - t0) * 1000)


def out_of_scope(lang: str, attempts: int = 0, trace: list | None = None, layer: int = 1) -> dict:
    return {"status": "out_of_scope", "sql": "", "columns": [], "rows": [], "chart": "table",
            "explanation": OUT_OF_SCOPE["en" if lang == "en" else "vi"], "attempts": attempts,
            "follow_ups": [], "scope_layer": layer, "trace": trace or [], "model": llm.model_name()}


def ask(question: str, lang: str, run: Runner, exclude_id: str | None = None) -> dict:
    started = time.perf_counter()
    trace: list[dict] = []

    # Layer 1: no LMS keyword at all -> answer "out of scope" without spending an LLM call.
    if not registry.in_domain(question):
        trace.append({"step": "scope", "ok": False, "ms": _ms(started)})
        return out_of_scope(lang, trace=trace, layer=1)
    trace.append({"step": "scope", "ok": True, "ms": _ms(started)})

    t = time.perf_counter()
    examples = registry.similar_templates(question, exclude_id=exclude_id)
    q_key = "question_en" if lang == "en" else "question_vi"
    trace.append({"step": "retrieve", "ok": True, "ms": _ms(t), "examples": [e[q_key] for e in examples]})

    previous = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        t = time.perf_counter()
        answer = llm.generate_sql(question, lang, previous, exclude_id)
        trace.append({"step": "llm", "ok": True, "ms": _ms(t), "attempt": attempt, "model": llm.model_name()})

        # Layer 2: the model itself says the question is not about the data.
        if not answer.in_scope or not answer.sql.strip():
            return out_of_scope(lang, attempt, trace, layer=2)

        t = time.perf_counter()
        try:
            sql = sql_guard.check(answer.sql)
        except sql_guard.NoLmsTable:
            # Layer 3: SQL like SELECT toDayOfWeek(today()) answers a general question, not an LMS one.
            trace.append({"step": "guard", "ok": False, "ms": _ms(t), "error": "no LMS table"})
            return out_of_scope(lang, attempt, trace, layer=3)
        except sql_guard.GuardError as exc:
            trace.append({"step": "guard", "ok": False, "ms": _ms(t), "error": str(exc)})
            previous = (answer.sql, f"Rejected by safety check: {exc}")
            continue
        trace.append({"step": "guard", "ok": True, "ms": _ms(t)})

        t = time.perf_counter()
        try:
            columns, rows = run(sql, sql_guard.QUERY_SETTINGS)
        except Exception as exc:  # ClickHouse syntax / unknown column / timeout
            trace.append({"step": "query", "ok": False, "ms": _ms(t), "error": str(exc)[:300]})
            previous = (answer.sql, f"ClickHouse error: {exc}")
            continue
        trace.append({"step": "query", "ok": True, "ms": _ms(t), "rows": len(rows)})

        return {
            "status": "ok",
            "sql": sql,
            "columns": list(columns),
            "rows": [[_jsonable(v) for v in r] for r in rows],
            "chart": answer.chart,
            "explanation": answer.explanation,
            "follow_ups": [f.strip() for f in answer.follow_ups if f.strip()][:3],
            "attempts": attempt,
            "model": llm.model_name(),
            "total_ms": _ms(started),
            "trace": trace,
        }
    raise AskError(previous[1], sql=previous[0], attempts=MAX_ATTEMPTS, trace=trace)
