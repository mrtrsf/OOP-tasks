"""
lab14_core.py - практична робота №14 «Доступ до бази даних» (без tkinter).

Розширює набір даних із практичної №13 (lab13_core.py) можливостями з методички:

  редактор полів       -> Field / CalcField (підписи, ширина, обчислюване поле «Сума»)
  значення за замовч.  -> Dataset14.defaults (нові записи: дата видачі, кількість копій)
  First/Next/Eof/MoveBy-> first(), next(), eof, bof, move_by(), is_empty, iterate()
  AppendRecord         -> append_record(), SetFields -> set_value()
  Sort                 -> sort_by()                 Filter/Filtered -> set_filter(), filtered
  Locate / Lookup      -> locate(), lookup()
  ADOQuery             -> QueryRunner (SELECT-запити, LIKE, GROUP BY, з'єднання таблиць)

Додано також таблиці навчальної системи: користувачі, уроки, прогрес, відгуки.
Python 3.13, тільки стандартна бібліотека. Перевірка без вікна:  python lab14_core.py
"""
from __future__ import annotations

import operator
import re
import sqlite3
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from lab13_core import (CASSETTE_FIELDS, CLIENT_FIELDS, DATE_FORMAT, DB_PATH, RENTAL_FIELDS, STUDENT_FIELDS,
                        Database, Dataset, DatasetError, Field)

OPERATORS = ("=", "<>", ">", "<", ">=", "<=", "містить", "починається з")
MAX_ROWS = 1000
TEXT_KINDS = ("text", "memo", "lookup")


@dataclass(frozen=True)
class CalcField(Field):
    """Обчислюване поле (OnCalcFields): значення рахується за рядком, у базі його немає."""
    func: Callable[[dict[str, Any], Dataset14], Any] | None = None
    fmt: Callable[[Any], str] | None = None

    @property
    def is_column(self) -> bool:
        return False


@dataclass(frozen=True)
class Condition:
    field: str
    op: str
    value: str


