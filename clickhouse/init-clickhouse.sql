CREATE DATABASE IF NOT EXISTS lms_db;

USE lms_db;

-- Users
CREATE TABLE IF NOT EXISTS users (
    uid UUID,
    fid UInt32,
    first_name String,
    last_name String,
    email String,
    username String,
    password String,
    role String,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Category
CREATE TABLE IF NOT EXISTS category (
    uid UUID,
    fid UInt32,
    title String,
    code String,
    description String,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Course
CREATE TABLE IF NOT EXISTS course (
    uid UUID,
    fid UInt32,
    instructor_uid UUID,
    category_uid UUID,
    title String,
    code String,
    description String,
    level String,
    price Int32,
    status String,
    start_date Date,
    end_date Date,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Lesson
CREATE TABLE IF NOT EXISTS lesson (
    uid UUID,
    fid UInt32,
    course_uid UUID,
    title String,
    description String,
    content_url String,
    duration_seconds Int32,
    status String,
    start_date DateTime,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Exam
CREATE TABLE IF NOT EXISTS exam (
    uid UUID,
    fid UInt32,
    course_uid UUID,
    title String,
    description String,
    passing_score UInt16,
    content_url String,
    start_date DateTime,
    dead_line DateTime,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Enrollment
CREATE TABLE IF NOT EXISTS enrollment (
    uid UUID,
    fid UInt32,
    course_uid UUID,
    user_uid UUID,
    enrollment_date DateTime,
    status String,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Payment
CREATE TABLE IF NOT EXISTS payment (
    uid UUID,
    fid UInt32,
    user_uid UUID,
    course_uid UUID,
    amount Int32,
    pay_date DateTime,
    method String,
    status String,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- User_Lesson
CREATE TABLE IF NOT EXISTS user_lesson (
    uid UUID,
    fid UInt32,
    user_uid UUID,
    lesson_uid UUID,
    progress_seconds Int32,
    completed UInt8,
    last_watch_date DateTime,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Exam_Submission
CREATE TABLE IF NOT EXISTS exam_submission (
    uid UUID,
    fid UInt32,
    exam_uid UUID,
    user_uid UUID,
    user_content_file String,
    user_description String,
    user_exam_date DateTime,
    instructor_check_date Nullable(DateTime),
    instructor_description String,
    score UInt16,
    passed UInt8,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;

-- Certificate
CREATE TABLE IF NOT EXISTS certificate (
    uid UUID,
    fid UInt32,
    code String,
    course_uid UUID,
    user_uid UUID,
    certificate_url String,
    user_description String,
    issued_date Date,
    create_date DateTime
) ENGINE = MergeTree()
ORDER BY uid;




-- Dashboard Queries : 

CREATE VIEW course_by_category_view AS
SELECT
    co.uid AS course_uid,
    c.title AS category_title,
    co.status
FROM course co
JOIN category c
    ON co.category_uid = c.uid;


CREATE VIEW students_view AS
SELECT
    uid AS student_uid,
    role,
    create_date
FROM users
WHERE role = 'student';


CREATE VIEW favorite_courses_view AS
SELECT
    e.uid AS enrollment_uid,
    c.title AS course_title
FROM enrollment e
JOIN course c
    ON e.course_uid = c.uid;


CREATE OR REPLACE VIEW kpi_view AS
SELECT
    (SELECT count() FROM certificate) AS certificate_count,
    (SELECT count() FROM exam) AS exam__count,
    (SELECT count() FROM users WHERE role = 'student') AS student_count,
    (SELECT sum(amount) FROM payment) AS total_income,
    (SELECT count() FROM lesson) AS lesson_count,
    (SELECT sum(duration_seconds) / 60 FROM lesson) AS total_lesson_minutes;



CREATE VIEW income_by_category_view AS
SELECT
    p.amount,
    cat.title AS category_title
FROM payment p
JOIN course cr ON p.course_uid = cr.uid
JOIN category cat ON cr.category_uid = cat.uid;
