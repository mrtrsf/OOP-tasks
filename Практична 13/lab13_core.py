from __future__ import annotations

import math
import sqlite3
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).with_name("lab13.db")
DATE_FORMAT = "%d.%m.%Y"


class DatasetError(Exception):
    """Помилка роботи з набором даних (некоректне значення, порушення цілісності тощо)."""


@dataclass(frozen=True)
class Lookup:
    """Поле підстановки: користувач бачить текст із головної таблиці, а в таблицю йде ключ."""
    key_field: str   # Key Fields: вторинний ключ цієї таблиці
    table: str       # Dataset: головна таблиця
    key: str         # Lookup Keys: ключ головної таблиці
    result: str      # Result Field: що показувати


@dataclass(frozen=True)
class Field:
    name: str
    caption: str                 # DisplayLabel
    kind: str                    # auto, int, real, text, memo, date, bool, blob, lookup
    width: int = 100             # Width у гратці
    visible: bool = True         # Visible у гратці
    form: bool = True            # чи показувати у формі редагування
    required: bool = False
    max_len: int = 0             # Size для текстових полів
    key: bool = False
    lookup: Lookup | None = None

    @property
    def is_column(self) -> bool:
        return self.kind != "lookup"


# ---------------------------------------------------------------- структура таблиць
STUDENT_FIELDS = (
    Field("id", "Код", "auto", 60, key=True, form=False),
    Field("last_name", "Прізвище", "text", 130, required=True, max_len=50),
    Field("first_name", "Ім’я", "text", 110, required=True, max_len=50),
    Field("middle_name", "По батькові", "text", 130, max_len=50),
    Field("birth_date", "Дата народження", "date", 120),
    Field("grp", "Група", "text", 90, max_len=20),
    Field("photo", "Фотографія", "blob", 90, visible=False, form=False),
)
CASSETTE_FIELDS = (
    Field("cassette_id", "Код_касети", "int", 90, key=True, required=True),
    Field("title", "Назва_касети", "text", 170, required=True, max_len=25),
    Field("kind", "Тип_касети", "text", 150, max_len=35),
    Field("price", "Ціна", "real", 70),
    Field("info", "Інф_касета", "memo", visible=False),
)
CLIENT_FIELDS = (
    Field("client_id", "Код_клієнта", "int", 90, key=True, required=True),
    Field("full_name", "ПІБ", "text", 190, required=True, max_len=30),
    Field("info", "Інф_клієнт", "memo", visible=False),
)
RENTAL_FIELDS = (
    Field("op_id", "Код_операції", "auto", 80, key=True, visible=False, form=False),
    Field("cassette_id", "Код_касети", "int", 80, visible=False, form=False, required=True),
    Field("cassette", "Касета", "lookup", 150, lookup=Lookup("cassette_id", "cassettes", "cassette_id", "title")),
    Field("issue_date", "Дата_видачі", "date", 95),
    Field("receive_date", "Дата_прийому", "date", 100),
    Field("client_id", "Код_клієнта", "int", 80, visible=False, form=False, required=True),
    Field("client", "Клієнт", "lookup", 140, lookup=Lookup("client_id", "clients", "client_id", "full_name")),
    Field("copies", "Копій", "int", 60),
    Field("return_date", "Дата_повернення", "date", 110),
    Field("returned", "Повернено", "bool", 80),
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    last_name TEXT NOT NULL, first_name TEXT NOT NULL, middle_name TEXT,
    birth_date TEXT, grp TEXT, photo BLOB);
CREATE TABLE IF NOT EXISTS cassettes (
    cassette_id INTEGER PRIMARY KEY, title TEXT NOT NULL, kind TEXT, price REAL, info TEXT);
CREATE TABLE IF NOT EXISTS clients (
    client_id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, info TEXT);
