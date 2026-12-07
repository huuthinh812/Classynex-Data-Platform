#!/usr/bin/env python3
import json
import time
import logging
from datetime import datetime, date, timedelta
from kafka.errors import NoBrokersAvailable
from kafka import KafkaConsumer
from clickhouse_driver import Client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

# ClickHouse client
ch_client = Client(host="clickhouse", port=9000)  # container host/service name

# Topics -> ClickHouse tables map
topic_table_map = {
    "dbserver1.public.users": "users",
    "dbserver1.public.category": "category",
    "dbserver1.public.course": "course",
    "dbserver1.public.lesson": "lesson",
    "dbserver1.public.enrollment": "enrollment",
    "dbserver1.public.payment": "payment",
    "dbserver1.public.user_lesson": "user_lesson",
    "dbserver1.public.exam": "exam",
    "dbserver1.public.exam_submission": "exam_submission",
    "dbserver1.public.certificate": "certificate",
}

topics = list(topic_table_map.keys())

DATE_FIELDS = {
    "users": ["create_date"],
    "category": ["create_date"],
    "course": ["start_date", "end_date", "create_date"],
    "lesson": ["start_date", "create_date"],
    "exam": ["start_date", "dead_line", "create_date"],
    "enrollment": ["enrollment_date", "create_date"],
    "payment": ["pay_date", "create_date"],
    "user_lesson": ["last_watch_date", "create_date"],
    "exam_submission": ["user_exam_date", "instructor_check_date", "create_date"],
    "certificate": ["issued_date", "create_date"]
}

BOOLEAN_FIELDS = {
    "user_lesson": ["completed"],
    "exam_submission": ["passed"]
}

max_retries = 10
retry_delay = 5


def parse_datetime_like(value, want_date=False):

    if value is None:
        return None

    try:
        # numeric microseconds timestamp
        if isinstance(value, (int, float)):
            num = int(value)
            if num > 10**12:  # microseconds
                dt = datetime.utcfromtimestamp(num / 1_000_000)
            elif num > 10**9:  # seconds
                dt = datetime.utcfromtimestamp(num)
            elif 0 < num <= 40000:  # days since epoch
                d = date(1970, 1, 1) + timedelta(days=num)
                return d if want_date else datetime.combine(d, datetime.min.time())
            else:
                dt = datetime.utcfromtimestamp(num)
            return dt.date() if want_date else dt

        # string
        if isinstance(value, str):
            s = value.strip()
            if s.isdigit():
                return parse_datetime_like(int(s), want_date=want_date)
            if s.endswith("Z"):
                s2 = s.replace("Z", "+00:00")
                try:
                    dt = datetime.fromisoformat(s2)
                    return dt.date() if want_date else dt
                except:
                    pass
            try:
                dt = datetime.fromisoformat(s)
                return dt.date() if want_date else dt
            except:
                return None
    except Exception as exc:
        logging.debug("Failed to parse datetime %r: %s", value, exc)
        return None


def normalize_record_for_table(table, record):
    if not record:
        return [], []

    normalized = {}
    for k, v in record.items():

        if isinstance(v, str) or v is None:
            normalized[k] = v if v is not None else ""

        date_fields = DATE_FIELDS.get(table, [])
        if k in date_fields:
            want_date = (table == "certificate" and k == "issued_date")
            normalized[k] = parse_datetime_like(v, want_date=want_date)
            continue

        bool_fields = BOOLEAN_FIELDS.get(table, [])
        if k in bool_fields:
            if isinstance(v, bool):
                normalized[k] = 1 if v else 0
            elif isinstance(v, (int, float)):
                normalized[k] = 1 if int(v) else 0
            elif isinstance(v, str):
                normalized[k] = 1 if v.lower() in ("true", "1", "t", "y", "yes") else 0
            else:
                normalized[k] = 0
            continue

        if isinstance(v, (int, float)):
            normalized[k] = int(v) if isinstance(v, int) or (isinstance(v, float) and v.is_integer()) else v
            continue

        if v is None:
            normalized[k] = ""
        else:
            normalized[k] = str(v)

    columns = list(normalized.keys())
    values = [normalized[c] for c in columns]
    return columns, values


def insert_into_clickhouse(table, record):

    cols, values = normalize_record_for_table(table, record)
    if not cols:
        return

    try:
        ch_client.execute(
            f"INSERT INTO lms_db.{table} ({', '.join(cols)}) VALUES",
            [tuple(values)]
        )
        logging.debug("Inserted into %s: %s", table, record.get("uid"))
    except Exception as ex:
        logging.exception("Failed to insert into %s. cols=%s record=%s error=%s", table, cols, record, ex)


def delete_from_clickhouse(table, before_record):

    if not before_record:
        return
    uid = before_record.get("uid")
    if not uid:
        logging.warning("Delete event without uid in %s: %s", table, before_record)
        return
    try:
        ch_client.execute(f"ALTER TABLE lms_db.{table} DELETE WHERE uid = %(uid)s", {"uid": uid})
        logging.info("Scheduled delete in ClickHouse table %s for uid=%s", table, uid)
    except Exception as ex:
        logging.exception("Failed to schedule delete in %s for uid=%s: %s", table, uid, ex)


for attempt in range(max_retries):
    try:
        consumer = KafkaConsumer(
            *topics,
            bootstrap_servers=["kafka:9092"],
            auto_offset_reset="earliest",
            enable_auto_commit=True,
            group_id="clickhouse_consumer_group",
            value_deserializer=lambda x: json.loads(x.decode("utf-8")) if x else None,
            consumer_timeout_ms=60000,
        )
        logging.info("Kafka consumer started, listening to topics: %s", topics)
        break
    except NoBrokersAvailable:
        logging.warning("Kafka not ready, retrying in %s sec... (%s/%s)", retry_delay, attempt + 1, max_retries)
        time.sleep(retry_delay)
else:
    logging.error("Kafka broker not available after retries, exiting.")
    raise SystemExit(1)


# Main consume loop
try:
    for message in consumer:
        try:
            if message.value is None:
                continue

            topic = message.topic
            payload = message.value.get("payload", {}) or {}
            op = payload.get("op")  # r, c, u, d
            table = topic_table_map.get(topic)

            if table is None:
                logging.debug("Skipping topic (no mapping): %s", topic)
                continue

            if op == "d":  # delete
                before = payload.get("before", {})
                logging.info("Delete event for table=%s uid=%s", table, before.get("uid"))
                delete_from_clickhouse(table, before)
                continue

            # for r, c, u: prefer 'after' payload
            after = payload.get("after") or {}
            if not after:
                logging.debug("No 'after' payload for op=%s topic=%s", op, topic)
                continue

            logging.info("Topic: %s | Operation: %s | uid=%s", topic, op, after.get("uid"))
            # Insert or update: we just insert rows into ClickHouse (ClickHouse is append-optimized).
            # For updates you might want to deduplicate or create materialized views; for now we insert the row.
            insert_into_clickhouse(table, after)

        except Exception as ex:
            logging.exception("Error handling Kafka message: %s", ex)

except KeyboardInterrupt:
    logging.info("Interrupted by user")

finally:
    try:
        consumer.close()
    except Exception:
        pass
    logging.info("Kafka consumer closed")
