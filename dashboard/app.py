"""Classynex web dashboard backed by ClickHouse.

Every query de-duplicates on `uid`, because the CDC consumer appends a new row for each
Debezium event (snapshot, insert, update) instead of overwriting.
"""
import os
import threading
import time
from collections import deque
from pathlib import Path

import clickhouse_connect
from clickhouse_connect import common as ch_common
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ask import llm, registry, service

CH_HOST = os.getenv("CLICKHOUSE_HOST", "clickhouse")
CH_PORT = int(os.getenv("CLICKHOUSE_HTTP_PORT", "8123"))
CH_USER = os.getenv("CLICKHOUSE_USER", "default")
CH_PASSWORD = os.getenv("CLICKHOUSE_PASSWORD", "")
CH_DB = os.getenv("CLICKHOUSE_DB", "lms_db")

STATIC_DIR = Path(__file__).parent / "static"

# The page fires several API calls at once and FastAPI runs them on a thread pool.
# ClickHouse rejects concurrent queries inside one session, so share the client without one.
ch_common.set_setting("autogenerate_session_id", False)

app = FastAPI(title="Classynex Dashboard")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
_client = None


def client():
    global _client
    if _client is None:
        _client = clickhouse_connect.get_client(
            host=CH_HOST, port=CH_PORT, username=CH_USER, password=CH_PASSWORD, database=CH_DB
        )
    return _client


def rows(sql: str):
    global _client
    try:
        result = client().query(sql)
    except Exception as exc:  # reconnect once, then surface the error
        _client = None
        raise HTTPException(status_code=503, detail=f"ClickHouse query failed: {exc}")
    return [dict(zip(result.column_names, r)) for r in result.result_rows]


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/about", include_in_schema=False)
def about():
    return FileResponse(STATIC_DIR / "about.html")


@app.get("/api/health")
def health():
    # Always 200, so the page can still tell whether the AI box is configured while ClickHouse is down.
    try:
        ok = rows("SELECT 1 AS ok")[0]["ok"]
    except HTTPException:
        ok = 0
    return {"ok": ok, "ask_enabled": llm.enabled(), "ask_provider": llm.provider(), "ask_model": llm.model_name()}


# ---------- Ask your data (text-to-SQL) ----------

ASK_PER_MINUTE = int(os.getenv("ASK_RATE_PER_MINUTE", "20"))  # protects the LLM quota / bill
_ask_calls: deque[float] = deque()
_ask_lock = threading.Lock()


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=300)
    lang: str = "vi"


def _run_generated(sql: str, settings: dict):
    result = client().query(sql, settings=settings)
    return result.column_names, result.result_rows


@app.get("/api/ask/templates")
def ask_templates(lang: str = "vi"):
    return registry.suggestions(lang)


@app.post("/api/ask")
def ask(req: AskRequest):
    if not llm.enabled():
        raise HTTPException(status_code=503, detail=f"{llm.provider().upper()}_API_KEY is not set")
    with _ask_lock:
        now = time.monotonic()
        while _ask_calls and now - _ask_calls[0] > 60:
            _ask_calls.popleft()
        if len(_ask_calls) >= ASK_PER_MINUTE:
            raise HTTPException(status_code=429, detail="Too many questions, wait a minute")
        _ask_calls.append(now)
    lang = "en" if req.lang == "en" else "vi"
    try:
        return service.ask(req.question.strip(), lang, _run_generated)
    except llm.LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except service.AskError as exc:
        raise HTTPException(status_code=422, detail={"error": str(exc), "sql": exc.sql,
                                                     "attempts": exc.attempts, "trace": exc.trace})