CREATE TABLE IF NOT EXISTS rentals (
    op_id INTEGER PRIMARY KEY AUTOINCREMENT,
    cassette_id INTEGER NOT NULL REFERENCES cassettes(cassette_id),
    issue_date TEXT, receive_date TEXT,
    client_id INTEGER NOT NULL REFERENCES clients(client_id),
    copies INTEGER, return_date TEXT, returned INTEGER);
"""


class Database:
    """Аналог ADOConnection: з'єднання з базою, перевірка цілісності, початкові дані."""

    def __init__(self, path: str | Path = DB_PATH) -> None:
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")  # цілісність даних: вторинний ключ має існувати
        self.conn.executescript(SCHEMA)
        self._seed()

    def query(self, sql: str, params: Sequence[Any] = ()) -> list[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchall()

    def lookup_pairs(self, lookup: Lookup) -> list[tuple[Any, str]]:
        rows = self.query(f"SELECT {lookup.key} AS k, {lookup.result} AS r FROM {lookup.table} ORDER BY r")
        return [(row["k"], str(row["r"])) for row in rows]

    def close(self) -> None:
        self.conn.close()

    def _seed(self) -> None:
        """Навчальні дані, якщо таблиці порожні (вигадані приклади)."""
        c = self.conn
        if not self.query("SELECT 1 FROM students LIMIT 1"):
            c.executemany(
                "INSERT INTO students (last_name, first_name, middle_name, birth_date, grp) VALUES (?,?,?,?,?)",
                [("Коваленко", "Олена", "Петрівна", "2005-03-14", "КН-31"),
                 ("Шевченко", "Андрій", "Іванович", "2004-11-02", "КН-31"),
                 ("Мельник", "Ірина", "Олегівна", "2005-07-21", "КН-32")])
        if not self.query("SELECT 1 FROM cassettes LIMIT 1"):
            c.executemany(
                "INSERT INTO cassettes VALUES (?,?,?,?,?)",
                [(1, "Титанік", "Художній фільм", 25.0, "Фільм про катастрофу відомого лайнера."),
                 (2, "Ну, постривай!", "Мультиплікація", 15.0, "Серії мультфільму для всієї родини."),
                 (3, "Вперед!", "Бойовик", 20.0, "Динамічний фільм із погонями."),
                 (4, "Свій серед чужих", "Пригоди", 18.5, "Пригодницький фільм про часи революції.")])
        if not self.query("SELECT 1 FROM clients LIMIT 1"):
            c.executemany(
                "INSERT INTO clients VALUES (?,?,?)",
                [(1, "Іванов І.І.", "Паспортні дані та адреса проживання."),
                 (2, "Сидоров С.С.", "Паспортні дані; телефон."),
                 (3, "Петров П.П.", "Адреса проживання: м. Київ."),
                 (4, "Забубенний З.З.", "Постійний клієнт.")])
        if not self.query("SELECT 1 FROM rentals LIMIT 1"):
            c.executemany(
                "INSERT INTO rentals (cassette_id, issue_date, receive_date, client_id, copies, return_date, returned)"
                " VALUES (?,?,?,?,?,?,?)",
                [(2, "2024-09-20", "2024-09-21", 1, 1, "2024-09-25", 0),
                 (3, "2024-09-21", "2024-09-24", 2, 1, "2024-09-26", 1),
                 (4, "2024-09-22", "2024-09-26", 3, 2, "2024-09-30", 0),
                 (1, "2024-09-21", "2024-09-25", 1, 1, "2024-10-01", 1)])
        c.commit()


class Dataset:
    """Набір даних однієї таблиці (аналог ADOTable + DataSource).

    Стани: closed, browse (перегляд), insert (новий запис), edit (редагування).
    Візуальні компоненти підписуються методом subscribe(callback): callback(kind),
    де kind - "data" (змінився набір записів), "cursor" (інший поточний запис), "state".
    """

    def __init__(self, db: Database, table: str, fields: Sequence[Field]) -> None:
        self.db, self.table, self.fields = db, table, tuple(fields)
        self.key = next(f.name for f in self.fields if f.key)
        self.key_field = next(f for f in self.fields if f.key)
        self.rows: list[dict[str, Any]] = []
        self.index = -1
        self.state = "closed"
        self._buffer: dict[str, Any] = {}
        self._listeners: list[Callable[[str], None]] = []
        self._lookups: dict[str, dict[Any, str]] = {}

    # ----- підписка
    def subscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[str], None]) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)

    def _notify(self, kind: str) -> None:
        for callback in list(self._listeners):
            callback(kind)

    # ----- відкриття, оновлення
    def field(self, name: str) -> Field:
        return next(f for f in self.fields if f.name == name)

    def open(self, locate: Any = None) -> None:
        """Active = true: прочитати записи; locate - значення ключа, на якому стати."""
        self.rows = [dict(r) for r in self.db.query(f"SELECT * FROM {self.table} ORDER BY {self.key}")]
        self._lookups = {f.name: dict(self.db.lookup_pairs(f.lookup)) for f in self.fields if f.lookup}
        self.state = "browse"
        self.index = -1 if not self.rows else min(max(self.index, 0), len(self.rows) - 1)
        if locate is not None:
            for i, row in enumerate(self.rows):
                if row[self.key] == locate:
                    self.index = i
        self._notify("data")

    def refresh(self) -> None:
        self.open(locate=self.current[self.key] if self.current else None)

    def close(self) -> None:
        self.rows, self.index, self.state, self._buffer = [], -1, "closed", {}
        self._notify("data")

    @property
    def count(self) -> int:
        return len(self.rows)

    @property
    def current(self) -> dict[str, Any] | None:
        return self.rows[self.index] if 0 <= self.index < len(self.rows) else None

    def _require(self, *states: str) -> None:
        if self.state not in states:
            names = {"browse": "перегляду", "edit": "редагування", "insert": "вставки", "closed": "відкритий"}
            wanted = " або ".join(names[s] for s in states)
            raise DatasetError(f"Ця дія можлива лише в режимі {wanted}; зараз набір даних у режимі «{self.state}».")

    # ----- переміщення
    def move_to(self, i: int) -> None:
        self._require("browse")
        if not self.rows:
            return
        i = max(0, min(i, len(self.rows) - 1))
        if i != self.index:
            self.index = i
            self._notify("cursor")

    def first(self) -> None:
        self.move_to(0)

    def prior(self) -> None:
        self.move_to(self.index - 1)

    def next(self) -> None:
        self.move_to(self.index + 1)

    def last(self) -> None:
        self.move_to(len(self.rows) - 1)

    # ----- вставка, редагування, збереження, скасування, видалення
    def _default(self, f: Field) -> Any:
        return {"bool": False, "text": "", "memo": ""}.get(f.kind)

    def next_key(self) -> int:
        row = self.db.query(f"SELECT COALESCE(MAX({self.key}), 0) + 1 AS n FROM {self.table}")[0]
        return int(row["n"])

    def append(self) -> None:
        """Insert: новий порожній запис (ключ, що не є лічильником, пропонується автоматично)."""
        self._require("browse")
        self._buffer = {f.name: self._default(f) for f in self.fields if f.is_column and f.kind not in ("auto", "blob")}
        if self.key_field.kind != "auto":
            self._buffer[self.key] = self.next_key()
        self.state = "insert"
        self._notify("state")

    def edit(self) -> None:
        self._require("browse")
        if self.current is None:
            raise DatasetError("Немає запису для редагування.")
        self._buffer = {f.name: self._typed(f, self.current.get(f.name))
                        for f in self.fields if f.is_column and f.kind not in ("auto", "blob")}
        self.state = "edit"
        self._notify("state")

    def set_value(self, name: str, raw: Any) -> None:
        self._require("edit", "insert")
        f = self.field(name)
        if not f.is_column or f.kind == "auto":
            raise DatasetError(f"Поле «{f.caption}» не можна змінювати.")
        self._buffer[name] = self._coerce(f, raw)

    def post(self) -> None:
        self._require("edit", "insert")
        data: dict[str, Any] = {}
        for f in self.fields:
            if not f.is_column or f.kind == "auto":
                continue
            if f.kind == "blob":
                if f.name in self._buffer:
                    data[f.name] = self._buffer[f.name]
                continue
            value = self._buffer.get(f.name)
            if f.required and (value is None or value == ""):
                raise DatasetError(f"Поле «{f.caption}» обов’язкове для заповнення.")
            data[f.name] = self._to_db(f, value)
        try:
            with self.db.conn:
                if self.state == "insert":
                    cols = ", ".join(data)
                    marks = ", ".join("?" for _ in data)
                    cursor = self.db.conn.execute(f"INSERT INTO {self.table} ({cols}) VALUES ({marks})", list(data.values()))
                    locate = cursor.lastrowid if self.key_field.kind == "auto" else data[self.key]
                else:
                    assert self.current is not None
                    sets = ", ".join(f"{name} = ?" for name in data)
                    self.db.conn.execute(f"UPDATE {self.table} SET {sets} WHERE {self.key} = ?",
                                         [*data.values(), self.current[self.key]])
                    locate = data.get(self.key, self.current[self.key])
        except sqlite3.IntegrityError as exc:
            raise DatasetError(self._friendly(exc)) from exc
        self._buffer = {}
        self.open(locate=locate)

    def cancel(self) -> None:
        self._require("edit", "insert")
        self._buffer = {}
        self.state = "browse"
        self._notify("state")

    def delete(self) -> None:
        self._require("browse")
        if self.current is None:
            raise DatasetError("Немає запису для видалення.")
        try:
            with self.db.conn:
                self.db.conn.execute(f"DELETE FROM {self.table} WHERE {self.key} = ?", [self.current[self.key]])
        except sqlite3.IntegrityError as exc:
            raise DatasetError(self._friendly(exc)) from exc
        self.open()

    @staticmethod
    def _friendly(exc: sqlite3.IntegrityError) -> str:
        text = str(exc).upper()
        if "FOREIGN KEY" in text:
            return ("Порушено цілісність даних: зазначений код не існує в головній таблиці "
                    "або запис використовується в іншій таблиці.")
        if "UNIQUE" in text or "PRIMARY KEY" in text:
            return "Запис із таким кодом уже існує."
        if "NOT NULL" in text:
            return "Не заповнено обов’язкове поле."
        return f"Помилка бази даних: {exc}"

    # ----- значення полів
    def _typed(self, f: Field, raw: Any) -> Any:
        """Значення з бази -> тип Python (дата -> date, логічне -> bool)."""
        if raw is None:
            return self._default(f)
        if f.kind == "date":
            return raw if isinstance(raw, date) else date.fromisoformat(str(raw))
        if f.kind == "bool":
            return bool(raw)
        return raw

    def _to_db(self, f: Field, value: Any) -> Any:
        if f.kind == "date":
            return value.isoformat() if isinstance(value, date) else None
        if f.kind == "bool":
            return int(bool(value))
        return None if value == "" and f.kind in ("int", "real") else value

    def _coerce(self, f: Field, raw: Any) -> Any:
        """Текст із поля введення -> значення потрібного типу (або DatasetError)."""
        if f.kind in ("text", "memo"):
            text = "" if raw is None else str(raw).strip()
            if f.max_len and len(text) > f.max_len:
                raise DatasetError(f"Поле «{f.caption}»: не більше {f.max_len} символів (введено {len(text)}).")
            return text
        if f.kind == "bool":
            if isinstance(raw, str):
                return raw.strip().lower() in ("1", "true", "так", "yes", "y")
            return bool(raw)
        if f.kind == "blob":
            return bytes(raw) if raw is not None else None
        if raw is None or (isinstance(raw, str) and not raw.strip()):
            return None
        try:
            if f.kind == "int":
                return int(str(raw).strip())
            if f.kind == "real":
                number = float(str(raw).strip().replace(",", "."))
                if not math.isfinite(number):
                    raise ValueError
                return number
            if f.kind == "date":
                if isinstance(raw, date):
                    return raw
                return datetime.strptime(str(raw).strip(), DATE_FORMAT).date()
        except ValueError:
            hints = {"int": "має бути цілим числом", "real": "має бути числом",
                     "date": "має вигляд дд.мм.рррр"}
            raise DatasetError(f"Поле «{f.caption}» {hints[f.kind]}.") from None
        return raw

    def value(self, name: str) -> Any:
        """Значення поля: з буфера під час редагування, інакше з поточного запису."""
        f = self.field(name)
        if self.state in ("edit", "insert") and f.is_column and f.kind not in ("auto", "blob"):
            return self._buffer.get(name)
        row = self.current
        if row is None:
            return None
        if f.kind == "lookup":
            assert f.lookup is not None
            return self._lookups[f.name].get(row[f.lookup.key_field], "")
        return self._typed(f, row.get(name)) if f.kind != "blob" else row.get(name)

    def edit_text(self, name: str) -> str:
        """Текст для поля введення у формі."""
        f = self.field(name)
        if f.kind == "lookup":
            assert f.lookup is not None
            key = self._buffer.get(f.lookup.key_field) if self.state in ("edit", "insert") else None
            return self._lookups[f.name].get(key, "") if key is not None else ""
        return self.format_value(f, self.value(name))

    @staticmethod
    def format_value(f: Field, value: Any) -> str:
        if value is None:
            return ""
        if f.kind == "date":
            return value.strftime(DATE_FORMAT) if isinstance(value, date) else str(value)
        if f.kind == "bool":
            return "Так" if value else "Ні"
        if f.kind == "real":
            return f"{value:.2f}"
        return str(value)

    def display(self, f: Field, row: dict[str, Any]) -> str:
        """Текст клітинки гратки (DBGrid)."""
        if f.kind == "lookup":
            assert f.lookup is not None
            return self._lookups[f.name].get(row[f.lookup.key_field], "")
        raw = row.get(f.name)
        if f.kind == "memo":
            return "(MEMO)" if raw else ""
        if f.kind == "blob":
            return "(BLOB)" if raw else ""
        return self.format_value(f, self._typed(f, raw) if raw is not None else None)

    def lookup_choices(self, f: Field) -> list[tuple[Any, str]]:
        assert f.lookup is not None
        return self.db.lookup_pairs(f.lookup)


