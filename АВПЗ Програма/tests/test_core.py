from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from avpz_app.code_runner import CodeRunner
from avpz_app.database import Database
from avpz_app.runner_worker import validate_source
from avpz_app.services import AuthService, LearningService


class LearningSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="avpz-tests-")
        self.db = Database(Path(self.temp.name) / "test.db")
        self.auth = AuthService(self.db)
        self.learning = LearningService(self.db, CodeRunner(timeout_seconds=1.5))
        self.student = self.auth.login("student@demo.local", "student123")
        self.teacher = self.auth.login("teacher@demo.local", "teacher123")
        self.admin = self.auth.login("admin@demo.local", "admin123")
        self.task = self.db.row("SELECT task_id FROM tasks ORDER BY task_id LIMIT 1")
        self.task_id = int(self.task["task_id"])

    def tearDown(self) -> None:
        self.db.close()
        self.temp.cleanup()

    def test_seed_contains_single_python_course_and_core_tables(self) -> None:
        courses = self.db.list_courses(self.student)
        self.assertEqual(len(courses), 1)
        self.assertEqual(courses[0]["language"], "Python 3")
        tables = {row["name"] for row in self.db.rows("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"users", "courses", "topics", "materials", "tasks", "test_cases", "attempts", "test_results", "progress", "feedback"}.issubset(tables))

    def test_login_accepts_demo_user_and_rejects_wrong_password(self) -> None:
        self.assertEqual(self.auth.login("student@demo.local", "student123").role, "student")
        with self.assertRaises(ValueError):
            self.auth.login("student@demo.local", "wrong-pass")

    def test_successful_submission_is_saved_and_marks_progress(self) -> None:
        result = self.learning.submit_solution(self.student, self.task_id, "a = int(input())\nb = int(input())\nprint(a + b)")
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["passed_count"], result["total_count"])
        attempt = self.db.row("SELECT * FROM attempts WHERE attempt_id=?", (result["attempt_id"],))
        self.assertIsNotNone(attempt)
        self.assertEqual(attempt["status"], "accepted")
        self.assertTrue(self.db.task_progress(self.student.user_id, self.task_id))

    def test_wrong_answer_is_saved_without_completing_progress(self) -> None:
        result = self.learning.submit_solution(self.student, self.task_id, "print(999)")
        self.assertEqual(result["status"], "wrong_answer")
        self.assertFalse(self.db.task_progress(self.student.user_id, self.task_id))
        self.assertEqual(len(self.db.list_attempts(self.student.user_id)), 1)

    def test_code_runner_rejects_imports_and_attribute_access(self) -> None:
        with self.assertRaises(PermissionError):
            validate_source("import os")
        with self.assertRaises(PermissionError):
            validate_source("print((1).__class__)")

    def test_code_runner_reports_runtime_error(self) -> None:
        result = self.learning.submit_solution(self.student, self.task_id, "print(1 / 0)")
        self.assertEqual(result["status"], "runtime_error")

    def test_code_runner_reports_compile_error(self) -> None:
        result = self.learning.submit_solution(self.student, self.task_id, "if True print('broken')")
        self.assertEqual(result["status"], "compile_error")
        self.assertIn("синтаксична помилка", result["summary"].lower())

    def test_student_cannot_create_task(self) -> None:
        topic = self.db.row("SELECT topic_id FROM topics LIMIT 1")
        with self.assertRaises(PermissionError):
            self.db.create_task(self.student, int(topic["topic_id"]), "x", "y", "", [("", "1")])

    def test_teacher_can_create_topic_material_and_task(self) -> None:
        course_id = int(self.db.list_courses(self.teacher)[0]["course_id"])
        topic_id = self.db.create_topic(self.teacher, course_id, "Новий розділ", "Тестовий опис")
        material_id = self.db.save_material(self.teacher, topic_id, "Нотатки", "Текст матеріалу", "print('hi')")
        task_id = self.db.create_task(self.teacher, topic_id, "Нова задача", "Вивести 2", "print(2)", [("", "2")])
        self.assertGreater(material_id, 0)
        self.assertGreater(task_id, 0)
        self.assertEqual(len(self.db.list_materials(topic_id)), 1)

    def test_teacher_can_update_topic_and_material(self) -> None:
        course_id = int(self.db.list_courses(self.teacher)[0]["course_id"])
        topic_id = self.db.create_topic(self.teacher, course_id, "Тема для редагування", "Початковий опис")
        self.db.update_topic(self.teacher, topic_id, "Оновлена тема", "Оновлений опис")
        material_id = self.db.save_material(self.teacher, topic_id, "Матеріал", "Початковий текст")
        self.db.save_material(self.teacher, topic_id, "Оновлений матеріал", "Оновлений текст", "print(42)", material_id)
        topic = self.db.row("SELECT title,summary FROM topics WHERE topic_id=?", (topic_id,))
        material = self.db.row("SELECT title,body,sample_code FROM materials WHERE material_id=?", (material_id,))
        self.assertEqual(topic["title"], "Оновлена тема")
        self.assertEqual(topic["summary"], "Оновлений опис")
        self.assertEqual(material["title"], "Оновлений матеріал")
        self.assertEqual(material["body"], "Оновлений текст")
        self.assertEqual(material["sample_code"], "print(42)")

    def test_teacher_summary_includes_enrolled_student_without_attempt(self) -> None:
        rows = self.db.teacher_group_summary(self.teacher.user_id)
        emails = {row["email"] for row in rows}
        self.assertIn("student@demo.local", emails)
        self.assertTrue(any(row["attempts"] == 0 for row in rows))

    def test_student_registration_creates_student_and_enrollment(self) -> None:
        user_id = self.db.register_student("Тестовий Студент", "new.student@example.test", "securepass")
        user = self.auth.login("new.student@example.test", "securepass")
        self.assertEqual(user.user_id, user_id)
        self.assertEqual(user.role, "student")
        self.assertEqual(len(self.db.list_courses(user)), 1)

    def test_registration_rejects_duplicate_email(self) -> None:
        with self.assertRaises(ValueError):
            self.db.register_student("Інший Студент", "student@demo.local", "securepass")

    def test_teacher_can_create_and_update_owned_course(self) -> None:
        course_id = self.db.save_course(self.teacher, "Новий курс Python", "Опис курсу")
        self.db.save_course(self.teacher, "Оновлений курс Python", "Оновлений опис", course_id)
        row = self.db.row("SELECT title,description FROM courses WHERE course_id=?", (course_id,))
        self.assertEqual(row["title"], "Оновлений курс Python")
        self.assertEqual(row["description"], "Оновлений опис")

    def test_teacher_can_update_task_and_test_cases(self) -> None:
        self.db.update_task(
            self.teacher, self.task_id, "Оновлена назва", "Нова умова", "print(7)", [("", "7")]
        )
        task = self.db.get_task(self.task_id)
        cases = self.db.get_test_cases(self.task_id)
        self.assertEqual(task["title"], "Оновлена назва")
        self.assertEqual(cases[0]["expected_output"], "7")

    def test_admin_can_assign_student_to_group_and_course(self) -> None:
        course_id = int(self.db.rows("SELECT course_id FROM courses LIMIT 1")[0]["course_id"])
        group_id = int(self.db.rows("SELECT group_id FROM study_groups LIMIT 1")[0]["group_id"])
        student2 = self.auth.login("student2@demo.local", "student123")
        self.db.assign_student_course(self.admin, student2.user_id, course_id, group_id)
        enrollment = self.db.row("SELECT * FROM enrollments WHERE user_id=? AND course_id=?", (student2.user_id, course_id))
        self.assertIsNotNone(enrollment)
        self.assertEqual(int(enrollment["group_id"]), group_id)

    def test_teacher_can_assign_student_only_to_owned_course(self) -> None:
        course_id = int(self.db.list_courses(self.teacher)[0]["course_id"])
        student2 = self.auth.login("student2@demo.local", "student123")
        group_id = int(self.db.groups()[0]["group_id"])
        self.db.assign_student_course(self.teacher, student2.user_id, course_id, group_id)
        row = self.db.row(
            "SELECT group_id FROM enrollments WHERE user_id=? AND course_id=?",
            (student2.user_id, course_id),
        )
        self.assertEqual(int(row["group_id"]), group_id)

    def test_admin_only_can_change_roles(self) -> None:
        with self.assertRaises(PermissionError):
            self.db.set_user_role(self.student, self.teacher.user_id, "admin")
        self.db.set_user_role(self.admin, self.student.user_id, "student")


if __name__ == "__main__":
    unittest.main(verbosity=2)