class Dataset14(Dataset):
    """Набір даних із сортуванням, фільтром, пошуком і обходом записів."""

    def __init__(self, db: Database, table: str, fields: Sequence[Field], *,
                 defaults: dict[str, Any] | None = None,
                 loader: Callable[[Database], dict[str, Any]] | None = None) -> None:
        super().__init__(db, table, fields)
        self.defaults = defaults or {}
        self.loader = loader
        self.cache: dict[str, Any] = {}
        self.sort_field: str | None = None
        self.sort_desc = False
        self.conditions: list[Condition] = []
        self.match_all = True
        self.filtered = False
        self.total = 0
        self._eof = False
        self._bof = False

    # ----- відкриття з урахуванням фільтра й сортування
    def open(self, locate: Any = None) -> None:
        rows = [dict(r) for r in self.db.query(f"SELECT * FROM {self.table} ORDER BY {self.key}")]
        self.total = len(rows)
        self._lookups = {f.name: dict(self.db.lookup_pairs(f.lookup)) for f in self.fields if f.lookup}
        self.cache = self.loader(self.db) if self.loader else {}
        self.rows = rows  # потрібне обчислюваним полям під час фільтрування й сортування
        if self.filtered and self.conditions:
            self.rows = [r for r in rows if self._row_ok(r)]
        if self.sort_field:
            self._sort_rows()
        self.state = "browse"
        self._eof = self._bof = False
        self.index = -1 if not self.rows else min(max(self.index, 0), len(self.rows) - 1)
        if locate is not None:
            for i, row in enumerate(self.rows):
                if row[self.key] == locate:
                    self.index = i
        self._notify("data")

    # ----- обчислювані поля
    def calc_value(self, f: CalcField, row: dict[str, Any]) -> Any:
        return f.func(row, self) if f.func else None

    def display(self, f: Field, row: dict[str, Any]) -> str:
        if isinstance(f, CalcField):
            value = self.calc_value(f, row)
            if value is None:
                return ""
            return f.fmt(value) if f.fmt else f"{value:.2f}"
        return super().display(f, row)

    def value(self, name: str) -> Any:
        f = self.field(name)
        if isinstance(f, CalcField):
            row = self.current
            return self.calc_value(f, row) if row else None
        return super().value(name)

    # ----- значення за замовчуванням, AppendRecord
    def append(self) -> None:
        super().append()
        for name, default in self.defaults.items():
            self._buffer[name] = default() if callable(default) else default
        self._notify("state")

    def append_record(self, values: dict[str, Any]) -> None:
        """AppendRecord: додати запис одним викликом (при помилці набір даних не змінюється)."""
        self.append()
        try:
            for name, raw in values.items():
                self.set_value(name, raw)
            self.post()
        except DatasetError:
            if self.state in ("insert", "edit"):
                self.cancel()
            raise

    # ----- навігація: First / Next / Eof / MoveBy
    @property
    def is_empty(self) -> bool:
        return not self.rows

    @property
    def eof(self) -> bool:
        return self._eof or not self.rows

    @property
    def bof(self) -> bool:
        return self._bof or not self.rows

    def first(self) -> None:
        self._eof = self._bof = False
        super().first()

    def last(self) -> None:
        super().last()
        self._eof = True

    def next(self) -> None:
        if self.index >= len(self.rows) - 1:
            self._eof = True  # як у VCL: Eof стає true після спроби вийти за останній запис
            return
        self._bof = False
        super().next()

    def prior(self) -> None:
        if self.index <= 0:
            self._bof = True
            return
        self._eof = False
        super().prior()

    def move_by(self, n: int) -> None:
        """MoveBy: переміститися на n записів (від'ємне n - назад)."""
        target = self.index + n
        if target >= len(self.rows):
            self._eof = True
        if target <= 0:
            self._bof = True
        self.move_to(target)

    def iterate(self) -> Iterator[dict[str, Any]]:
        """Цикл `First(); while (!Eof) { ...; Next(); }`: усі записи по черзі."""
        self.first()
        while not self.eof:
            row = self.current
            assert row is not None
            yield row
            self.next()

    # ----- сортування
    def sort_by(self, name: str, descending: bool = False) -> None:
        f = self.field(name)
        if f.kind in ("blob", "memo"):
            raise DatasetError(f"За полем «{f.caption}» сортувати не можна.")
        self.sort_field, self.sort_desc = name, descending
        self.refresh()

    def clear_sort(self) -> None:
        self.sort_field = None
        self.refresh()

    def _sort_value(self, f: Field, row: dict[str, Any]) -> Any:
        if f.kind == "lookup":
            return self.display(f, row).casefold()
        if isinstance(f, CalcField):
            return self.calc_value(f, row)
        raw = row.get(f.name)
        if raw is None:
            return None
        value = self._typed(f, raw)
        return value.casefold() if isinstance(value, str) else value

    def _sort_rows(self) -> None:
        f = self.field(self.sort_field or "")
        keyed = [(self._sort_value(f, r), r) for r in self.rows]
        present = sorted((kv for kv in keyed if kv[0] is not None), key=lambda kv: kv[0], reverse=self.sort_desc)
        empty = [kv for kv in keyed if kv[0] is None]
        self.rows = [r for _v, r in present + empty]  # порожні значення - завжди в кінці

    # ----- фільтр
    def set_filter(self, conditions: Sequence[Condition], match_all: bool = True) -> None:
        for c in conditions:
            self._target(self.field(c.field), c.value)  # перевірити значення до застосування
        self.conditions, self.match_all, self.filtered = list(conditions), match_all, True
        self.refresh()

    def clear_filter(self) -> None:
        self.conditions, self.filtered = [], False
        self.refresh()

    def _target(self, f: Field, text: str) -> Any:
        text = text.strip()
        if f.kind in TEXT_KINDS:
            return text.casefold()
        if f.kind == "bool":
            return text.casefold() in ("так", "1", "true", "yes")
        if not text:
            raise DatasetError(f"Вкажіть значення для поля «{f.caption}».")
        try:
            if f.kind == "date":
                return datetime.strptime(text, DATE_FORMAT).date()
            if f.kind == "int":
                return int(text)
            return float(text.replace(",", "."))
        except ValueError:
            hint = "дд.мм.рррр" if f.kind == "date" else "число"
            raise DatasetError(f"Значення «{text}» не підходить для поля «{f.caption}» (очікується {hint}).") from None

    def _candidate(self, f: Field, row: dict[str, Any]) -> Any:
        if f.kind == "lookup":
            return self.display(f, row).casefold()
        if isinstance(f, CalcField):
            return self.calc_value(f, row)
        raw = row.get(f.name)
        if raw is None:
            return None
        value = self._typed(f, raw)
        return value.casefold() if isinstance(value, str) else value

    def _cond_ok(self, row: dict[str, Any], c: Condition) -> bool:
        f = self.field(c.field)
        cand, target = self._candidate(f, row), self._target(f, c.value)
        if c.op in ("містить", "починається з"):
            shown = self.display(f, row).casefold()
            return target in shown if c.op == "містить" else shown.startswith(str(target))
        if cand is None:
            return c.op == "<>"
        compare = {"=": operator.eq, "<>": operator.ne, ">": operator.gt, "<": operator.lt,
                   ">=": operator.ge, "<=": operator.le}[c.op]
        return bool(compare(cand, target))

    def _row_ok(self, row: dict[str, Any]) -> bool:
        results = [self._cond_ok(row, c) for c in self.conditions]
        return all(results) if self.match_all else any(results)

    # ----- пошук: Locate і Lookup
    def _matches(self, row: dict[str, Any], names: Sequence[str], values: Sequence[str],
                 partial: bool, case_insensitive: bool) -> bool:
        for name, value in zip(names, values):
            f = self.field(name)
            if f.kind in TEXT_KINDS:
                shown = self.display(f, row) if f.kind == "lookup" else str(row.get(f.name) or "")
                want = value.strip()
                if case_insensitive:
                    shown, want = shown.casefold(), want.casefold()
                if not (shown.startswith(want) if partial else shown == want):
                    return False
            elif self._candidate(f, row) != self._target(f, value):
                return False
        return True

    def locate(self, names: Sequence[str], values: Sequence[str], *, partial: bool = False,
               case_insensitive: bool = True) -> bool:
        """Locate: знайти перший запис за одним чи кількома полями й перейти до нього."""
        self._require("browse")
        for i, row in enumerate(self.rows):
            if self._matches(row, names, values, partial, case_insensitive):
                self.move_to(i)
                return True
        return False

    def lookup(self, names: Sequence[str], values: Sequence[str], results: Sequence[str], *,
               partial: bool = False, case_insensitive: bool = True) -> list[str] | None:
        """Lookup: значення полів знайденого запису, не змінюючи поточного запису."""
        for row in self.rows:
            if self._matches(row, names, values, partial, case_insensitive):
                return [self.display(self.field(n), row) for n in results]
        return None