class DataModule:
    """Контейнер невізуальних компонентів (форма Data Module, DM2 у методичці)."""

    def __init__(self, path: str | Path = DB_PATH) -> None:
        self.db = Database(path)
        self.students = Dataset(self.db, "students", STUDENT_FIELDS)
        self.cassettes = Dataset(self.db, "cassettes", CASSETTE_FIELDS)
        self.clients = Dataset(self.db, "clients", CLIENT_FIELDS)
        self.rentals = Dataset(self.db, "rentals", RENTAL_FIELDS)
        # у «Прокаті» поля підстановки показують назви й імена: після змін головних таблиць - оновити
        self.cassettes.subscribe(lambda kind: kind == "data" and self.rentals.state == "browse" and self.rentals.refresh())
        self.clients.subscribe(lambda kind: kind == "data" and self.rentals.state == "browse" and self.rentals.refresh())

    @property
    def datasets(self) -> tuple[Dataset, ...]:
        return self.students, self.cassettes, self.clients, self.rentals

    def open_all(self) -> None:
        for dataset in self.datasets:
            dataset.open()

    def close(self) -> None:
        for dataset in self.datasets:
            dataset.close()
        self.db.close()


def expect_error(action: Callable[[], Any], fragment: str) -> None:
    try:
        action()
    except DatasetError as exc:
        assert fragment in str(exc), f"очікувалося «{fragment}», отримано «{exc}»"
    else:
        raise AssertionError(f"очікувалась помилка з «{fragment}»")


