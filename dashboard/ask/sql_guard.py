"""Validates LLM-generated SQL before it touches ClickHouse.

This is the application-side layer. The server-side layer is the `readonly=2` setting that
service.py sends with every query, so even a query that slipped past these checks cannot write.
"""
import re

from . import registry

# Settings sent with every generated query.
QUERY_SETTINGS = {
    "readonly": 2,                 # no writes; 2 (not 1) so the settings below are still accepted
    "max_execution_time": 10,
    "max_result_rows": 1000,
    "result_overflow_mode": "break",
    "max_memory_usage": 2_000_000_000,
}

MAX_SQL_LENGTH = 6000

FORBIDDEN_KEYWORDS = {
    "insert", "update", "delete", "alter", "drop", "truncate", "create", "rename", "optimize",
    "system", "kill", "grant", "revoke", "set", "attach", "detach", "exchange", "move",
    "into", "outfile", "infile", "settings", "format", "use", "show", "describe", "explain",
}

# Table functions and other ways to reach outside the allowed tables.
FORBIDDEN_FUNCTIONS = {
    "url", "file", "remote", "remotesecure", "cluster", "clusterallreplicas", "s3", "s3cluster",
    "hdfs", "mysql", "postgresql", "jdbc", "odbc", "mongodb", "redis", "sqlite", "azureblobstorage",
    "input", "executable", "dictionary", "dictget", "merge", "numbers", "generaterandom", "values",
    "gcs", "iceberg", "deltalake", "hudi", "view", "loop", "fuzzjson", "format",
}

FORBIDDEN_SCHEMAS = {"system", "information_schema", "default"}


class GuardError(ValueError):
    """Raised when generated SQL is not safe to run. The message is fed back to the LLM."""


class NoLmsTable(GuardError):
    """The query reads no LMS table (e.g. SELECT now()): the question is not about the data."""


def _strip_strings(sql: str) -> str:
    """Blank out string literals so keywords inside quotes ('drop the course') don't trip the checks."""
    return re.sub(r"'(?:[^'\\]|\\.)*'", "''", sql)


def check(sql: str) -> str:
    """Return the cleaned SQL, or raise GuardError explaining what is wrong."""
    if not sql or not sql.strip():
        raise GuardError("Empty SQL.")
    sql = sql.strip()
    if sql.endswith(";"):
        sql = sql[:-1].rstrip()
    if len(sql) > MAX_SQL_LENGTH:
        raise GuardError("SQL is too long.")

    body = _strip_strings(sql)
    lower = body.lower()

    if ";" in body:
        raise GuardError("Only one statement is allowed (found ';').")
    if "--" in body or "/*" in body or "#" in body:
        raise GuardError("Comments are not allowed.")
    if not re.match(r"^\s*(select|with)\b", lower):
        raise GuardError("Only SELECT or WITH ... SELECT queries are allowed.")

    words = set(re.findall(r"[a-z_][a-z0-9_]*", lower))
    bad = words & FORBIDDEN_KEYWORDS
    if bad:
        raise GuardError(f"Forbidden keyword(s): {', '.join(sorted(bad))}.")

    for fn in re.findall(r"([a-z_][a-z0-9_]*)\s*\(", lower):
        if fn in FORBIDDEN_FUNCTIONS:
            raise GuardError(f"Function '{fn}()' is not allowed.")

    cols = words & registry.forbidden_columns()
    if cols:
        raise GuardError(f"Column(s) not allowed: {', '.join(sorted(cols))}.")

    if re.search(r"\b(" + "|".join(FORBIDDEN_SCHEMAS) + r")\s*\.", lower):
        raise GuardError("Only tables in lms_db may be queried.")

    cte_names = set(re.findall(r"(?:\bwith|,)\s*([a-z_][a-z0-9_]*)\s+as\s*\(", lower))
    allowed = registry.allowed_tables() | cte_names
    real_tables = set()
    for ref in re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_.]*)", lower):
        name = ref.split(".")[-1] if ref.startswith("lms_db.") else ref
        if name not in allowed:
            raise GuardError(f"Unknown table '{ref}'. Allowed: {', '.join(sorted(registry.allowed_tables()))}.")
        if name in registry.allowed_tables():
            real_tables.add(name)
    if not real_tables:
        # e.g. SELECT now() / SELECT toDayOfWeek(today()): not a question about the LMS data.
        raise NoLmsTable("The query must read at least one LMS table; the question is probably out of scope.")

    return sql
