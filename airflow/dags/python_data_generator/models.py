import uuid
from datetime import date, datetime
from sqlalchemy import (
    Column, String, Integer, SmallInteger, DateTime, Date, Boolean,
    ForeignKey, CheckConstraint, text
)
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM, CHAR
from sqlalchemy.orm import declarative_base

Base = declarative_base()

# -------------------------
# Helper for Postgres ENUM (existing types in DB)
# -------------------------
def pg_enum(name, values):
    return PG_ENUM(*values, name=name, create_type=False)


# -------------------------
# Users
# -------------------------
class Users(Base):
    __tablename__ = "users"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), unique=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(100))
    role = Column(pg_enum("users_role", ("instructor", "student")), nullable=False, server_default=text("'student'"))
    create_date = Column(DateTime, default=datetime.utcnow)


# -------------------------
# Category
# -------------------------
class Category(Base):
    __tablename__ = "category"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(50), nullable=False, unique=True)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(String(255))
    create_date = Column(DateTime, default=datetime.utcnow)


# -------------------------
# Course
# -------------------------
class Course(Base):
    __tablename__ = "course"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    instructor_uid = Column(String, ForeignKey("users.uid"))
    category_uid = Column(String, ForeignKey("category.uid"))
    title = Column(String(50), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(String(255))
    level = Column(pg_enum("course_level", ("beginner", "intermediate", "advanced")), nullable=False)
    price = Column(Integer, nullable=False)
    status = Column(pg_enum("course_status", ("draft", "published", "archived")), nullable=False, server_default=text("'draft'"))
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    create_date = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (
        CheckConstraint("price >= 0", name="course_price_non_negative"),
        CheckConstraint("start_date <= end_date", name="course_date_check"),
    )


# -------------------------
# Lesson
# -------------------------
class Lesson(Base):
    __tablename__ = "lesson"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    course_uid = Column(String, ForeignKey("course.uid", ondelete="CASCADE"))
    title = Column(String(50), nullable=False)
    description = Column(String(255))
    content_url = Column(String(255))
    duration_seconds = Column(Integer, nullable=False)
    status = Column(pg_enum("lesson_status", ("pending", "active", "completed")), nullable=False, server_default=text("'pending'"))
    start_date = Column(DateTime, nullable=False)
    create_date = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (
        CheckConstraint("duration_seconds > 0", name="lesson_duration_positive"),
    )


# -------------------------
# Exam
# -------------------------
class Exam(Base):
    __tablename__ = "exam"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    course_uid = Column(String, ForeignKey("course.uid", ondelete="CASCADE"))
    title = Column(String(50), nullable=False)
    description = Column(String(255))
    passing_score = Column(SmallInteger, nullable=False)
    content_url = Column(String(255))
    start_date = Column(DateTime, nullable=False)
    dead_line = Column(DateTime, nullable=False)
    create_date = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (
        CheckConstraint("passing_score >= 0", name="exam_passing_nonnegative"),
        CheckConstraint("start_date <= dead_line", name="exam_date_check"),
    )


# -------------------------
# Enrollment
# -------------------------
class Enrollment(Base):
    __tablename__ = "enrollment"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    course_uid = Column(String, ForeignKey("course.uid"))
    user_uid = Column(String, ForeignKey("users.uid"))
    enrollment_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    status = Column(pg_enum("enrollment_status", ("enrolled", "cancelled", "completed")), nullable=False, server_default=text("'enrolled'"))
    create_date = Column(DateTime, default=datetime.utcnow)


# -------------------------
# Payment
# -------------------------
class Payment(Base):
    __tablename__ = "payment"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_uid = Column(String, ForeignKey("users.uid"))
    course_uid = Column(String, ForeignKey("course.uid"))
    amount = Column(Integer, nullable=False)
    pay_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    method = Column(pg_enum("payment_method", ("credit_card", "paypal", "bank_transfer")), nullable=False)
    status = Column(pg_enum("payment_status", ("pending", "paid", "failed")), nullable=False, server_default=text("'pending'"))
    create_date = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (CheckConstraint("amount >= 0", name="payment_amount_nonnegative"),)


# -------------------------
# UserLesson
# -------------------------
class UserLesson(Base):
    __tablename__ = "user_lesson"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_uid = Column(String, ForeignKey("users.uid"))
    lesson_uid = Column(String, ForeignKey("lesson.uid"))
    progress_seconds = Column(Integer, nullable=False)
    completed = Column(Boolean, nullable=False, default=False)
    last_watch_date = Column(DateTime)
    create_date = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (CheckConstraint("progress_seconds >= 0", name="user_lesson_progress_nonnegative"),)


# -------------------------
# ExamSubmission
# -------------------------
class ExamSubmission(Base):
    __tablename__ = "exam_submission"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    exam_uid = Column(String, ForeignKey("exam.uid"))
    user_uid = Column(String, ForeignKey("users.uid"))
    user_content_file = Column(String(255))
    user_description = Column(String(255))
    user_exam_date = Column(DateTime, nullable=False)
    instructor_check_date = Column(DateTime)
    instructor_description = Column(String(255))
    score = Column(SmallInteger, CheckConstraint("score >= 0"), nullable=True)
    passed = Column(Boolean, default=False)
    create_date = Column(DateTime, default=datetime.utcnow)


# -------------------------
# Certificate
# -------------------------
class Certificate(Base):
    __tablename__ = "certificate"
    uid = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(CHAR(8), nullable=False, unique=True)
    course_uid = Column(String, ForeignKey("course.uid"))
    user_uid = Column(String, ForeignKey("users.uid"))
    certificate_url = Column(String(255))
    user_description = Column(String(255))
    issued_date = Column(Date, nullable=False, default=date.today)
    create_date = Column(DateTime, default=datetime.utcnow)
