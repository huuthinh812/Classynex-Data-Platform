"""Measures text-to-SQL accuracy: asks the LLM every template question (with that template removed from
the few-shot examples, so the answer is not in the prompt) and compares the result of its SQL
with the result of the verified template SQL (execution accuracy, column names ignored).

    cd dashboard
    OPENAI_API_KEY=... CLICKHOUSE_HOST=localhost python eval_ask.py --lang both

Needs the stack running so ClickHouse has data. Sleeps between calls to stay inside the provider rate limits.
"""
import argparse
import os
import sys
import time

import clickhouse_connect

from ask import llm, registry, service, sql_guard


def normalize(rows):
    def cell(v):
        if isinstance(v, float):
            return round(v, 1)
        if isinstance(v, (int,)) and not isinstance(v, bool):
            return float(v)
        return str(v)
    return sorted(tuple(cell(c) for c in r) for r in rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["vi", "en", "both"], default="vi")
    ap.add_argument("--limit", type=int, default=0, help="only the first N templates")
    ap.add_argument("--sleep", type=float, default=7.0, help="seconds between questions")
    args = ap.parse_args()

    if not llm.enabled():
        sys.exit(f"{llm.provider().upper()}_API_KEY is not set")
    ch = clickhouse_connect.get_client(
        host=os.getenv("CLICKHOUSE_HOST", "localhost"),
        port=int(os.getenv("CLICKHOUSE_HTTP_PORT", "8123")),
        username=os.getenv("CLICKHOUSE_USER", "default"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        database=os.getenv("CLICKHOUSE_DB", "lms_db"),
        autogenerate_session_id=False,
    )

    def run(sql, settings):
        r = ch.query(sql, settings=settings)
        return r.column_names, r.result_rows

    langs = ["vi", "en"] if args.lang == "both" else [args.lang]
    tpls = registry.templates()[: args.limit or None]
    total = ok = 0
    for lang in langs:
        for t in tpls:
            total += 1
            question = t["question_en" if lang == "en" else "question_vi"]
            expected = normalize(run(sql_guard.check(t["sql"]), sql_guard.QUERY_SETTINGS)[1])
            try:
                got = service.ask(question, lang, run, exclude_id=t["id"])
                match = normalize(got["rows"]) == expected
                note = f"attempts={got['attempts']}"
            except Exception as exc:
                match, note = False, f"error: {str(exc)[:120]}"
            ok += match
            print(f"[{'OK ' if match else 'MISS'}] {lang} {t['id']:<32} {note}")
            time.sleep(args.sleep)
    print(f"\nExecution accuracy: {ok}/{total} ({100 * ok / max(total, 1):.0f}%)")


if __name__ == "__main__":
    main()