def run_self_tests() -> None:
    """Перевірка без вікна: python lab13_core.py"""
    dm = DataModule(":memory:")
    dm.open_all()
    assert (dm.students.count, dm.cassettes.count, dm.clients.count, dm.rentals.count) == (3, 4, 4, 4)

    # навігація
    s = dm.students
    assert s.index == 0
    s.last(); assert s.index == 2
    s.next(); assert s.index == 2          # далі кінця не йдемо
    s.first(); s.prior(); assert s.index == 0
    s.move_to(1); assert s.current["last_name"] == "Шевченко"

    # вставка студента, перевірки полів
    s.append(); assert s.state == "insert"
    expect_error(s.post, "обов’язкове")
    s.set_value("last_name", "Бондаренко"); s.set_value("first_name", "Марія")
    expect_error(lambda: s.set_value("birth_date", "31.02.2005"), "дд.мм.рррр")
    s.set_value("birth_date", "15.05.2005"); s.set_value("grp", "КН-31")
    expect_error(s.first, "режимі")        # у режимі вставки переміщатись не можна
    s.post()
    assert s.state == "browse" and s.count == 4 and s.current["last_name"] == "Бондаренко"
    assert s.current["birth_date"] == "2005-05-15"
    assert s.display(s.field("birth_date"), s.current) == "15.05.2005"

    # редагування і скасування
    s.edit(); s.set_value("grp", "КН-32"); s.cancel()
    assert s.current["grp"] == "КН-31"
    s.edit(); s.set_value("grp", "КН-32"); s.post()
    assert s.current["grp"] == "КН-32" and s.current["last_name"] == "Бондаренко"

    # Blob-поле «Фотографія»
    photo = bytes(range(256)) * 4
    s.edit(); s.set_value("photo", photo); s.post()
    s.refresh(); assert s.current["photo"] == photo
    assert s.display(s.field("photo"), s.current) == "(BLOB)"
    s.delete(); assert s.count == 3

    # довжина тексту (Size = 25 для назви касети)
    c = dm.cassettes
    c.append()
    expect_error(lambda: c.set_value("title", "x" * 26), "не більше 25")
    c.set_value("title", "Нова касета"); c.set_value("price", "12,5"); c.post()
    assert c.count == 5 and c.current["price"] == 12.5 and c.current["cassette_id"] == 5

    # цілісність даних: недійсний вторинний ключ і видалення використаного запису
    r = dm.rentals
    r.append(); r.set_value("cassette_id", 99); r.set_value("client_id", 1)
    expect_error(r.post, "цілісність")
    r.cancel()
    c.first(); expect_error(c.delete, "цілісність")   # касета №1 є в прокаті
    c.last(); c.delete(); assert c.count == 4          # нова касета ніде не використана

    # поле підстановки (Lookup): показує назву касети, а в таблицю йде код
    f = r.field("cassette")
    assert r.display(f, r.rows[0]) == "Ну, постривай!"
    choices = r.lookup_choices(f)
    assert [t for _k, t in choices] == sorted(t for _k, t in choices) and len(choices) == 4
    r.append(); r.set_value("cassette_id", 3); r.set_value("client_id", 2)
    r.set_value("issue_date", "01.10.2024"); r.set_value("copies", "1"); r.set_value("returned", True)
    r.post()
    assert r.count == 5 and r.current["cassette_id"] == 3 and r.current["returned"] == 1
    assert r.value("cassette") == "Вперед!" and r.value("returned") is True

    # зміна головної таблиці оновлює поле підстановки в «Прокаті»
    c.move_to(2); c.edit(); c.set_value("title", "Вперед-2"); c.post()
    assert any(r.display(f, row) == "Вперед-2" for row in r.rows)
    dm.close()


if __name__ == "__main__":
    run_self_tests()
    print("lab13_core: усі перевірки пройдено.")
