CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ===========================
-- Enumerated Types
-- ===========================

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'users_role') THEN
        CREATE TYPE users_role AS ENUM ('instructor', 'student');
    END IF;
END$$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'course_level') THEN
        CREATE TYPE course_level AS ENUM ('beginner', 'intermediate', 'advanced');
    END IF;
END$$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'course_status') THEN
        CREATE TYPE course_status AS ENUM ('draft', 'published', 'archived');
    END IF;
END$$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'lesson_status') THEN
        CREATE TYPE lesson_status AS ENUM ('pending', 'active', 'completed');
    END IF;
END$$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'enrollment_status') THEN
        CREATE TYPE enrollment_status AS ENUM ('enrolled', 'cancelled', 'completed');
    END IF;
END$$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'payment_method') THEN
        CREATE TYPE payment_method AS ENUM ('credit_card', 'paypal', 'bank_transfer');
    END IF;
END$$;

DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'payment_status') THEN
        CREATE TYPE payment_status AS ENUM ('pending', 'paid', 'failed');
    END IF;
END$$;



-- ===========================
-- Tables
-- ===========================

-- Users
CREATE TABLE IF NOT EXISTS users (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(100), 
    role users_role NOT NULL DEFAULT 'student',
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW()
);

-- Category
CREATE TABLE IF NOT EXISTS category (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    title VARCHAR(50) NOT NULL UNIQUE,
    code VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255),
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW()
);

-- Course
CREATE TABLE IF NOT EXISTS course (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    instructor_uid TEXT REFERENCES users(uid),
    category_uid TEXT REFERENCES category(uid),
    title VARCHAR(50) NOT NULL,
    code VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255),
    level course_level NOT NULL,
    price INTEGER NOT NULL CHECK (price >= 0),
    status course_status NOT NULL DEFAULT 'draft',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    CHECK (start_date <= end_date)
);

-- Lesson
CREATE TABLE IF NOT EXISTS lesson (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    course_uid TEXT REFERENCES course(uid) ON DELETE CASCADE,
    title VARCHAR(50) NOT NULL,
    description VARCHAR(255),
    content_url VARCHAR(255),
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds > 0),
    status lesson_status NOT NULL DEFAULT 'pending',
    start_date TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW()
);

-- Exam
CREATE TABLE IF NOT EXISTS exam (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    course_uid TEXT REFERENCES course(uid) ON DELETE CASCADE,
    title VARCHAR(50) NOT NULL,
    description VARCHAR(255),
    passing_score SMALLINT NOT NULL CHECK (passing_score >= 0),
    content_url VARCHAR(255),
    start_date TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    dead_line TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    CHECK (start_date <= dead_line)
);

-- Enrollment
CREATE TABLE IF NOT EXISTS enrollment (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    course_uid TEXT REFERENCES course(uid),
    user_uid TEXT REFERENCES users(uid),
    enrollment_date TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
    status enrollment_status NOT NULL DEFAULT 'enrolled',
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    UNIQUE(course_uid, user_uid)
);

-- Payment
CREATE TABLE IF NOT EXISTS payment (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    user_uid TEXT REFERENCES users(uid),
    course_uid TEXT REFERENCES course(uid),
    amount INTEGER NOT NULL CHECK (amount >= 0),
    pay_date TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
    method payment_method NOT NULL,
    status payment_status NOT NULL DEFAULT 'pending',
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW()
);

-- User_Lesson 
CREATE TABLE IF NOT EXISTS user_lesson (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    user_uid TEXT REFERENCES users(uid),
    lesson_uid TEXT REFERENCES lesson(uid),
    progress_seconds INTEGER NOT NULL CHECK (progress_seconds >= 0),
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    last_watch_date TIMESTAMP WITHOUT TIME ZONE,
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    UNIQUE(user_uid, lesson_uid)
);

-- Exam Submission
CREATE TABLE IF NOT EXISTS exam_submission (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    exam_uid TEXT REFERENCES exam(uid),
    user_uid TEXT REFERENCES users(uid),
    user_content_file VARCHAR(255),
    user_description VARCHAR(255),
    user_exam_date TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    instructor_check_date TIMESTAMP WITHOUT TIME ZONE,
    instructor_description VARCHAR(255),
    score SMALLINT CHECK (score >= 0),
    passed BOOLEAN DEFAULT FALSE,
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    UNIQUE(exam_uid, user_uid)
);

-- Certificate
CREATE TABLE IF NOT EXISTS certificate (
    uid TEXT PRIMARY KEY DEFAULT uuid_generate_v4(),
    fid SERIAL,
    code CHAR(8) NOT NULL UNIQUE,
    course_uid TEXT REFERENCES course(uid),
    user_uid TEXT REFERENCES users(uid),
    certificate_url VARCHAR(255),
    user_description VARCHAR(255),
    issued_date DATE NOT NULL DEFAULT CURRENT_DATE,
    create_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW()
);


CREATE INDEX IF NOT EXISTS idx_course_instructor_uid ON course (instructor_uid);
CREATE INDEX IF NOT EXISTS idx_lesson_course_uid ON lesson (course_uid);
CREATE INDEX IF NOT EXISTS idx_exam_course_uid ON exam (course_uid);
CREATE INDEX IF NOT EXISTS idx_enrollment_user_uid ON enrollment (user_uid);
CREATE INDEX IF NOT EXISTS idx_payment_user_uid ON payment (user_uid);
CREATE INDEX IF NOT EXISTS idx_user_lesson_user_uid ON user_lesson (user_uid);
CREATE INDEX IF NOT EXISTS idx_exam_submission_user_uid ON exam_submission (user_uid);