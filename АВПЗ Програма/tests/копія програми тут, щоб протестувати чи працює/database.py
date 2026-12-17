"""SQLite persistence layer for Information-system prototype.

The schema follows the project's SRS domain.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .models import User
from .security import hash_password

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS study_groups (
    group_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_salt BLOB NOT NULL,
    password_hash BLOB NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('student','teacher','admin')),
    group_id INTEGER REFERENCES study_groups(group_id) ON DELETE SET NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS courses (
    course_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'Python 3',
    level TEXT NOT NULL DEFAULT 'Початковий',
    published INTEGER NOT NULL DEFAULT 1 CHECK (published IN (0,1)),
    teacher_id INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS topics (
    topic_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS materials (
    material_id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    sample_code TEXT NOT NULL DEFAULT '',
    material_type TEXT NOT NULL DEFAULT 'Теорія',
    position INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tasks (
    task_id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    statement TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT 'Початковий',
    starter_code TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'Python 3',
    time_limit_ms INTEGER NOT NULL DEFAULT 2000,
    is_published INTEGER NOT NULL DEFAULT 1 CHECK (is_published IN (0,1)),
    created_by INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS test_cases (
    test_case_id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    input_data TEXT NOT NULL DEFAULT '',
    expected_output TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1))
);
CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    group_id INTEGER REFERENCES study_groups(group_id) ON DELETE SET NULL,
    enrolled_at TEXT NOT NULL,
    UNIQUE(user_id, course_id)
);
CREATE TABLE IF NOT EXISTS attempts (
    attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    task_id INTEGER NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    source_code TEXT NOT NULL,
    status TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    submitted_at TEXT NOT NULL,
    duration_ms INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS test_results (
    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL REFERENCES attempts(attempt_id) ON DELETE CASCADE,
    test_case_id INTEGER REFERENCES test_cases(test_case_id) ON DELETE SET NULL,
    status TEXT NOT NULL,
    expected_output TEXT NOT NULL DEFAULT '',
    actual_output TEXT NOT NULL DEFAULT '',
    diagnostics TEXT NOT NULL DEFAULT '',
    duration_ms INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS progress (
    progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    task_id INTEGER NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0,1)),
    completed_at TEXT,
    UNIQUE(user_id, task_id)
);
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_topics_course ON topics(course_id, position);
CREATE INDEX IF NOT EXISTS idx_tasks_topic ON tasks(topic_id, is_published);
CREATE INDEX IF NOT EXISTS idx_attempts_student ON attempts(student_id, submitted_at DESC);
CREATE INDEX IF NOT EXISTS idx_attempts_task ON attempts(task_id, submitted_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_cases_task ON test_cases(task_id, position);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """Owns one SQLite connection and all project persistence operations."""

    def __init__(self, path: str | Path = "data/avpz_learning.db") -> None:
        self.path = Path(path)
        if str(path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path), timeout=10)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")
        self.conn.executescript(SCHEMA)
        self.seed_demo_data()

    def close(self) -> None:
        self.conn.close()

    def rows(self, sql: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        return self.conn.execute(sql, tuple(params)).fetchall()

    def row(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Row | None:
        return self.conn.execute(sql, tuple(params)).fetchone()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, tuple(params))

    def user_from_row(self, row: sqlite3.Row | dict[str, Any]) -> User:
        return User(
            user_id=int(row["user_id"]),
            full_name=str(row["full_name"]),
            email=str(row["email"]),
            role=str(row["role"]),
            group_name=row["group_name"] if "group_name" in row.keys() else None,
            is_active=bool(row["is_active"]),
        )  # type: ignore[arg-type]

    def get_user_by_email(self, email: str) -> sqlite3.Row | None:
        return self.row(
            "SELECT u.*, g.name AS group_name FROM users u "
            "LEFT JOIN study_groups g ON g.group_id=u.group_id WHERE u.email=? COLLATE NOCASE",
            (email.strip(),),
        )

    def get_user(self, user_id: int) -> User | None:
        row = self.row(
            "SELECT u.*, g.name AS group_name FROM users u "
            "LEFT JOIN study_groups g ON g.group_id=u.group_id WHERE u.user_id=?",
            (user_id,),
        )
        return self.user_from_row(row) if row else None

    def seed_demo_data(self) -> None:
        """Create an immediately demonstrable single-course Python 3 environment."""
        if self.row("SELECT 1 FROM users LIMIT 1"):
            return
        with self.conn:
            group_id = self.execute(
                "INSERT INTO study_groups(name, description) VALUES (?,?)",
                ("ІК-52", "Демонстраційна навчальна група"),
            ).lastrowid
            demo_users = [
                ("Олена Коваленко", "student@demo.local", "student123", "student", group_id),
                ("Андрій Шевченко", "student2@demo.local", "student123", "student", group_id),
                ("Олена Гриб'юк", "teacher@demo.local", "teacher123", "teacher", None),
                ("Адміністратор системи", "admin@demo.local", "admin123", "admin", None),
            ]
            ids: dict[str, int] = {}
            for name, email, password, role, gid in demo_users:
                salt, digest = hash_password(password)
                uid = self.execute(
                    "INSERT INTO users(full_name,email,password_salt,password_hash,role,group_id,created_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (name, email, salt, digest, role, gid, utc_now()),
                ).lastrowid
                ids[email] = int(uid)
            course_id = int(self.execute(
                "INSERT INTO courses(title,description,language,level,published,teacher_id,created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                ("Основи Python 3", "Пілотний курс для опрацювання базових конструкцій Python та виконання практичних завдань.",
                 "Python 3", "Початковий", 1, ids["teacher@demo.local"], utc_now()),
            ).lastrowid)
            for email in ("student@demo.local", "student2@demo.local"):
                self.execute(
                    "INSERT INTO enrollments(user_id,course_id,group_id,enrolled_at) VALUES (?,?,?,?)",
                    (ids[email], course_id, group_id, utc_now()),
                )
            topics = [
                ("Вступ до Python", "Знайомство з мовою, запуском програм і базовим виведенням даних."),
                ("Змінні та типи даних", "Зберігання значень, введення даних і перетворення типів."),
                ("Умовні конструкції", "Вибір дій залежно від значень і логічних умов."),
                ("Цикли", "Повторення операцій за допомогою for та while."),
                ("Функції", "Створення функцій, параметри та повернення результату."),
            ]
            topic_ids: list[int] = []
            for position, (title, summary) in enumerate(topics, start=1):
                topic_ids.append(int(self.execute(
                    "INSERT INTO topics(course_id,title,summary,position) VALUES (?,?,?,?)",
                    (course_id, title, summary, position),
                ).lastrowid))
            material_rows = [
                (topic_ids[0], "Перша програма", "Python виконує інструкції послідовно. Функція print() виводить значення, а input() читає текст із введення.",
                 'print("Привіт, світе!")', "Теорія", 1),
                (topic_ids[1], "Введення та перетворення типів", "input() повертає текст. Для числових обчислень перетворіть його за допомогою int() або float().",
                 "name = input()\nage = int(input())\nprint(name, age)", "Теорія", 1),
                (topic_ids[2], "Умови if / else", "Умова визначає, який блок коду виконується. Для порівняння використовуються ==, !=, <, >, <= та >=.",
                 'number = int(input())\nif number % 2 == 0:\n    print("Парне")\nelse:\n    print("Непарне")', "Теорія", 1),
                (topic_ids[3], "Цикл for", "Цикл for перебирає елементи послідовності. range(n) створює послідовність цілих чисел від 0 до n-1.",
                 "n = int(input())\ntotal = 0\nfor value in range(1, n + 1):\n    total += value\nprint(total)", "Теорія", 1),
                (topic_ids[4], "Оголошення функцій", "Функція оголошується ключовим словом def. return повертає результат виклику.",
                 "def factorial(n):\n    result = 1\n    for value in range(2, n + 1):\n        result *= value\n    return result\n\nprint(factorial(int(input())))", "Теорія", 1),
            ]
            self.conn.executemany(
                "INSERT INTO materials(topic_id,title,body,sample_code,material_type,position) VALUES (?,?,?,?,?,?)",
                material_rows,
            )
            task_specs = [
                (topic_ids[1], "Сума двох чисел", "Зчитайте два цілі числа з окремих рядків і виведіть їхню суму.",
                 "a = int(input())\nb = int(input())\nprint(a + b)", "Початковий", [("2\n3\n", "5"), ("-4\n9\n", "5"), ("0\n0\n", "0")]),
                (topic_ids[2], "Парне чи непарне", "Зчитайте ціле число. Виведіть «Парне», якщо воно парне, інакше — «Непарне».",
                 'number = int(input())\nif number % 2 == 0:\n    print("Парне")\nelse:\n    print("Непарне")', "Початковий", [("4\n", "Парне"), ("7\n", "Непарне"), ("0\n", "Парне")]),
                (topic_ids[3], "Сума від 1 до n", "Зчитайте натуральне число n та обчисліть суму всіх цілих чисел від 1 до n включно.",
                 "n = int(input())\ntotal = 0\nfor value in range(1, n + 1):\n    total += value\nprint(total)", "Початковий", [("1\n", "1"), ("5\n", "15"), ("10\n", "55")]),
                (topic_ids[4], "Факторіал числа", "Створіть функцію factorial(n), яка повертає факторіал n. Зчитайте n і виведіть результат виклику.",
                 "def factorial(n):\n    result = 1\n    for value in range(2, n + 1):\n        result *= value\n    return result\n\nprint(factorial(int(input())))", "Середній", [("0\n", "1"), ("5\n", "120"), ("7\n", "5040")]),
            ]
            for topic_id, title, statement, starter, difficulty, cases in task_specs:
                task_id = int(self.execute(
                    "INSERT INTO tasks(topic_id,title,statement,difficulty,starter_code,language,time_limit_ms,is_published,created_by,created_at) "
                    "VALUES (?,?,?,?,?,'Python 3',2000,1,?,?)",
                    (topic_id, title, statement, difficulty, starter, ids["teacher@demo.local"], utc_now()),
                ).lastrowid)
                self.conn.executemany(
                    "INSERT INTO test_cases(task_id,input_data,expected_output,position) VALUES (?,?,?,?)",
                    [(task_id, input_data, expected, pos) for pos, (input_data, expected) in enumerate(cases, start=1)],
                )

    def register_student(self, full_name: str, email: str, password: str) -> int:
        """Register a student account and enroll it in published pilot courses."""
        if not full_name.strip() or "@" not in email or len(email.strip()) > 254:
            raise ValueError("Перевірте ПІБ та адресу електронної пошти.")
        salt, digest = hash_password(password)
        group = self.row("SELECT group_id FROM study_groups ORDER BY group_id LIMIT 1")
        group_id = int(group["group_id"]) if group else None
        try:
            with self.conn:
                cursor = self.execute(
                    "INSERT INTO users(full_name,email,password_salt,password_hash,role,group_id,created_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (full_name.strip(), email.strip().lower(), salt, digest, "student", group_id, utc_now()),
                )
                user_id = int(cursor.lastrowid)
                courses = self.rows("SELECT course_id FROM courses WHERE published=1")
                self.conn.executemany(
                    "INSERT OR IGNORE INTO enrollments(user_id,course_id,group_id,enrolled_at) VALUES (?,?,?,?)",
                    [(user_id, int(course["course_id"]), group_id, utc_now()) for course in courses],
                )
            return user_id
        except sqlite3.IntegrityError as exc:
            raise ValueError("Користувач із такою електронною поштою вже існує.") from exc

    def save_course(
        self, actor: User, title: str, description: str, course_id: int | None = None,
    ) -> int:
        """Create or update a course; teachers can edit only their own courses."""
        if actor.role not in ("teacher", "admin"):
            raise PermissionError("Керувати курсами може лише викладач або адміністратор.")
        if not title.strip():
            raise ValueError("Назва курсу є обов’язковою.")
        with self.conn:
            if course_id is None:
                cursor = self.execute(
                    "INSERT INTO courses(title,description,language,level,published,teacher_id,created_at) "
                    "VALUES (?,?, 'Python 3','Початковий',1,?,?)",
                    (title.strip(), description.strip(), actor.user_id if actor.role == "teacher" else None, utc_now()),
                )
                return int(cursor.lastrowid)
            course = self.row("SELECT teacher_id FROM courses WHERE course_id=?", (course_id,))
            if course is None:
                raise ValueError("Курс не знайдено.")
            if actor.role == "teacher" and int(course["teacher_id"] or -1) != actor.user_id:
                raise PermissionError("Викладач може змінювати лише власні курси.")
            self.execute("UPDATE courses SET title=?,description=? WHERE course_id=?",
                         (title.strip(), description.strip(), course_id))
            return course_id

    # ----- courses and learning content ---------------------------------
    def list_courses(self, user: User) -> list[sqlite3.Row]:
        if user.role == "student":
            return self.rows(
                "SELECT c.* FROM courses c JOIN enrollments e ON e.course_id=c.course_id "
                "WHERE e.user_id=? AND c.published=1 ORDER BY c.title", (user.user_id,)
            )
        if user.role == "teacher":
            return self.rows("SELECT * FROM courses WHERE teacher_id=? ORDER BY title", (user.user_id,))
        return self.rows("SELECT * FROM courses ORDER BY title")

    def list_topics(self, course_id: int) -> list[sqlite3.Row]:
        return self.rows("SELECT * FROM topics WHERE course_id=? ORDER BY position, topic_id", (course_id,))

    def list_materials(self, topic_id: int) -> list[sqlite3.Row]:
        return self.rows("SELECT * FROM materials WHERE topic_id=? ORDER BY position, material_id", (topic_id,))

    def get_task(self, task_id: int) -> sqlite3.Row | None:
        return self.row(
            "SELECT t.*, p.title AS topic_title, p.course_id FROM tasks t "
            "JOIN topics p ON p.topic_id=t.topic_id WHERE t.task_id=?", (task_id,)
        )

    def list_tasks(self, topic_id: int, include_unpublished: bool = False) -> list[sqlite3.Row]:
        sql = "SELECT * FROM tasks WHERE topic_id=?"
        if not include_unpublished:
            sql += " AND is_published=1"
        return self.rows(sql + " ORDER BY task_id", (topic_id,))

    def get_test_cases(self, task_id: int) -> list[sqlite3.Row]:
        return self.rows(
            "SELECT * FROM test_cases WHERE task_id=? AND is_active=1 ORDER BY position, test_case_id",
            (task_id,),
        )

    # ----- submissions, history and progress ----------------------------
    def save_attempt(
        self, student_id: int, task_id: int, source_code: str, status: str, summary: str,
        duration_ms: int, results: list[dict[str, Any]],
    ) -> int:
        with self.conn:
            attempt_id = int(self.execute(
                "INSERT INTO attempts(student_id,task_id,source_code,status,summary,submitted_at,duration_ms) "
                "VALUES (?,?,?,?,?,?,?)",
                (student_id, task_id, source_code, status, summary, utc_now(), duration_ms),
            ).lastrowid)
            self.conn.executemany(
                "INSERT INTO test_results(attempt_id,test_case_id,status,expected_output,actual_output,diagnostics,duration_ms) "
                "VALUES (?,?,?,?,?,?,?)",
                [(attempt_id, item.get("test_case_id"), item["status"], item.get("expected", ""),
                  item.get("actual", ""), item.get("diagnostics", ""), int(item.get("duration_ms", 0)))
                 for item in results],
            )
            if status == "accepted":
                self.execute(
                    "INSERT INTO progress(user_id,task_id,completed,completed_at) VALUES (?,?,1,?) "
                    "ON CONFLICT(user_id,task_id) DO UPDATE SET completed=1, completed_at=excluded.completed_at",
                    (student_id, task_id, utc_now()),
                )
        return attempt_id

    def list_attempts(self, student_id: int, limit: int = 100) -> list[sqlite3.Row]:
        return self.rows(
            "SELECT a.*, t.title AS task_title FROM attempts a JOIN tasks t ON t.task_id=a.task_id "
            "WHERE a.student_id=? ORDER BY a.submitted_at DESC LIMIT ?", (student_id, limit)
        )

    def get_attempt_results(self, attempt_id: int, student_id: int | None = None) -> list[sqlite3.Row]:
        sql = "SELECT r.*, tc.position FROM test_results r LEFT JOIN test_cases tc ON tc.test_case_id=r.test_case_id "
        sql += "JOIN attempts a ON a.attempt_id=r.attempt_id WHERE r.attempt_id=?"
        params: list[Any] = [attempt_id]
        if student_id is not None:
            sql += " AND a.student_id=?"
            params.append(student_id)
        return self.rows(sql + " ORDER BY COALESCE(tc.position, 9999), r.result_id", params)

    def course_progress(self, student_id: int) -> tuple[int, int]:
        row = self.row(
            "SELECT COUNT(DISTINCT t.task_id) AS total, "
            "COUNT(DISTINCT CASE WHEN p.completed=1 THEN t.task_id END) AS done "
            "FROM enrollments e JOIN topics tp ON tp.course_id=e.course_id "
            "JOIN tasks t ON t.topic_id=tp.topic_id AND t.is_published=1 "
            "LEFT JOIN progress p ON p.task_id=t.task_id AND p.user_id=e.user_id "
            "WHERE e.user_id=?", (student_id,)
        )
        return (int(row["done"] or 0), int(row["total"] or 0)) if row else (0, 0)

    def task_progress(self, student_id: int, task_id: int) -> bool:
        row = self.row("SELECT completed FROM progress WHERE user_id=? AND task_id=?", (student_id, task_id))
        return bool(row and row["completed"])

    # ----- feedback ------------------------------------------------------
    def add_feedback(self, user_id: int, message: str) -> None:
        text = message.strip()
        if not text:
            raise ValueError("Напишіть текст відгуку.")
        if len(text) > 1000:
            raise ValueError("Відгук має містити не більше 1000 символів.")
        with self.conn:
            self.execute("INSERT INTO feedback(user_id,message,created_at) VALUES (?,?,?)", (user_id, text, utc_now()))

    def list_feedback(self, user_id: int | None = None) -> list[sqlite3.Row]:
        if user_id is None:
            return self.rows(
                "SELECT f.*, u.full_name FROM feedback f JOIN users u ON u.user_id=f.user_id "
                "ORDER BY f.created_at DESC"
            )
        return self.rows("SELECT * FROM feedback WHERE user_id=? ORDER BY created_at DESC", (user_id,))

    # ----- teacher operations ------------------------------------------
    def create_topic(self, actor: User, course_id: int, title: str, summary: str = "") -> int:
        """Create a topic in a course controlled by the teacher or administrator."""
        if actor.role not in ("teacher", "admin"):
            raise PermissionError("Створювати теми може лише викладач або адміністратор.")
        course = self.row("SELECT teacher_id FROM courses WHERE course_id=?", (course_id,))
        if course is None:
            raise ValueError("Курс не знайдено.")
        if actor.role == "teacher" and int(course["teacher_id"] or -1) != actor.user_id:
            raise PermissionError("Викладач може змінювати лише власні курси.")
        if not title.strip():
            raise ValueError("Назва теми є обов’язковою.")
        position_row = self.row("SELECT COALESCE(MAX(position),0)+1 AS n FROM topics WHERE course_id=?", (course_id,))
        with self.conn:
            topic_id = self.execute(
                "INSERT INTO topics(course_id,title,summary,position) VALUES (?,?,?,?)",
                (course_id, title.strip(), summary.strip(), int(position_row["n"])),
            ).lastrowid
        return int(topic_id)

    def update_topic(self, actor: User, topic_id: int, title: str, summary: str = "") -> None:
        """Update a topic only when the actor owns or administers its course."""
        if actor.role not in ("teacher", "admin"):
            raise PermissionError("Редагувати теми може лише викладач або адміністратор.")
        topic = self.row(
            "SELECT c.teacher_id FROM topics t JOIN courses c ON c.course_id=t.course_id WHERE t.topic_id=?",
            (topic_id,),
        )
        if topic is None:
            raise ValueError("Тему не знайдено.")
        if actor.role == "teacher" and int(topic["teacher_id"] or -1) != actor.user_id:
            raise PermissionError("Викладач може редагувати теми лише власних курсів.")
        if not title.strip():
            raise ValueError("Назва теми є обов’язковою.")
        with self.conn:
            self.execute("UPDATE topics SET title=?,summary=? WHERE topic_id=?",
                         (title.strip(), summary.strip(), topic_id))

    def save_material(
        self, actor: User, topic_id: int, title: str, body: str,
        sample_code: str = "", material_id: int | None = None,
    ) -> int:
        """Create or update learning material inside a teacher-owned course."""
        if actor.role not in ("teacher", "admin"):
            raise PermissionError("Змінювати матеріали може лише викладач або адміністратор.")
        topic = self.row(
            "SELECT p.topic_id,c.teacher_id FROM topics p JOIN courses c ON c.course_id=p.course_id WHERE p.topic_id=?",
            (topic_id,),
        )
        if topic is None:
            raise ValueError("Тему не знайдено.")
        if actor.role == "teacher" and int(topic["teacher_id"] or -1) != actor.user_id:
            raise PermissionError("Викладач може змінювати матеріали лише у власному курсі.")
        if not title.strip() or not body.strip():
            raise ValueError("Назва та текст матеріалу є обов’язковими.")
        with self.conn:
            if material_id is None:
                position_row = self.row("SELECT COALESCE(MAX(position),0)+1 AS n FROM materials WHERE topic_id=?", (topic_id,))
                cursor = self.execute(
                    "INSERT INTO materials(topic_id,title,body,sample_code,position) VALUES (?,?,?,?,?)",
                    (topic_id, title.strip(), body.strip(), sample_code.strip(), int(position_row["n"])),
                )
                return int(cursor.lastrowid)
            self.execute(
                "UPDATE materials SET title=?,body=?,sample_code=? WHERE material_id=? AND topic_id=?",
                (title.strip(), body.strip(), sample_code.strip(), material_id, topic_id),
            )
            return material_id

    def assign_student_course(
        self, actor: User, student_id: int, course_id: int, group_id: int | None,
    ) -> None:
        """Assign a student to a course and group; admin or owning teacher only."""
        student = self.row("SELECT role FROM users WHERE user_id=?", (student_id,))
        course = self.row("SELECT teacher_id FROM courses WHERE course_id=?", (course_id,))
        if student is None or student["role"] != "student":
            raise ValueError("Оберіть обліковий запис студента.")
        if course is None:
            raise ValueError("Курс не знайдено.")
        if actor.role == "teacher" and int(course["teacher_id"] or -1) != actor.user_id:
            raise PermissionError("Можна призначати студентів лише до власних курсів.")
        if actor.role not in ("teacher", "admin"):
            raise PermissionError("Призначення доступне лише викладачу або адміністратору.")
        with self.conn:
            self.execute(
                "INSERT INTO enrollments(user_id,course_id,group_id,enrolled_at) VALUES (?,?,?,?) "
                "ON CONFLICT(user_id,course_id) DO UPDATE SET group_id=excluded.group_id",
                (student_id, course_id, group_id, utc_now()),
            )
            self.execute("UPDATE users SET group_id=? WHERE user_id=?", (group_id, student_id))

    def create_task(
        self, actor: User, topic_id: int, title: str, statement: str, starter_code: str,
        test_cases: list[tuple[str, str]], difficulty: str = "Початковий",
    ) -> int:
        if actor.role not in ("teacher", "admin"):
            raise PermissionError("Створювати завдання може лише викладач або адміністратор.")
        topic = self.row(
            "SELECT p.topic_id,c.teacher_id FROM topics p JOIN courses c ON c.course_id=p.course_id WHERE p.topic_id=?",
            (topic_id,),
        )
        if topic is None:
            raise ValueError("Тему не знайдено.")
        if actor.role == "teacher" and int(topic["teacher_id"] or -1) != actor.user_id:
            raise PermissionError("Викладач може змінювати завдання лише у власному курсі.")
        if not title.strip() or not statement.strip():
            raise ValueError("Назва та умова завдання є обов’язковими.")
        if not test_cases:
            raise ValueError("Додайте хоча б один тестовий випадок.")
        with self.conn:
            task_id = int(self.execute(
                "INSERT INTO tasks(topic_id,title,statement,difficulty,starter_code,created_by,created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (topic_id, title.strip(), statement.strip(), difficulty, starter_code, actor.user_id, utc_now()),
            ).lastrowid)
            self.conn.executemany(
                "INSERT INTO test_cases(task_id,input_data,expected_output,position) VALUES (?,?,?,?)",
                [(task_id, inp, out, i) for i, (inp, out) in enumerate(test_cases, 1)],
            )
        return task_id

    def update_task(
        self, actor: User, task_id: int, title: str, statement: str, starter_code: str,
        test_cases: list[tuple[str, str]], difficulty: str = "Початковий",
    ) -> None:
        """Update an existing task and replace its test set atomically."""
        if actor.role not in ("teacher", "admin"):
            raise PermissionError("Редагувати завдання може лише викладач або адміністратор.")
        task = self.row(
            "SELECT t.task_id,c.teacher_id FROM tasks t JOIN topics tp ON tp.topic_id=t.topic_id "
            "JOIN courses c ON c.course_id=tp.course_id WHERE t.task_id=?", (task_id,)
        )
        if task is None:
            raise ValueError("Завдання не знайдено.")
        if actor.role == "teacher" and int(task["teacher_id"] or -1) != actor.user_id:
            raise PermissionError("Викладач може змінювати завдання лише у власному курсі.")
        if not title.strip() or not statement.strip() or not test_cases:
            raise ValueError("Потрібні назва, умова та хоча б один тестовий випадок.")
        with self.conn:
            self.execute(
                "UPDATE tasks SET title=?,statement=?,starter_code=?,difficulty=? WHERE task_id=?",
                (title.strip(), statement.strip(), starter_code, difficulty, task_id),
            )
            self.execute("DELETE FROM test_cases WHERE task_id=?", (task_id,))
            self.conn.executemany(
                "INSERT INTO test_cases(task_id,input_data,expected_output,position) VALUES (?,?,?,?)",
                [(task_id, inp, out, i) for i, (inp, out) in enumerate(test_cases, 1)],
            )

    def teacher_group_summary(self, teacher_id: int) -> list[sqlite3.Row]:
        """Summarize enrolled learners, including students who have not submitted yet."""
        return self.rows(
            "SELECT u.user_id,u.full_name,u.email,g.name AS group_name, "
            "COUNT(DISTINCT a.attempt_id) AS attempts, "
            "COUNT(DISTINCT CASE WHEN a.status='accepted' THEN a.attempt_id END) AS accepted "
            "FROM courses c JOIN enrollments e ON e.course_id=c.course_id "
            "JOIN users u ON u.user_id=e.user_id LEFT JOIN study_groups g ON g.group_id=e.group_id "
            "LEFT JOIN topics tp ON tp.course_id=c.course_id "
            "LEFT JOIN tasks t ON t.topic_id=tp.topic_id "
            "LEFT JOIN attempts a ON a.task_id=t.task_id AND a.student_id=u.user_id "
            "WHERE c.teacher_id=? AND u.role='student' "
            "GROUP BY u.user_id ORDER BY g.name,u.full_name", (teacher_id,)
        )

    # ----- administrator operations ------------------------------------
    def list_users(self) -> list[sqlite3.Row]:
        return self.rows(
            "SELECT u.user_id,u.full_name,u.email,u.role,u.is_active,g.name AS group_name "
            "FROM users u LEFT JOIN study_groups g ON g.group_id=u.group_id ORDER BY u.full_name"
        )

    def set_user_role(self, actor: User, user_id: int, role: str) -> None:
        if actor.role != "admin":
            raise PermissionError("Операція доступна лише адміністратору.")
        if role not in {"student", "teacher", "admin"}:
            raise ValueError("Невідома роль користувача.")
        if actor.user_id == user_id and role != "admin":
            raise ValueError("Не можна зняти роль адміністратора з поточного облікового запису.")
        with self.conn:
            self.execute("UPDATE users SET role=? WHERE user_id=?", (role, user_id))

    def set_user_active(self, actor: User, user_id: int, active: bool) -> None:
        if actor.role != "admin":
            raise PermissionError("Операція доступна лише адміністратору.")
        if actor.user_id == user_id and not active:
            raise ValueError("Не можна заблокувати поточний обліковий запис.")
        with self.conn:
            self.execute("UPDATE users SET is_active=? WHERE user_id=?", (int(active), user_id))

    def create_user(self, actor: User, full_name: str, email: str, password: str, role: str, group_id: int | None = None) -> int:
        if actor.role != "admin":
            raise PermissionError("Створювати облікові записи може лише адміністратор.")
        if role not in {"student", "teacher", "admin"}:
            raise ValueError("Невідома роль користувача.")
        if not full_name.strip() or "@" not in email:
            raise ValueError("Перевірте ім’я та електронну пошту.")
        salt, digest = hash_password(password)
        try:
            with self.conn:
                cursor = self.execute(
                    "INSERT INTO users(full_name,email,password_salt,password_hash,role,group_id,created_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (full_name.strip(), email.strip().lower(), salt, digest, role, group_id, utc_now()),
                )
                user_id = int(cursor.lastrowid)
                if role == "student":
                    courses = self.rows("SELECT course_id FROM courses WHERE published=1")
                    self.conn.executemany(
                        "INSERT OR IGNORE INTO enrollments(user_id,course_id,group_id,enrolled_at) VALUES (?,?,?,?)",
                        [(user_id, int(course["course_id"]), group_id, utc_now()) for course in courses],
                    )
            return user_id
        except sqlite3.IntegrityError as exc:
            raise ValueError("Користувач із такою поштою вже існує або вказана некоректна група.") from exc

    def groups(self) -> list[sqlite3.Row]:
        return self.rows("SELECT * FROM study_groups ORDER BY name")
