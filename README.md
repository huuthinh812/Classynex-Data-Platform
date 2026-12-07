# Classynex Data Platform

Classynex Data Platform mô phỏng dữ liệu của một hệ thống quản lý học tập (LMS) và đẩy dữ liệu đó qua một pipeline CDC (change data capture) chạy gần thời gian thực. Một DAG trên Airflow cứ 10 giây lại tạo một học viên mới và cho học viên đó đi hết hành trình: đăng ký khóa học, thanh toán, học bài, làm bài thi, nhận chứng chỉ. Mọi thay đổi trong PostgreSQL được Debezium bắt lại, đi qua Kafka, được consumer chuẩn hóa rồi ghi vào ClickHouse. Một dashboard web riêng (cổng 8050) đọc ClickHouse và tự làm mới mỗi 5 giây; Superset cũng có sẵn cho ai muốn tự dựng báo cáo.

![Dashboard Classynex](docs/dashboard-light.png)

Toàn bộ stack chạy bằng một lệnh `docker compose up`.

Mã nguồn gốc lấy từ dự án [mohammad-safaie/lms](https://github.com/mohammad-safaie/lms). Repo này giữ lại phần xử lý dữ liệu cốt lõi, thêm dashboard web và bổ sung tài liệu.

## Mục lục

1. [Kiến trúc tổng quan](#kiến-trúc-tổng-quan)
2. [Luồng pipeline từng bước](#luồng-pipeline-từng-bước)
3. [Mô hình dữ liệu](#mô-hình-dữ-liệu)
4. [Cấu trúc thư mục](#cấu-trúc-thư-mục)
5. [Cài đặt và chạy](#cài-đặt-và-chạy)
6. [Kiểm tra pipeline đang chạy](#kiểm-tra-pipeline-đang-chạy)
7. [Dashboard web](#dashboard-web)
8. [Kết nối Superset với ClickHouse](#kết-nối-superset-với-clickhouse)
9. [Biến môi trường](#biến-môi-trường)
10. [Giới hạn hiện tại và hướng mở rộng](#giới-hạn-hiện-tại-và-hướng-mở-rộng)

## Kiến trúc tổng quan

```
 ┌──────────────────────┐   mỗi 10 giây
 │ Airflow              │──────────────┐
 │ user_flow_dag        │              │ SQLAlchemy INSERT
 └──────────────────────┘              ▼
                              ┌──────────────────┐
  platform_setup.sql ───────▶ │ PostgreSQL 18    │  wal_level=logical
  (dữ liệu nền lúc khởi tạo)  │ lms_db           │
                              └────────┬─────────┘
                                       │ logical replication (pgoutput)
                                       ▼
                              ┌──────────────────┐
                              │ Debezium Connect │  topic.prefix = dbserver1
                              └────────┬─────────┘
                                       │ dbserver1.public.<table>
                                       ▼
                              ┌──────────────────┐
                              │ Kafka + Zookeeper│
                              └────────┬─────────┘
                                       │
                                       ▼
                              ┌──────────────────┐
                              │ spark-app        │  consumer.py: parse, chuẩn hóa kiểu,
                              │ (consumer.py)    │  INSERT / ALTER ... DELETE
                              └────────┬─────────┘
                                       ▼
                              ┌──────────────────┐
                              │ ClickHouse 23.11 │  10 bảng MergeTree + 5 view
                              └────────┬─────────┘
                          ┌────────────┴────────────┐
                          ▼                         ▼
                 ┌──────────────────┐      ┌──────────────────┐
                 │ dashboard :8050  │      │ Superset :8088   │
                 │ FastAPI + HTML   │      │ BI tự dựng       │
                 └──────────────────┘      └──────────────────┘
```

| Thành phần | Image / phiên bản | Vai trò | Cổng |
|---|---|---|---|
| PostgreSQL | `postgres:18` (build từ `postgres-db/`) | Nguồn dữ liệu gốc (OLTP) | 5432 |
| Zookeeper | `cp-zookeeper:7.5.0` | Điều phối Kafka | 2181 |
| Kafka | `cp-kafka:7.5.0` | Hàng đợi sự kiện | 9092 |
| Kafka Connect + Debezium | `debezium/connect:2.2.1.Final` | Đọc WAL của Postgres, phát sự kiện ra Kafka | 8083 |
| debezium-init | `curlimages/curl` | Chờ Connect sẵn sàng rồi đăng ký connector, sau đó thoát | |
| Airflow webserver + scheduler | `apache/airflow:2.9.2` | Lên lịch chạy trình sinh dữ liệu | 8080 |
| Spark master / worker | `apache/spark:3.5.2` | Cụm Spark | 7077, 8081 |
| spark-app | build từ `kafka-consumer/` | Consumer Kafka → ClickHouse | |
| ClickHouse | `clickhouse-server:23.11` | Kho dữ liệu phân tích (OLAP) | 8123, 9000, 9009 |
| Dashboard | build từ `dashboard/` (FastAPI + HTML/SVG) | Trang theo dõi số liệu trực tiếp | 8050 |
| Superset | `apache/superset:5.0.0` | BI, tự dựng báo cáo | 8088 |

## Luồng pipeline từng bước

### Bước 0. Khởi tạo cơ sở dữ liệu nguồn

Khi container `postgres` chạy lần đầu, Postgres thực thi hai script trong `/docker-entrypoint-initdb.d/` theo thứ tự tên file.

`01-init-db.sql` ([postgres-db/init-db.sql](postgres-db/init-db.sql)) tạo extension `uuid-ossp`, 7 kiểu ENUM (`users_role`, `course_level`, `course_status`, `lesson_status`, `enrollment_status`, `payment_method`, `payment_status`), 10 bảng, các ràng buộc `CHECK`/`UNIQUE` và index trên các khóa ngoại hay dùng.

`02-platform-setup.sql` ([postgres-db/platform_setup.sql](postgres-db/platform_setup.sql)) định nghĩa hàm PL/pgSQL `platform_setup_runner()` rồi gọi nó một lần để sinh dữ liệu nền:

- 10 danh mục: Python, Java, C, Go, Rust, Ruby, PHP, Scala, R, SQL.
- 10 giảng viên, mỗi danh mục một người (`<lang>_instructor`).
- Mỗi danh mục có ngẫu nhiên từ 1 đến 10 khóa học, trạng thái `published`. Giá tính theo cấp độ: beginner 500, intermediate 1000, advanced 1500. Ngày bắt đầu rơi vào tháng 1/2025, thời lượng 10 đến 120 ngày.
- Mỗi khóa học có 5 bài học (300 đến 3600 giây mỗi bài) và 2 bài thi (điểm đạt từ 40 đến 90).

Postgres được khởi động với `wal_level=logical`, `max_replication_slots=10`, `max_wal_senders=10`, đủ cho Debezium dùng logical decoding.

### Bước 1. Sinh dữ liệu hành vi học viên (Airflow)

DAG [airflow/dags/user_flow_dag.py](airflow/dags/user_flow_dag.py) có `schedule_interval=timedelta(seconds=10)`, `max_active_runs=1` và `catchup=False`, nên mỗi lần chỉ có một lượt chạy và Airflow không chạy bù các lượt đã lỡ. Task duy nhất `run_user_flow_task` gọi `UserFlow.generate_user_flow()` trong [user_flow.py](airflow/dags/python_data_generator/user_flow.py).

Một lượt chạy làm các việc sau:

1. Tạo một user `role='student'` với tên, email, username giả từ Faker.
2. Lấy toàn bộ khóa học có sẵn và chọn ngẫu nhiên 1 đến 4 khóa.
3. Với từng khóa:
   - ghi một dòng `enrollment`;
   - ghi một dòng `payment` có `amount` bằng giá khóa học, phương thức chọn ngẫu nhiên trong `credit_card`, `paypal`, `bank_transfer` (trạng thái giữ mặc định `pending`);
   - ghi `user_lesson` cho mọi bài học của khóa, `progress_seconds` bằng thời lượng bài và `completed=True`;
   - lấy bài thi đầu tiên của khóa, chấm điểm ngẫu nhiên từ 40 đến 100, `passed = score >= passing_score`;
   - nếu đạt thì cấp `certificate` với mã dạng `CERTxxxx`.

Mỗi bước commit riêng. Lỗi ở bất kỳ bước nào sẽ rollback phiên và ném `RuntimeError`, task Airflow chuyển sang failed.

Lớp ORM nằm ở [models.py](airflow/dags/python_data_generator/models.py). Các ENUM dùng `create_type=False` để SQLAlchemy dùng lại kiểu đã có trong DB. `make_session()` đọc chuỗi kết nối từ biến `DATABASE_URL`.

Airflow dùng chính database `lms_db` làm metadata DB (`AIRFLOW_DB_NAME`), và trình sinh dữ liệu ghi vào cùng database đó qua `DATABASE_URL`.

### Bước 2. Bắt thay đổi bằng Debezium (CDC)

Container `debezium-init` chạy [scripts/register-debezium.sh](scripts/register-debezium.sh): gọi `http://connect:8083/` mỗi 5 giây cho tới khi Connect trả về, rồi POST [register-postgres.json](register-postgres.json) lên `/connectors`.

Cấu hình connector đáng chú ý:

| Thuộc tính | Giá trị | Ý nghĩa |
|---|---|---|
| `plugin.name` | `pgoutput` | Dùng plugin logical decoding có sẵn trong Postgres |
| `topic.prefix` | `dbserver1` | Topic có dạng `dbserver1.public.<tên_bảng>` |
| `slot.name` | `debezium_slot` | Replication slot trên Postgres |
| `publication.name` | `db_pub` | Publication Debezium tự tạo |
| `snapshot.mode` | `initial` | Lần đầu chụp toàn bộ dữ liệu hiện có (op = `r`), sau đó stream thay đổi |

Converter là `JsonConverter` có schema, nên mỗi message có dạng:

```json
{
  "schema": { ... },
  "payload": {
    "before": null,
    "after":  { "uid": "...", "first_name": "...", "create_date": 1733580000000000, ... },
    "op": "c",
    "source": { ... }
  }
}
```

`op` nhận một trong bốn giá trị: `r` (snapshot), `c` (insert), `u` (update), `d` (delete). Cột `TIMESTAMP` được Debezium mã hóa thành số micro giây từ epoch, cột `DATE` thành số ngày từ epoch.

### Bước 3. Xử lý và nạp vào ClickHouse

[kafka-consumer/consumer.py](kafka-consumer/consumer.py) chạy trong container `spark-app` qua `spark-submit`. Script dùng `kafka-python` và `clickhouse-driver`.

Kết nối Kafka được thử lại tối đa 10 lần, mỗi lần cách 5 giây. Consumer thuộc group `clickhouse_consumer_group`, `auto_offset_reset=earliest`, tự commit offset.

`topic_table_map` ánh xạ 10 topic sang 10 bảng ClickHouse. Topic nằm ngoài danh sách bị bỏ qua.

Với mỗi message, consumer làm như sau:

- `op == 'd'`: lấy `uid` từ `payload.before` và chạy `ALTER TABLE lms_db.<table> DELETE WHERE uid = ...` (mutation bất đồng bộ của ClickHouse).
- `op` là `r`, `c` hoặc `u`: lấy `payload.after`, chuẩn hóa rồi `INSERT`.

Hàm `normalize_record_for_table()` chuẩn hóa từng trường:

| Loại trường | Cách xử lý |
|---|---|
| Có trong `DATE_FIELDS` | `parse_datetime_like()` nhận diện micro giây (> 10^12), giây (> 10^9), số ngày từ epoch (0 đến 40000) hoặc chuỗi ISO 8601 (kể cả hậu tố `Z`). `certificate.issued_date` được trả về kiểu `date`, các trường khác kiểu `datetime`. |
| Có trong `BOOLEAN_FIELDS` (`user_lesson.completed`, `exam_submission.passed`) | Đổi sang `UInt8` 0/1, chấp nhận bool, số và chuỗi `true/1/t/y/yes`. |
| Số | Số thực có phần thập phân bằng 0 được ép về `int`. |
| `None` | Đổi thành chuỗi rỗng. |
| Còn lại | Ép sang chuỗi. |

Lỗi khi xử lý một message chỉ được ghi log, vòng lặp tiếp tục với message sau.

### Bước 4. Kho phân tích ClickHouse

[clickhouse/init-clickhouse.sql](clickhouse/init-clickhouse.sql) tạo database `lms_db` với 10 bảng `MergeTree`, `ORDER BY uid`. Cấu trúc giống bảng Postgres, có vài khác biệt về kiểu: `uid` và các khóa ngoại dùng `UUID`, ENUM thành `String`, boolean thành `UInt8`.

Các view dựng sẵn cho dashboard:

| View | Nội dung |
|---|---|
| `course_by_category_view` | Khóa học kèm tên danh mục và trạng thái |
| `students_view` | Danh sách học viên và ngày tạo |
| `favorite_courses_view` | Mỗi lượt đăng ký kèm tên khóa học, dùng để đếm khóa học phổ biến |
| `kpi_view` | Một dòng KPI: số chứng chỉ, số bài thi, số học viên, tổng doanh thu, số bài học, tổng số phút bài học |
| `income_by_category_view` | Số tiền thanh toán kèm danh mục, dùng để tính doanh thu theo danh mục |

### Bước 5. Trực quan hóa

Dashboard web trong `dashboard/` là giao diện chính, mô tả chi tiết ở mục [Dashboard web](#dashboard-web).

[superset/superset-init.sh](superset/superset-init.sh) chạy `superset db upgrade`, tạo tài khoản `admin` nếu chưa có, chạy `superset init` rồi khởi động server ở cổng 8088. Image đã cài sẵn driver `clickhouse-connect`.

## Mô hình dữ liệu

Sơ đồ ERD đầy đủ nằm trong [ERD and Schema.pdf](ERD%20and%20Schema.pdf).

```
users (instructor) ──< course >── category
                         │
            ┌────────────┼─────────────┬──────────────┐
            ▼            ▼             ▼              ▼
         lesson        exam       enrollment      payment
            │            │             ▲              ▲
            ▼            ▼             │              │
       user_lesson  exam_submission    └── users (student) ──┐
                                                             ▼
                                                        certificate
```

| Bảng | Khóa ngoại | Ràng buộc chính |
|---|---|---|
| `users` | | `email`, `username` duy nhất; `role` mặc định `student` |
| `category` | | `title`, `code` duy nhất |
| `course` | `instructor_uid → users`, `category_uid → category` | `price >= 0`, `start_date <= end_date` |
| `lesson` | `course_uid → course` (cascade) | `duration_seconds > 0` |
| `exam` | `course_uid → course` (cascade) | `passing_score >= 0`, `start_date <= dead_line` |
| `enrollment` | `course_uid`, `user_uid` | `UNIQUE(course_uid, user_uid)` |
| `payment` | `user_uid`, `course_uid` | `amount >= 0` |
| `user_lesson` | `user_uid`, `lesson_uid` | `UNIQUE(user_uid, lesson_uid)` |
| `exam_submission` | `exam_uid`, `user_uid` | `UNIQUE(exam_uid, user_uid)` |
| `certificate` | `course_uid`, `user_uid` | `code CHAR(8)` duy nhất |

Mỗi bảng có `uid` (UUID dạng text, khóa chính), `fid` (SERIAL) và `create_date`.

## Cấu trúc thư mục

```
.
├── airflow/
│   ├── Dockerfile                    # apache/airflow:2.9.2 + requirements
│   ├── requirements.txt              # faker, sqlalchemy, psycopg2-binary
│   ├── dags/
│   │   ├── user_flow_dag.py          # DAG chạy mỗi 10 giây
│   │   └── python_data_generator/
│   │       ├── models.py             # ORM SQLAlchemy cho 10 bảng
│   │       ├── user_flow.py          # Kịch bản hành trình học viên
│   │       └── Dockerfile            # Image chạy riêng trình sinh dữ liệu (không có trong compose)
│   ├── logs/                         # Log Airflow (bị gitignore)
│   └── plugins/
├── postgres-db/
│   ├── Dockerfile
│   ├── init-db.sql                   # Schema, ENUM, index
│   └── platform_setup.sql            # Dữ liệu nền: danh mục, giảng viên, khóa học, bài học, bài thi
├── register-postgres.json            # Cấu hình Debezium connector
├── scripts/register-debezium.sh      # Đăng ký connector khi Connect sẵn sàng
├── connect-plugins/                  # JDBC driver PostgreSQL cho Kafka Connect
├── kafka-consumer/
│   ├── Dockerfile                    # apache/spark:3.5.2 + kafka-python + clickhouse-driver
│   └── consumer.py                   # Kafka → chuẩn hóa → ClickHouse
├── clickhouse/
│   ├── Dockerfile
│   └── init-clickhouse.sql           # Bảng MergeTree và view dashboard
├── dashboard/
│   ├── Dockerfile                    # python:3.12-slim + uvicorn
│   ├── app.py                        # FastAPI: các API đọc ClickHouse
│   └── static/index.html             # Trang dashboard (HTML, CSS, JS thuần, biểu đồ SVG)
├── docs/                             # Ảnh chụp dashboard
├── superset/
│   ├── Dockerfile                    # apache/superset:5.0.0 + clickhouse-connect
│   └── superset-init.sh
├── docker-compose.yml
├── .env.example
└── ERD and Schema.pdf
```

## Cài đặt và chạy

### Yêu cầu

- Docker 24 trở lên, Docker Compose v2.
- Khoảng 6 đến 8 GB RAM trống cho cả stack (Kafka, Spark, ClickHouse, Airflow, Superset cùng chạy).

### Các bước

1. Clone repo:

   ```bash
   git clone https://github.com/huuthinh812/Classynex-Data-Platform.git
   cd Classynex-Data-Platform
   ```

2. Tạo file môi trường:

   ```bash
   cp .env.example .env
   ```

   `.env.example` đã có sẵn giá trị chạy được cho môi trường local, nên với lần chạy thử đầu tiên bạn không cần sửa gì. Tài khoản đăng nhập Airflow là `admin` / `admin`.

   Mật khẩu Postgres (`13785800`) được ghi cứng ở ba nơi: `POSTGRES_PASSWORD`/`AIRFLOW_DB_PASS`/`DATABASE_URL` trong `.env`, `database.password` trong `register-postgres.json` và `ENV POSTGRES_PASSWORD` trong `postgres-db/Dockerfile`. Nếu đổi mật khẩu thì đổi cả ba chỗ, nếu không Debezium hoặc Airflow sẽ không kết nối được.

   Các key trong `.env.example` là công khai. Trước khi triển khai ở bất kỳ đâu ngoài máy cá nhân, sinh Fernet key mới cho Airflow:

   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

3. Image Kafka và Zookeeper trong `docker-compose.yml` đang kéo qua mirror `docker.arvancloud.ir`. Nếu mirror này không truy cập được từ mạng của bạn, đổi thành image gốc:

   ```yaml
   image: confluentinc/cp-zookeeper:7.5.0
   image: confluentinc/cp-kafka:7.5.0
   ```

4. Build và khởi động:

   ```bash
   docker compose up --build -d
   ```

   Lần đầu mất vài phút để build image và khởi tạo DB. Theo dõi tiến trình:

   ```bash
   docker compose ps
   docker compose logs -f debezium-init spark-app
   ```

5. Truy cập giao diện:

   | Dịch vụ | URL | Tài khoản |
   |---|---|---|
   | Dashboard | http://localhost:8050 | không cần đăng nhập |
   | Airflow | http://localhost:8080 | `admin` / `admin` (giá trị `AIRFLOW_ADMIN_PASS`) |
   | Superset | http://localhost:8088 | `admin` / `admin` |
   | Spark master UI | http://localhost:8081 | |
   | Kafka Connect REST | http://localhost:8083/connectors | |
   | ClickHouse HTTP | http://localhost:8123 | `default`, mật khẩu trống |

DAG được bật sẵn (`DAGS_ARE_PAUSED_AT_CREATION=False`) nên dữ liệu bắt đầu chảy ngay khi scheduler chạy.

### Dừng và xóa dữ liệu

```bash
docker compose down        # dừng, giữ volume ClickHouse và Superset
docker compose down -v     # dừng và xóa luôn volume
```

Postgres không gắn volume, nên mỗi lần container `postgres` bị tạo lại thì dữ liệu nguồn và replication slot cũng mất theo.

## Kiểm tra pipeline đang chạy

Trạng thái connector Debezium:

```bash
curl -s http://localhost:8083/connectors/my-postgres-connector/status
```

Danh sách topic CDC:

```bash
docker exec kafka kafka-topics --bootstrap-server kafka:9092 --list | grep dbserver1
```

Xem vài message thô của bảng `users`:

```bash
docker exec kafka kafka-console-consumer --bootstrap-server kafka:9092 \
  --topic dbserver1.public.users --from-beginning --max-messages 3
```

Đếm số dòng ở nguồn và ở đích:

```bash
docker exec postgres psql -U postgres -d lms_db -c "SELECT count(*) FROM users;"
docker exec clickhouse clickhouse-client -q "SELECT count() FROM lms_db.users"
```

Xem KPI tổng hợp:

```bash
docker exec clickhouse clickhouse-client -q "SELECT * FROM lms_db.kpi_view FORMAT Vertical"
```

## Dashboard web

Mở http://localhost:8050 sau khi stack chạy. Trang gồm:

| Khối | Nội dung | API |
|---|---|---|
| Hàng KPI | Doanh thu ghi nhận, số học viên (kèm số mới trong 1 giờ), lượt đăng ký, bài học hoàn thành, tỷ lệ thi đạt, chứng chỉ | `/api/kpi` |
| Học viên mới mỗi phút | Biểu đồ đường, chọn 30 phút, 60 phút, 3 giờ hoặc 12 giờ; rê chuột để xem từng phút; có bảng xem số liệu | `/api/students_timeline?minutes=60` |
| Doanh thu theo danh mục | Cột ngang, sắp giảm dần | `/api/revenue_by_category` |
| Top 10 khóa học | Cột ngang theo lượt đăng ký, kèm cấp độ | `/api/top_courses?limit=10` |
| Phương thức thanh toán | Thanh chia phần theo tỷ lệ giao dịch và bảng số tiền | `/api/payment_methods` |
| Tỷ lệ thi đạt theo danh mục | Cột ngang trên thang 0 đến 100% | `/api/pass_rate_by_category` |
| Đăng ký gần nhất | 12 lượt đăng ký mới nhất | `/api/recent_enrollments?limit=12` |

Trang tự làm mới mỗi 5 giây (đổi được sang 15 giây, 1 phút hoặc tạm dừng), có chế độ sáng và tối theo hệ điều hành hoặc nút chuyển, và hiển thị giờ theo múi giờ của trình duyệt. Chấm trạng thái ở góc phải chuyển đỏ khi API không đọc được ClickHouse.

Mọi truy vấn đều khử trùng lặp theo `uid` (`uniqExact`, `any(...) GROUP BY uid`), vì consumer ghi thêm một dòng cho mỗi sự kiện CDC. Nhờ vậy số liệu trên dashboard không bị đếm đôi kể cả khi Debezium chụp lại snapshot.

Chạy riêng dashboard khi đã có ClickHouse:

```bash
cd dashboard
pip install -r requirements.txt
CLICKHOUSE_HOST=localhost uvicorn app:app --port 8050
```

Biến môi trường của dashboard: `CLICKHOUSE_HOST` (mặc định `clickhouse`), `CLICKHOUSE_HTTP_PORT` (`8123`), `CLICKHOUSE_DB`, `CLICKHOUSE_USER`, `CLICKHOUSE_PASSWORD`. Tài liệu API tự sinh có ở http://localhost:8050/docs.

![Dashboard ở chế độ tối](docs/dashboard-dark.png)

## Kết nối Superset với ClickHouse

Trong Superset, vào Settings → Database Connections → + Database, chọn ClickHouse Connect và dùng SQLAlchemy URI:

```
clickhousedb://default:@clickhouse:8123/lms_db
```

Sau đó thêm dataset từ các view `kpi_view`, `income_by_category_view`, `favorite_courses_view`, `course_by_category_view`, `students_view`. Một số biểu đồ gợi ý:

- Big Number cho từng cột của `kpi_view`.
- Bar chart doanh thu theo `category_title` từ `income_by_category_view` (SUM `amount`).
- Bar chart top khóa học theo số lượt đăng ký từ `favorite_courses_view` (COUNT `enrollment_uid`).
- Line chart số học viên mới theo thời gian từ `students_view` (COUNT theo `create_date`, gom theo phút hoặc giờ).

## Biến môi trường

| Nhóm | Biến | Ghi chú |
|---|---|---|
| PostgreSQL | `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Dùng cho container `postgres` và healthcheck |
| | `DATABASE_URL` | Chuỗi kết nối SQLAlchemy cho trình sinh dữ liệu |
| Kafka Connect | `BOOTSTRAP_SERVERS` | `kafka:9092` |
| | `GROUP_ID`, `CONFIG_STORAGE_TOPIC`, `OFFSET_STORAGE_TOPIC`, `STATUS_STORAGE_TOPIC` | Topic nội bộ của Connect |
| | `OFFSET_FLUSH_INTERVAL_MS` | Chu kỳ flush offset |
| Airflow | `AIRFLOW_DB_USER`, `AIRFLOW_DB_PASS`, `AIRFLOW_DB_HOST`, `AIRFLOW_DB_NAME` | Metadata DB của Airflow, đồng thời là DB trình sinh dữ liệu ghi vào |
| | `AIRFLOW_FERNET_KEY`, `AIRFLOW__WEBSERVER__SECRET_KEY` | Khóa bảo mật |
| | `AIRFLOW_ADMIN_PASS`, `AIRFLOW_UID`, `AIRFLOW_GID`, `AIRFLOW__WEBSERVER__BASE_URL` | |
| ClickHouse | `CLICKHOUSE_DB`, `CLICKHOUSE_USER`, `CLICKHOUSE_PASSWORD` | `consumer.py` đang kết nối cứng tới `clickhouse:9000` bằng user `default` |
| Superset | `SUPERSET_SECRET_KEY`, `SUPERSET_LOAD_EXAMPLES`, `SUPERSET_ENV` | |
| Spark | `SPARK_MASTER_URL`, `SPARK_WORKER_MEMORY`, `SPARK_WORKER_CORES` | |

## Giới hạn hiện tại và hướng mở rộng

Consumer hiện là một vòng lặp Python đơn luồng dùng `kafka-python`. Nó được khởi chạy bằng `spark-submit` nhưng không dùng API Spark, nên cụm Spark master/worker chưa tham gia xử lý. Muốn tận dụng Spark thì viết lại bằng Spark Structured Streaming (`readStream.format("kafka")` rồi `foreachBatch` ghi vào ClickHouse).

Sự kiện update được ghi thêm thành một dòng mới chứ không ghi đè, nên một `uid` có thể xuất hiện nhiều lần trong ClickHouse. Có thể đổi engine sang `ReplacingMergeTree(create_date)` hoặc thêm cột phiên bản lấy từ `source.lsn` của Debezium, rồi truy vấn với `FINAL`.

Consumer insert từng dòng một. ClickHouse chạy tốt hơn nhiều khi insert theo lô, ví dụ gom 1000 message hoặc mỗi vài giây một lần.

`consumer_timeout_ms=60000` làm vòng lặp kết thúc nếu 60 giây không có message. Container sẽ được Docker khởi động lại nhờ `restart: unless-stopped`, nhưng đặt timeout lớn hơn hoặc bỏ hẳn thì hợp lý hơn.

Cột `exam_submission.instructor_check_date` luôn rỗng vì trình sinh dữ liệu không điền nó. Repo gốc khai báo cột này là `DateTime` không nullable nên insert của bảng bị lỗi; repo này đã đổi sang `Nullable(DateTime)`. Nếu bạn thêm cột thời gian có thể rỗng, khai báo `Nullable` tương tự.

Debezium đang theo dõi mọi bảng trong `lms_db`, kể cả các bảng metadata của Airflow, nên Kafka có thêm nhiều topic không dùng tới. Thêm `"table.include.list": "public.users,public.course,..."` vào `register-postgres.json` để chỉ giữ 10 bảng nghiệp vụ, hoặc tách Airflow sang database riêng.

Trình sinh dữ liệu luôn cho học viên hoàn thành 100% bài học, chỉ làm bài thi đầu tiên và để thanh toán ở trạng thái `pending`. Thêm xác suất bỏ học, thanh toán thất bại hay học dở sẽ cho dashboard có dữ liệu sát thực tế hơn.

Mật khẩu Postgres đang nằm trong `register-postgres.json` và các Dockerfile. Khi đưa lên môi trường thật nên chuyển sang biến môi trường hoặc secret manager, và dùng `FileConfigProvider` của Kafka Connect cho cấu hình connector.

## Giấy phép và nguồn

Dựa trên [mohammad-safaie/lms](https://github.com/mohammad-safaie/lms). Repo gốc không kèm file license; hãy liên hệ tác giả gốc trước khi dùng cho mục đích thương mại.
