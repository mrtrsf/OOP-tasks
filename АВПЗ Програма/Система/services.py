"""Application services: authentication, learning workflows and role checks."""
from __future__ import annotations

from typing import Any

from .code_runner import CodeRunner
from .database import Database
from .models import User
from .security import verify_password


class AuthService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def login(self, email: str, password: str) -> User:
        if not email.strip() or not password:
            raise ValueError("Введіть електронну пошту та пароль.")
        row = self.db.get_user_by_email(email)
        if row is None or not bool(row["is_active"]):
            raise ValueError("Не вдалося увійти. Перевірте облікові дані або стан облікового запису.")
        if not verify_password(password, bytes(row["password_salt"]), bytes(row["password_hash"])):
            raise ValueError("Не вдалося увійти. Перевірте облікові дані або стан облікового запису.")
        return self.db.user_from_row(row)


class LearningService:
    def __init__(self, db: Database, runner: CodeRunner | None = None) -> None:
        self.db = db
        self.runner = runner or CodeRunner()

    @staticmethod
    def require_role(user: User, *roles: str) -> None:
        if user.role not in roles:
            raise PermissionError("Недостатньо прав для виконання цієї операції.")

    def submit_solution(self, user: User, task_id: int, source_code: str) -> dict[str, Any]:
        """Check one student's code, persist its attempt and update progress on success."""
        self.require_role(user, "student")
        task = self.db.get_task(task_id)
        if task is None or not bool(task["is_published"]):
            raise ValueError("Завдання не знайдено або воно недоступне.")
        enrolled = self.db.row(
            "SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?",
            (user.user_id, int(task["course_id"])),
        )
        if enrolled is None:
            raise PermissionError("Це завдання не належить до призначеного вам курсу.")
        if len(source_code) > 20_000:
            raise ValueError("Розмір програмного коду перевищує 20 000 символів.")
        cases = [dict(row) for row in self.db.get_test_cases(task_id)]
        if not cases:
            raise ValueError("Для цього завдання ще не налаштовано тестові випадки.")
        checked = self.runner.check(source_code, cases)
        attempt_id = self.db.save_attempt(
            user.user_id, task_id, source_code, checked["status"], checked["summary"],
            checked["duration_ms"], checked["results"],
        )
        checked["attempt_id"] = attempt_id
        return checked

    def create_task(
        self, user: User, topic_id: int, title: str, statement: str, starter_code: str,
        test_cases: list[tuple[str, str]], difficulty: str = "Початковий",
    ) -> int:
        self.require_role(user, "teacher", "admin")
        return self.db.create_task(user, topic_id, title, statement, starter_code, test_cases, difficulty)

    def add_feedback(self, user: User, message: str) -> None:
        if user.role != "student":
            raise PermissionError("Надсилання навчального відгуку доступне студенту.")
        self.db.add_feedback(user.user_id, message)