# ---------------------------------------------------------------- запити SQL
@dataclass
class QueryResult:
    columns: list[str]
    rows: list[tuple[Any, ...]]
    truncated: bool = False


class QueryRunner:
    """Аналог ADOQuery: виконує SELECT-запит (текст запиту - у Memo), результат - таблиця."""

    EXAMPLES: tuple[tuple[str, str], ...] = (
        ("Усі касети", "SELECT * FROM cassettes"),
        ("Запис за кодом касети", "SELECT * FROM rentals WHERE cassette_id = 3"),
        ("Клієнти за частиною прізвища", "SELECT * FROM clients WHERE UL(full_name) LIKE '%ов%'"),
        ("Складні умови (І, АБО)",
         "SELECT * FROM rentals WHERE (cassette_id = 4 OR cassette_id = 3) AND copies >= 1 ORDER BY issue_date"),
        ("Сортування за спаданням", "SELECT * FROM rentals ORDER BY issue_date DESC"),
        ("Найбільша кількість копій за касетою",
         "SELECT cassette_id, MAX(copies) AS max_copies, COUNT(*) AS operations FROM rentals GROUP BY cassette_id"),
        ("Сума копій за клієнтами (з'єднання таблиць)",
         "SELECT a.client_id, b.full_name, SUM(a.copies) AS total_copies\n"
         "FROM rentals a, clients b WHERE a.client_id = b.client_id\nGROUP BY a.client_id, b.full_name"),
        ("Обчислюване поле «Сума»",
         "SELECT v.cassette_id, v.title, v.price, w.copies, w.copies * v.price AS amount\n"
         "FROM rentals w, cassettes v WHERE w.cassette_id = v.cassette_id ORDER BY v.cassette_id"),
    )

    def __init__(self, db: Database) -> None:
        self.db = db
        # LIKE у SQLite не враховує регістр лише для латиниці, тому для кирилиці є функція UL (нижній регістр)
        db.conn.create_function("UL", 1, lambda s: s.casefold() if isinstance(s, str) else s)

    def run(self, sql: str, params: Sequence[Any] = ()) -> QueryResult:
        text = sql.strip().rstrip(";").strip()
        if not text:
            raise DatasetError("Запит порожній.")
        if not re.match(r"(?is)^(select|with)\b", text):
            raise DatasetError("Дозволено лише запити SELECT.")
        conn = self.db.conn
        conn.execute("PRAGMA query_only = ON")  # навіть «WITH ... DELETE» нічого не змінить
        try:
            cursor = conn.execute(text, params)
            rows = cursor.fetchmany(MAX_ROWS + 1)
            columns = [d[0] for d in cursor.description or []]
        except sqlite3.Error as exc:
            raise DatasetError(f"Помилка запиту: {exc}") from exc
        finally:
            conn.execute("PRAGMA query_only = OFF")
        return QueryResult(columns, [tuple(r) for r in rows[:MAX_ROWS]], len(rows) > MAX_ROWS)

    def search_clients(self, text: str) -> QueryResult:
        """Пошук під час введення (Edit1Change): LIKE за частиною прізвища."""
        pattern = f"%{text.strip().casefold()}%"
        return self.run("SELECT client_id, full_name FROM clients WHERE UL(full_name) LIKE ? ORDER BY full_name", [pattern])


