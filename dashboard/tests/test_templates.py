"""Runs every template SQL on the real ClickHouse (needs the stack up). Skips if ClickHouse is unreachable.

    CLICKHOUSE_HOST=localhost pytest dashboard/tests/test_templates.py
"""
import os

import pytest

from ask import registry, sql_guard

clickhouse_connect = pytest.importorskip("clickhouse_connect")


@pytest.fixture(scope="module")
def ch():
    try:
        client = clickhouse_connect.get_client(
            host=os.getenv("CLICKHOUSE_HOST", "localhost"),
            port=int(os.getenv("CLICKHOUSE_HTTP_PORT", "8123")),
            username=os.getenv("CLICKHOUSE_USER", "default"),
            password=os.getenv("CLICKHOUSE_PASSWORD", ""),
            database=os.getenv("CLICKHOUSE_DB", "lms_db"),
            autogenerate_session_id=False,
        )
        client.query("SELECT 1")
    except Exception as exc:
        pytest.skip(f"ClickHouse not reachable: {exc}")
    return client


@pytest.mark.parametrize("tpl", registry.templates(), ids=lambda t: t["id"])
def test_template_runs(ch, tpl):
    result = ch.query(sql_guard.check(tpl["sql"]), settings=sql_guard.QUERY_SETTINGS)
    assert result.column_names
    if tpl["chart"] == "number":
        assert len(result.result_rows) == 1


def test_readonly_setting_blocks_writes(ch):
    with pytest.raises(Exception):
        ch.command("CREATE TABLE guard_probe (x UInt8) ENGINE = Memory", settings=sql_guard.QUERY_SETTINGS)
