import os
import random
import uuid
from datetime import datetime, timedelta, date
from typing import List

from faker import Faker
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from python_data_generator.models import (
    Base,
    Users,
    Category,
    Course,
    Lesson,
    Exam,
    Enrollment,
    Payment,
    UserLesson,
    ExamSubmission,
    Certificate,
)

fake = Faker()


def make_session() -> Session:
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL environment variable is missing")

    try:
        engine = create_engine(db_url)
        Base.metadata.create_all(engine)
        return sessionmaker(bind=engine)()
    except Exception as e:
        raise RuntimeError(f"Error connecting to database: {e}")


class UserFlow:
    def __init__(self, db: Session):
        if db is None:
            raise ValueError("Session cannot be None")
        self.db = db

    def _commit(self):
        try:
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            raise RuntimeError(f"Database commit failed: {e}")

    # ------------------------------------------------------
    # USERS
    # ------------------------------------------------------
    def create_student(self) -> Users:
        try:
            user = Users(
                uid=str(uuid.uuid4()),
                first_name=fake.first_name(),
                last_name=fake.last_name(),
                email=fake.unique.email(),
                username=fake.unique.user_name(),
                password=fake.password(),
                role="student",
            )
            self.db.add(user)
            self._commit()
            return user
        except Exception as e:
            raise RuntimeError(f"Failed to create student: {e}")

    # ------------------------------------------------------
    # FETCH EXISTING COURSES
    # ------------------------------------------------------
    def get_existing_courses(self) -> List[Course]:
        courses = self.db.query(Course).all()
        if not courses:
            raise RuntimeError("No courses found in system.")
        return courses

    # ------------------------------------------------------
    # GET LESSONS & EXAM FOR A COURSE
    # ------------------------------------------------------
    def get_course_lessons(self, course_uid: str) -> List[Lesson]:
        return self.db.query(Lesson).filter_by(course_uid=course_uid).all()

    def get_course_exam(self, course_uid: str) -> Exam:
        return self.db.query(Exam).filter_by(course_uid=course_uid).first()

    # ------------------------------------------------------
    # ENROLLMENT
    # ------------------------------------------------------
    def enroll(self, student: Users, course: Course) -> Enrollment:
        try:
            enrollment = Enrollment(
                uid=str(uuid.uuid4()),
                user_uid=student.uid,
                course_uid=course.uid,
            )
            self.db.add(enrollment)
            self._commit()
            return enrollment
        except Exception as e:
            raise RuntimeError(f"Failed to enroll student: {e}")

    # ------------------------------------------------------
    # PAYMENT
    # ------------------------------------------------------
    def pay(self, student: Users, course: Course) -> Payment:
        try:
            payment = Payment(
                uid=str(uuid.uuid4()),
                user_uid=student.uid,
                course_uid=course.uid,
                amount=course.price,
                method=random.choice(["credit_card", "paypal", "bank_transfer"]),
            )
            self.db.add(payment)
            self._commit()
            return payment
        except Exception as e:
            raise RuntimeError(f"Failed to record payment: {e}")

    # ------------------------------------------------------
    # COMPLETE LESSONS
    # ------------------------------------------------------
    def complete_lessons(self, student: Users, lessons: List[Lesson]) -> List[UserLesson]:
        try:
            result = []
            for lesson in lessons:
                ul = UserLesson(
                    uid=str(uuid.uuid4()),
                    user_uid=student.uid,
                    lesson_uid=lesson.uid,
                    progress_seconds=lesson.duration_seconds,
                    completed=True,
                    last_watch_date=datetime.utcnow(),
                )
                self.db.add(ul)
                result.append(ul)

            self._commit()
            return result
        except Exception as e:
            raise RuntimeError(f"Failed to complete lessons: {e}")

    # ------------------------------------------------------
    # TAKE EXAM
    # ------------------------------------------------------
    def submit_exam(self, student: Users, exam: Exam) -> ExamSubmission:
        try:
            score = random.randint(40, 100)
            submission = ExamSubmission(
                uid=str(uuid.uuid4()),
                user_uid=student.uid,
                exam_uid=exam.uid,
                user_exam_date=datetime.utcnow(),
                score=score,
                passed=score >= exam.passing_score,
            )
            self.db.add(submission)
            self._commit()
            return submission
        except Exception as e:
            raise RuntimeError(f"Failed to submit exam: {e}")

    # ------------------------------------------------------
    # CERTIFICATE
    # ------------------------------------------------------
    def issue_certificate(self, student: Users, course: Course) -> Certificate:
        try:
            cert = Certificate(
                uid=str(uuid.uuid4()),
                code=fake.unique.lexify(text="CERT????"),
                user_uid=student.uid,
                course_uid=course.uid,
                issued_date=date.today(),
            )
            self.db.add(cert)
            self._commit()
            return cert
        except Exception as e:
            raise RuntimeError(f"Failed to issue certificate: {e}")

    # ------------------------------------------------------
    # FULL USER JOURNEY
    # ------------------------------------------------------
    def generate_user_flow(self):
        try:
            student = self.create_student()

            existing_courses = self.get_existing_courses()

            selected_courses = random.sample(existing_courses, random.randint(1, 4))

            for course in selected_courses:
                self.enroll(student, course)
                self.pay(student, course)

                lessons = self.get_course_lessons(course.uid)
                self.complete_lessons(student, lessons)

                exam = self.get_course_exam(course.uid)
                if exam:
                    submission = self.submit_exam(student, exam)
                    if submission.passed:
                        self.issue_certificate(student, course)

            return "Student journey completed"

        except Exception as e:
            raise RuntimeError(f"User flow failed: {e}")