# ---------------------------------------------------------------- навчальна система: таблиці й дані
LESSON_FIELDS = (
    Field("lesson_id", "Код", "int", 55, key=True, required=True),
    Field("title", "Тема уроку", "text", 330, required=True, max_len=80),
    Field("practice", "Практична", "text", 130, max_len=30),
    Field("module", "Модуль", "text", 80, max_len=20),
    Field("content", "Опис", "memo", visible=False),
    Field("code", "Приклад коду", "memo", visible=False),
)

SCHEMA14 = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, email TEXT,
    role TEXT NOT NULL DEFAULT 'student');
CREATE TABLE IF NOT EXISTS lessons (
    lesson_id INTEGER PRIMARY KEY, title TEXT NOT NULL, practice TEXT, module TEXT, content TEXT, code TEXT);
CREATE TABLE IF NOT EXISTS progress (
    progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    lesson_id INTEGER NOT NULL REFERENCES lessons(lesson_id),
    completed INTEGER NOT NULL DEFAULT 0, completed_at TEXT, UNIQUE (user_id, lesson_id));
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id), message TEXT NOT NULL, created_at TEXT);
"""

LESSONS = (
    (1, "ООП: класи й об’єкти", "Тема 15", "",
     "Клас описує стан (поля) і поведінку (методи) об’єктів. Конструктор створює об’єкт у правильному початковому стані.",
     "class Student:\n    def __init__(self, name: str, group: str) -> None:\n        self.name = name\n        self.group = group\n\n"
     "    def info(self) -> str:\n        return f\"{self.name} ({self.group})\""),
    (2, "Успадкування й поліморфізм", "Тема 15", "",
     "Похідний клас успадковує дані й методи базового та може перевизначати їх. Виклик через базовий тип обирає версію "
     "фактичного класу (поліморфізм).",
     "class Building:\n    def info(self) -> str:\n        return \"Будинок\"\n\n"
     "class EducationalBuilding(Building):\n    def info(self) -> str:\n        return super().info() + \": навчальний корпус\""),
    (3, "Шаблони: узагальнені функції та класи", "Тема 15", "",
     "Шаблон параметризує функцію або клас типом. У Python 3.12+ це def f[T](...) і class C[A, B].",
     "def find_in_range[T](items: list[T], low: T, high: T) -> list[T]:\n"
     "    return [x for x in items if not (x < low) and not (high < x)]"),
    (4, "Віконний інтерфейс: форми та компоненти", "Практична 8", "lab08",
     "Вікно складається з компонентів: Label, Entry, Button, RadioButton, Canvas. Дії користувача обробляють події.",
     "import tkinter as tk\nroot = tk.Tk()\ntk.Button(root, text=\"Вихід\", command=root.destroy).pack()\nroot.mainloop()"),
    (5, "Табулювання функції та її похідної", "Практична 9", "lab09",
     "Табулювання - обчислення значень функції на відрізку з кроком h. Кількість точок n = floor((b - a) / h) + 1.",
     "import math\nfor i in range(71):\n    x = 0.1 * i\n    print(f\"{x:6.2f} {math.sin(x) + 1:10.6f} {math.cos(x):10.6f}\")"),
    (6, "Інтерпретатор математичних виразів", "Практична 10", "lab10",
     "Вираз розбирається в дерево об’єктів Telement -> Number, Variable, Plus, Mult; метод rezult() обчислює значення.",
     "tree = Plus(Mult(Number(3), Number(4)), Number(2))\nprint(tree.rezult())  # 14.0"),
    (7, "Базова графіка: перо, пензель, таймер", "Практична 12", "lab06",
     "Полотно (Canvas) надає лінії, фігури, текст і заливку; мультиплікація будується таймером (after).",
     "canvas.create_line(0, 0, 100, 50, fill=\"red\")\ncanvas.create_oval(10, 10, 60, 60)"),
    (8, "Бази даних: набори даних і компоненти", "Практична 13", "lab13",
     "ADOConnection, ADOTable і DataSource відповідають класам Database і Dataset; DBGrid і DBNavigator показують дані.",
     "ds = Dataset(db, \"students\", STUDENT_FIELDS)\nds.open()\nprint(ds.current)"),
    (9, "Доступ до БД: сортування, фільтри, запити", "Практична 14", "lab14",
     "Сортування, фільтр (Filter), пошук (Locate, Lookup), обчислювані поля та SQL-запити розширюють роботу з даними.",
     "ds.sort_by(\"price\", descending=True)\nds.set_filter([Condition(\"copies\", \">=\", \"2\")])\nds.locate([\"title\"], [\"Титанік\"])"),
)


def extend_schema(db: Database) -> None:
    """Додає до бази практичної №13 таблиці навчальної системи й початкові дані."""
    db.conn.executescript(SCHEMA14)
    if not db.query("SELECT 1 FROM users LIMIT 1"):
        db.conn.executemany("INSERT INTO users (username, email, role) VALUES (?,?,?)",
                            [("student", "student@example.com", "student"), ("teacher", "teacher@example.com", "teacher")])
    if not db.query("SELECT 1 FROM lessons LIMIT 1"):
        db.conn.executemany("INSERT INTO lessons VALUES (?,?,?,?,?,?)", LESSONS)
    db.conn.commit()


def _rental_amount(row: dict[str, Any], ds: Dataset14) -> float | None:
    price = ds.cache.get("price", {}).get(row.get("cassette_id"))
    copies = row.get("copies")
    return None if price is None or copies is None else float(price) * int(copies)


def _price_loader(db: Database) -> dict[str, Any]:
    return {"price": {r["cassette_id"]: r["price"] for r in db.query("SELECT cassette_id, price FROM cassettes")}}


class DataModule14:
    """Єдиний контейнер даних усієї системи: таблиці практичної №13 + навчальна система."""

    def __init__(self, path: str | Path = DB_PATH, user_id: int = 1) -> None:
        self.db = Database(path)
        extend_schema(self.db)
        self.user_id = user_id
        self.students = Dataset14(self.db, "students", STUDENT_FIELDS)
        self.cassettes = Dataset14(self.db, "cassettes", CASSETTE_FIELDS, defaults={"price": 0.0})
        self.clients = Dataset14(self.db, "clients", CLIENT_FIELDS)
        amount = CalcField("amount", "Сума", "calc", 80, form=False, func=_rental_amount, fmt=lambda v: f"{v:.2f}")
        self.rentals = Dataset14(self.db, "rentals", RENTAL_FIELDS + (amount,), loader=_price_loader,
                                 defaults={"issue_date": date.today, "copies": 1, "returned": False})
        done = CalcField("done", "Пройдено", "calc", 80, form=False,
                         func=lambda row, ds: row["lesson_id"] in ds.cache.get("done", ()),
                         fmt=lambda v: "Так" if v else "")
        self.lessons = Dataset14(self.db, "lessons", LESSON_FIELDS + (done,), loader=self._progress_loader)
        self.query = QueryRunner(self.db)
        for parent in (self.cassettes, self.clients):  # поля підстановки й «Сума» залежать від головних таблиць
            parent.subscribe(lambda kind: kind == "data" and self.rentals.state == "browse" and self.rentals.refresh())

    @property
    def datasets(self) -> tuple[Dataset14, ...]:
        return self.students, self.cassettes, self.clients, self.rentals, self.lessons

    def open_all(self) -> None:
        for dataset in self.datasets:
            dataset.open()

    def close(self) -> None:
        for dataset in self.datasets:
            dataset.close()
        self.db.close()

    # ----- навчальна система: прогрес і відгуки
    def _progress_loader(self, db: Database) -> dict[str, Any]:
        rows = db.query("SELECT lesson_id FROM progress WHERE user_id = ? AND completed = 1", [self.user_id])
        return {"done": {r["lesson_id"] for r in rows}}

    def mark(self, lesson_id: int, completed: bool) -> None:
        stamp = date.today().isoformat() if completed else None
        with self.db.conn:
            self.db.conn.execute(
                "INSERT INTO progress (user_id, lesson_id, completed, completed_at) VALUES (?,?,?,?) "
                "ON CONFLICT (user_id, lesson_id) DO UPDATE SET completed = excluded.completed, "
                "completed_at = excluded.completed_at", [self.user_id, lesson_id, int(completed), stamp])
        self.lessons.refresh()

    def progress(self) -> tuple[int, int]:
        done = self.db.query("SELECT COUNT(*) AS n FROM progress WHERE user_id = ? AND completed = 1", [self.user_id])[0]["n"]
        total = self.db.query("SELECT COUNT(*) AS n FROM lessons")[0]["n"]
        return int(done), int(total)

    def add_feedback(self, message: str) -> None:
        text = message.strip()
        if not text:
            raise DatasetError("Напишіть текст відгуку.")
        if len(text) > 500:
            raise DatasetError(f"Відгук задовгий: {len(text)} символів (максимум 500).")
        with self.db.conn:
            self.db.conn.execute("INSERT INTO feedback (user_id, message, created_at) VALUES (?,?,?)",
                                 [self.user_id, text, date.today().isoformat()])

    def feedback_count(self) -> int:
        return int(self.db.query("SELECT COUNT(*) AS n FROM feedback")[0]["n"])


def expect_error(action: Callable[[], Any], fragment: str) -> None:
    try:
        action()
    except DatasetError as exc:
        assert fragment in str(exc), f"очікувалося «{fragment}», отримано «{exc}»"
    else:
        raise AssertionError(f"очікувалась помилка з «{fragment}»")


def run_self_tests() -> None:
    """Перевірка без вікна: python lab14_core.py"""
    dm = DataModule14(":memory:")
    dm.open_all()
    assert (dm.students.count, dm.cassettes.count, dm.rentals.count, dm.lessons.count) == (3, 4, 4, 9)

    # --- сортування (текст, число, дата, поле підстановки, обчислюване поле)
    c, r = dm.cassettes, dm.rentals
    c.sort_by("price", descending=True); assert c.rows[0]["title"] == "Титанік" and c.current["title"] == "Титанік"
    c.sort_by("title"); assert [x["title"] for x in c.rows][0] == "Вперед!"
    c.clear_sort(); assert c.rows[0]["cassette_id"] == 1
    r.sort_by("issue_date"); dates = [x["issue_date"] for x in r.rows]; assert dates == sorted(dates)
    r.sort_by("cassette"); names = [r.display(r.field("cassette"), x) for x in r.rows]; assert names == sorted(names, key=str.casefold)
    r.sort_by("amount", descending=True); assert r.display(r.field("amount"), r.rows[0]) == "37.00"
    expect_error(lambda: c.sort_by("info"), "сортувати не можна")
    r.clear_sort()

    # --- фільтр
    r.set_filter([Condition("copies", ">=", "2")]); assert r.count == 1 and r.total == 4 and r.filtered
    r.set_filter([Condition("returned", "=", "так")]); assert r.count == 2
    r.set_filter([Condition("client", "містить", "ІВАНОВ")]); assert r.count == 2          # без урахування регістру
    r.set_filter([Condition("copies", "=", "1"), Condition("returned", "=", "так")], match_all=True); assert r.count == 2
    r.set_filter([Condition("copies", "=", "2"), Condition("returned", "=", "так")], match_all=False); assert r.count == 3
    r.set_filter([Condition("issue_date", ">", "20.09.2024")]); assert r.count == 3
    r.set_filter([Condition("cassette", "починається з", "ну")]); assert r.count == 1
    expect_error(lambda: r.set_filter([Condition("issue_date", "=", "32.13.2024")]), "дд.мм.рррр")
    expect_error(lambda: r.set_filter([Condition("copies", "=", "багато")]), "число")
    r.set_filter([Condition("copies", ">", "100")]); assert r.is_empty and r.eof and r.bof and list(r.iterate()) == []
    r.clear_filter(); assert r.count == 4 and not r.filtered

    # --- Locate і Lookup
    assert c.locate(["title"], ["ну, постривай!"]) and c.current["cassette_id"] == 2
    assert c.locate(["title"], ["Ти"], partial=True) and c.current["title"] == "Титанік"
    assert not c.locate(["title"], ["ти"], case_insensitive=False, partial=True)
    assert not c.locate(["title"], ["Немає такої"])
    assert r.locate(["receive_date", "client"], ["25.09.2024", "Іванов І.І."]) and r.current["op_id"] == 4
    before = c.index
    assert c.lookup(["title", "kind"], ["Вперед!", "Бойовик"], ["cassette_id", "price"]) == ["3", "20.00"]
    assert c.lookup(["title"], ["Невідома"], ["price"]) is None and c.index == before

    # --- First / Next / Eof, MoveBy
    seen = [row["cassette_id"] for row in c.iterate()]
    assert seen == [1, 2, 3, 4] and c.eof
    c.first(); c.move_by(2); assert c.index == 2
    c.move_by(-5); assert c.index == 0 and c.bof
    c.last(); assert c.eof

    # --- значення за замовчуванням, AppendRecord
    r.append(); assert r.value("copies") == 1 and r.value("issue_date") == date.today() and r.value("returned") is False
    r.cancel()
    n = c.count
    c.append_record({"title": "Нова", "kind": "Тест", "price": "10,5"}); assert c.count == n + 1
    expect_error(lambda: c.append_record({"title": "", "price": "5"}), "обов’язкове")
    assert c.count == n + 1 and c.state == "browse"
    c.last(); c.delete()

    # --- обчислюване поле «Сума» й залежність від головної таблиці
    c.locate(["title"], ["Свій серед чужих"]); c.edit(); c.set_value("price", "20"); c.post()
    assert any(r.display(r.field("amount"), x) == "40.00" for x in r.rows)

    # --- SQL-запити
    q = dm.query
    for _title, sql in QueryRunner.EXAMPLES:
        assert q.run(sql).rows, sql
    assert len(q.search_clients("ОВ").rows) == 3 and len(q.search_clients("іванов").rows) == 1
    expect_error(lambda: q.run("DELETE FROM clients"), "лише запити SELECT")
    expect_error(lambda: q.run("WITH x AS (SELECT 1) DELETE FROM clients"), "Помилка запиту")
    expect_error(lambda: q.run("SELECT * FROM nothing"), "Помилка запиту")
    expect_error(lambda: q.run("SELECT 1; SELECT 2"), "Помилка запиту")
    assert dm.clients.count == 4
    total = q.run("SELECT SUM(copies) FROM rentals").rows[0][0]
    assert total == sum(x["copies"] for x in dm.rentals.rows)

    # --- навчальна система
    assert dm.progress() == (0, 9)
    dm.mark(5, True); assert dm.progress() == (1, 9)
    lessons = dm.lessons
    assert lessons.display(lessons.field("done"), next(x for x in lessons.rows if x["lesson_id"] == 5)) == "Так"
    dm.mark(5, False); assert dm.progress() == (0, 9)
    expect_error(lambda: dm.add_feedback("   "), "Напишіть")
    expect_error(lambda: dm.add_feedback("x" * 501), "задовгий")
    dm.add_feedback("Дуже корисна система"); assert dm.feedback_count() == 1
    dm.close()


if __name__ == "__main__":
    run_self_tests()
    print("lab14_core: усі перевірки пройдено.")