@app.get("/api/trends")
def trends(minutes: int = 60):
    """Per-minute series for the KPI sparklines (students, enrollments, revenue), gaps filled with 0."""
    minutes = max(10, min(minutes, 24 * 60))
    return rows(
        f"""
        WITH u AS (SELECT uid, any(create_date) AS t FROM users WHERE role = 'student' GROUP BY uid),
             e AS (SELECT uid, any(enrollment_date) AS t FROM enrollment GROUP BY uid),
             p AS (SELECT uid, any(create_date) AS t, any(amount) AS amount FROM payment GROUP BY uid),
             since AS (SELECT now() - INTERVAL {minutes} MINUTE AS ts)
        SELECT minute, sum(students) AS students, sum(enrollments) AS enrollments, sum(revenue) AS revenue
        FROM (
            SELECT toStartOfMinute(t) AS minute, toInt64(1) AS students, toInt64(0) AS enrollments,
                   toInt64(0) AS revenue FROM u WHERE t >= (SELECT ts FROM since)
            UNION ALL
            SELECT toStartOfMinute(t), toInt64(0), toInt64(1), toInt64(0) FROM e WHERE t >= (SELECT ts FROM since)
            UNION ALL
            SELECT toStartOfMinute(t), toInt64(0), toInt64(0), toInt64(amount) FROM p WHERE t >= (SELECT ts FROM since)
        )
        GROUP BY minute
        ORDER BY minute WITH FILL
            FROM toStartOfMinute(now() - INTERVAL {minutes - 1} MINUTE)
            TO toStartOfMinute(now()) + 60 STEP 60
        """
    )


@app.get("/api/pipeline")
def pipeline():
    """Freshness of the CDC pipeline, measured where it ends: ClickHouse."""
    r = rows(
        """
        SELECT
            now() AS server_now,
            greatest((SELECT max(create_date) FROM users), (SELECT max(create_date) FROM payment),
                     (SELECT max(create_date) FROM enrollment)) AS last_event,
            (SELECT count() FROM users) + (SELECT count() FROM course) + (SELECT count() FROM enrollment)
              + (SELECT count() FROM payment) + (SELECT count() FROM user_lesson)
              + (SELECT count() FROM exam_submission) + (SELECT count() FROM certificate)
              + (SELECT count() FROM lesson) + (SELECT count() FROM exam) + (SELECT count() FROM category)
                AS events_total,
            (SELECT count() FROM users WHERE create_date >= now() - INTERVAL 5 MINUTE)
              + (SELECT count() FROM enrollment WHERE create_date >= now() - INTERVAL 5 MINUTE)
              + (SELECT count() FROM payment WHERE create_date >= now() - INTERVAL 5 MINUTE)
              + (SELECT count() FROM user_lesson WHERE create_date >= now() - INTERVAL 5 MINUTE)
              + (SELECT count() FROM exam_submission WHERE create_date >= now() - INTERVAL 5 MINUTE)
              + (SELECT count() FROM certificate WHERE create_date >= now() - INTERVAL 5 MINUTE)
                AS events_5m
        """
    )[0]
    last = r["last_event"]
    has_data = last is not None and last.year > 1970
    return {
        "lag_seconds": (r["server_now"] - last).total_seconds() if has_data else None,
        "last_event": last if has_data else None,
        "events_total": r["events_total"],
        "events_per_min": round(r["events_5m"] / 5, 1),
    }


@app.get("/api/kpi")
def kpi():
    return rows(
        """
        SELECT
            (SELECT uniqExact(uid) FROM users WHERE role = 'student')        AS students,
            (SELECT uniqExact(uid) FROM course)                              AS courses,
            (SELECT uniqExact(uid) FROM enrollment)                          AS enrollments,
            (SELECT sum(amount) FROM (SELECT uid, any(amount) AS amount
                                      FROM payment GROUP BY uid))            AS revenue,
            (SELECT uniqExact(uid) FROM user_lesson)                         AS lessons_done,
            (SELECT uniqExact(uid) FROM exam_submission)                     AS exams_taken,
            (SELECT uniqExactIf(uid, passed = 1) FROM exam_submission)       AS exams_passed,
            (SELECT uniqExact(uid) FROM certificate)                         AS certificates,
            (SELECT uniqExactIf(uid, create_date >= now() - INTERVAL 1 HOUR)
               FROM users WHERE role = 'student')                            AS students_last_hour
        """
    )[0]


