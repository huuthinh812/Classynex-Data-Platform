"""Classynex live dashboard: a small FastAPI app that reads ClickHouse and serves one page.

Every query de-duplicates on `uid`, because the CDC consumer appends a new row for each
Debezium event (snapshot, insert, update) instead of overwriting.
"""
import os
from pathlib import Path

import clickhouse_connect
from clickhouse_connect import common as ch_common
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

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


@app.get("/api/health")
def health():
    return rows("SELECT 1 AS ok")[0]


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
