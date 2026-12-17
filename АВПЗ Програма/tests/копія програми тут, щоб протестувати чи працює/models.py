"""Typed domain models for the learning-system prototype."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Role = Literal["student", "teacher", "admin"]


@dataclass(frozen=True)
class User:
    user_id: int
    full_name: str
    email: str
    role: Role
    group_name: str | None = None
    is_active: bool = True

    @property
    def role_label(self) -> str:
        return {"student": "Студент", "teacher": "Викладач", "admin": "Адміністратор"}[self.role]


@dataclass(frozen=True)
class Course:
    course_id: int
    title: str
    description: str
    language: str
    level: str
    published: bool


@dataclass(frozen=True)
class Task:
    task_id: int
    topic_id: int
    title: str
    statement: str
    difficulty: str
    starter_code: str
    language: str
    is_published: bool


@dataclass(frozen=True)
class CheckResult:
    status: str
    summary: str
    passed_count: int
    total_count: int
    duration_ms: int
