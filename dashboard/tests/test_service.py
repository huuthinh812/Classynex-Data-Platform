"""service.ask flow with a fake Gemini and a fake ClickHouse: no key, no network."""
from datetime import datetime

import pytest

from ask import llm, service


def fake_llm(answers):
    """Return a generate_sql stand-in that replays `answers` and records what it was told."""
    calls = []

    def gen(question, lang, previous=None, exclude_id=None):
        calls.append(previous)
        return answers[len(calls) - 1]

    return gen, calls


def runner(rows=((1,),), fail=None):
    executed = []

    def run(sql, settings):
        executed.append((sql, settings))
        if fail and fail in sql:
            raise RuntimeError("Code: 47. Unknown identifier")
        return ["value"], list(rows)

    return run, executed


def test_success_first_try(monkeypatch):
    gen, calls = fake_llm([llm.SqlAnswer(sql="SELECT count() AS n FROM users", chart="number", explanation="ok")])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, executed = runner(rows=[(42,)])
    out = service.ask("bao nhiêu học viên?", "vi", run)
    assert out["rows"] == [[42]] and out["attempts"] == 1 and out["chart"] == "number"
    assert executed[0][1]["readonly"] == 2


def test_guard_rejection_is_fed_back_and_retried(monkeypatch):
    gen, calls = fake_llm([
        llm.SqlAnswer(sql="SELECT email FROM users", chart="table", explanation="x"),
        llm.SqlAnswer(sql="SELECT count() FROM users", chart="number", explanation="y"),
    ])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, executed = runner()
    out = service.ask("doanh thu?", "en", run)
    assert out["attempts"] == 2
    assert "safety check" in calls[1][1] and calls[1][0] == "SELECT email FROM users"
    assert len(executed) == 1, "rejected SQL must never reach ClickHouse"


def test_clickhouse_error_is_fed_back(monkeypatch):
    gen, calls = fake_llm([
        llm.SqlAnswer(sql="SELECT bogus FROM users", chart="table", explanation="x"),
        llm.SqlAnswer(sql="SELECT uid FROM users", chart="table", explanation="y"),
    ])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, _ = runner(fail="bogus")
    out = service.ask("doanh thu?", "en", run)
    assert out["attempts"] == 2 and "ClickHouse error" in calls[1][1]


def test_gives_up_after_two_attempts(monkeypatch):
    bad = llm.SqlAnswer(sql="DROP TABLE users", chart="table", explanation="x")
    gen, _ = fake_llm([bad, bad])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, executed = runner()
    with pytest.raises(service.AskError) as err:
        service.ask("doanh thu?", "vi", run)
    assert err.value.attempts == 2 and not executed


def test_off_topic_question_skips_gemini(monkeypatch):
    gen, calls = fake_llm([])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, executed = runner()
    out = service.ask("Hôm nay là thứ mấy?", "vi", run)
    assert out["status"] == "out_of_scope" and "ngoài phạm vi" in out["explanation"]
    assert not calls and not executed


def test_model_flags_out_of_scope(monkeypatch):
    gen, _ = fake_llm([llm.SqlAnswer(in_scope=False, sql="", chart="table", explanation="n/a")])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, executed = runner()
    out = service.ask("học viên nào đẹp trai nhất?", "en", run)
    assert out["status"] == "out_of_scope" and "outside the scope" in out["explanation"] and not executed


def test_sql_without_lms_table_is_out_of_scope(monkeypatch):
    gen, calls = fake_llm([llm.SqlAnswer(sql="SELECT toDayOfWeek(today())", chart="number", explanation="x")])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, executed = runner()
    out = service.ask("hôm nay khóa học là thứ mấy", "vi", run)
    assert out["status"] == "out_of_scope" and len(calls) == 1 and not executed


def test_results_are_json_friendly(monkeypatch):
    gen, _ = fake_llm([llm.SqlAnswer(sql="SELECT create_date FROM users", chart="table", explanation="x")])
    monkeypatch.setattr(llm, "generate_sql", gen)
    run, _ = runner(rows=[(datetime(2026, 12, 8, 9, 30),)])
    assert service.ask("doanh thu?", "en", run)["rows"] == [["2026-12-08 09:30:00"]]


@pytest.mark.parametrize("env,expected", [
    ({"OPENAI_API_KEY": "sk-x"}, ("openai", True)),
    ({"GEMINI_API_KEY": "g-x"}, ("gemini", True)),
    ({"OPENAI_API_KEY": "sk-x", "GEMINI_API_KEY": "g-x"}, ("openai", True)),
    ({"LLM_PROVIDER": "gemini", "OPENAI_API_KEY": "sk-x"}, ("gemini", False)),
    ({}, ("gemini", False)),
])
def test_provider_selection(monkeypatch, env, expected):
    for k in ("LLM_PROVIDER", "OPENAI_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    assert (llm.provider(), llm.enabled()) == expected