@app.get("/api/students_timeline")
def students_timeline(minutes: int = 60):
    minutes = max(5, min(minutes, 24 * 60))
    return rows(
        f"""
        WITH s AS (
            SELECT uid, any(create_date) AS t FROM users WHERE role = 'student' GROUP BY uid
        )
        SELECT toStartOfMinute(t) AS minute, count() AS students
        FROM s
        WHERE t >= now() - INTERVAL {minutes} MINUTE
        GROUP BY minute
        ORDER BY minute WITH FILL
            FROM toStartOfMinute(now() - INTERVAL {minutes - 1} MINUTE)
            TO toStartOfMinute(now()) + 60 STEP 60
        """
    )


@app.get("/api/revenue_by_category")
def revenue_by_category():
    return rows(
        """
        WITH p AS (SELECT uid, any(course_uid) AS course_uid, any(amount) AS amount
                   FROM payment GROUP BY uid),
             c AS (SELECT uid, any(category_uid) AS category_uid FROM course GROUP BY uid),
             cat AS (SELECT uid, any(title) AS title FROM category GROUP BY uid)
        SELECT cat.title AS category, sum(p.amount) AS revenue, count() AS payments
        FROM p
        JOIN c ON p.course_uid = c.uid
        JOIN cat ON c.category_uid = cat.uid
        GROUP BY category
        ORDER BY revenue DESC
        """
    )


@app.get("/api/top_courses")
def top_courses(limit: int = 10):
    limit = max(1, min(limit, 50))
    return rows(
        f"""
        WITH e AS (SELECT uid, any(course_uid) AS course_uid FROM enrollment GROUP BY uid),
             c AS (SELECT uid, any(title) AS title, any(level) AS level FROM course GROUP BY uid)
        SELECT c.title AS course, c.level AS level, count() AS enrollments
        FROM e JOIN c ON e.course_uid = c.uid
        GROUP BY course, level
        ORDER BY enrollments DESC, course
        LIMIT {limit}
        """
    )


@app.get("/api/payment_methods")
def payment_methods():
    return rows(
        """
        SELECT method, count() AS payments, sum(amount) AS amount
        FROM (SELECT uid, any(method) AS method, any(amount) AS amount FROM payment GROUP BY uid)
        GROUP BY method
        ORDER BY method
        """
    )


@app.get("/api/pass_rate_by_category")
def pass_rate_by_category():
    return rows(
        """
        WITH s AS (SELECT uid, any(exam_uid) AS exam_uid, any(passed) AS passed
                   FROM exam_submission GROUP BY uid),
             ex AS (SELECT uid, any(course_uid) AS course_uid FROM exam GROUP BY uid),
             c AS (SELECT uid, any(category_uid) AS category_uid FROM course GROUP BY uid),
             cat AS (SELECT uid, any(title) AS title FROM category GROUP BY uid)
        SELECT cat.title AS category,
               count() AS submissions,
               round(100 * avg(s.passed), 1) AS pass_rate
        FROM s
        JOIN ex ON s.exam_uid = ex.uid
        JOIN c ON ex.course_uid = c.uid
        JOIN cat ON c.category_uid = cat.uid
        GROUP BY category
        ORDER BY pass_rate DESC
        """
    )


@app.get("/api/recent_enrollments")
def recent_enrollments(limit: int = 12):
    limit = max(1, min(limit, 100))
    return rows(
        f"""
        WITH e AS (SELECT uid, any(user_uid) AS user_uid, any(course_uid) AS course_uid,
                          any(enrollment_date) AS enrolled_at
                   FROM enrollment GROUP BY uid
                   ORDER BY enrolled_at DESC LIMIT {limit}),
             u AS (SELECT uid, any(first_name) AS first_name, any(last_name) AS last_name
                   FROM users GROUP BY uid),
             c AS (SELECT uid, any(title) AS title, any(price) AS price FROM course GROUP BY uid)
        SELECT e.enrolled_at AS enrolled_at,
               concat(u.first_name, ' ', u.last_name) AS student,
               c.title AS course,
               c.price AS price
        FROM e
        LEFT JOIN u ON e.user_uid = u.uid
        LEFT JOIN c ON e.course_uid = c.uid
        ORDER BY enrolled_at DESC
        """
    )
