"""Guard tests. Pure Python, no ClickHouse or Gemini needed: pytest dashboard/tests/test_sql_guard.py"""
import pytest

from ask import registry, sql_guard

GOOD = [
    "SELECT count() FROM users",
    "select uniqExact(uid) AS students from users where role = 'student'",
    "SELECT sum(amount) FROM (SELECT uid, any(amount) AS amount FROM payment GROUP BY uid);",
    "WITH c AS (SELECT uid, any(title) AS title FROM course GROUP BY uid) SELECT title FROM c LIMIT 5",
    "SELECT toStartOfHour(create_date) AS h, count() FROM lms_db.users GROUP BY h ORDER BY h",
    # Forbidden words inside string literals are fine.
    "SELECT count() FROM course WHERE title = 'How to drop shipping; insert -- tips'",
    "SELECT formatDateTime(create_date, '%Y-%m') AS m, count() FROM users GROUP BY m",
]

BAD = [
    ("", "Empty"),
    ("DROP TABLE users", "Only SELECT"),
    ("SELECT 1; DROP TABLE users", "one statement"),
    ("SELECT * FROM users -- comment", "Comments"),
    ("SELECT * FROM users /* x */", "Comments"),
    ("INSERT INTO users SELECT * FROM users", "Only SELECT"),
    ("SELECT * FROM users INTO OUTFILE 'x.csv'", "Forbidden keyword"),
    ("SELECT * FROM users SETTINGS readonly = 0", "Forbidden keyword"),
    ("SELECT * FROM users FORMAT JSON", "Forbidden keyword"),
    ("WITH x AS (SELECT 1) ALTER TABLE users DELETE WHERE 1", "Forbidden keyword"),
    ("SELECT * FROM url('http://evil.example/x', CSV)", "url()"),
    ("SELECT * FROM remote('other:9000', lms_db.users)", "remote()"),
    ("SELECT * FROM file('/etc/passwd')", "file()"),
    ("SELECT * FROM s3('https://b/x.csv')", "s3()"),
    ("SELECT name FROM system.tables", "Forbidden keyword"),
    ("SELECT * FROM information_schema.columns", "lms_db"),
    ("SELECT email FROM users", "not allowed"),
    ("SELECT u.password FROM users u", "not allowed"),
    ("SELECT username FROM users", "not allowed"),
    ("SELECT * FROM secrets", "Unknown table"),
    ("SELECT * FROM users JOIN audit_log ON 1", "Unknown table"),
    ("SELECT now()", "at least one LMS table"),
    ("SELECT toDayOfWeek(today()) AS weekday", "at least one LMS table"),
    ("WITH x AS (SELECT 1 AS a) SELECT a FROM x", "at least one LMS table"),
]


@pytest.mark.parametrize("sql", GOOD)
def test_accepts_safe_selects(sql):
    assert sql_guard.check(sql) == sql.strip().rstrip(";").rstrip()


@pytest.mark.parametrize("sql,reason", BAD)
def test_rejects_unsafe_sql(sql, reason):
    with pytest.raises(sql_guard.GuardError, match=reason.replace("(", r"\(").replace(")", r"\)")):
        sql_guard.check(sql)


@pytest.mark.parametrize("tpl", registry.templates(), ids=lambda t: t["id"])
def test_every_template_passes_the_guard(tpl):
    sql_guard.check(tpl["sql"])


def test_templates_have_required_fields():
    ids = [t["id"] for t in registry.templates()]
    assert len(ids) == len(set(ids)), "duplicate template id"
    for t in registry.templates():
        assert t["chart"] in {"number", "bar", "line", "table"}
        assert t["question_vi"] and t["question_en"]


def test_schema_prompt_hides_forbidden_columns():
    prompt = registry.schema_prompt()
    for table in registry.registry()["tables"].values():
        assert not set(table["columns"]) & registry.forbidden_columns()
    assert "password String" not in prompt and "email String" not in prompt


@pytest.mark.parametrize("q", [
    "Hôm nay là thứ mấy?", "What day is it today?", "Thời tiết Hà Nội thế nào?",
    "Viết cho tôi một bài thơ", "1 + 1 bằng mấy?", "Who is the president of France?",
])
def test_off_topic_questions_are_out_of_domain(q):
    assert not registry.in_domain(q)


@pytest.mark.parametrize("q", [
    "Hôm nay có bao nhiêu học viên mới?", "Doanh thu tuần này?", "Top 5 courses by revenue",
    "Tỷ lệ thi đạt theo danh mục", "Bao nhiêu chứng chỉ đã cấp?", "How many students enrolled today?",
])
def test_lms_questions_are_in_domain(q):
    assert registry.in_domain(q)


@pytest.mark.parametrize("tpl", registry.templates(), ids=lambda t: t["id"])
def test_every_template_question_is_in_domain(tpl):
    assert registry.in_domain(tpl["question_vi"]) and registry.in_domain(tpl["question_en"])


def test_similar_templates_matches_vietnamese_without_accents():
    top = registry.similar_templates("doanh thu theo danh muc", k=2)
    assert top[0]["id"] in {"revenue_by_category", "revenue_this_week_by_category"}
