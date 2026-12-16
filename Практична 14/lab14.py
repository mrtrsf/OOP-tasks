"""
lab14.py - Практична робота №14: доступ до бази даних (Tkinter + SQLite).

Сторінки вікна:
  1. «Керування даними»        - форма з полями (DBEdit), кнопки Додати / Редагувати / Видалити / Скасувати / Зберегти,
                                 First-Prior-Next-Last, MoveBy, обхід записів у циклі (First ... Eof);
  2. «Сортування, фільтр, пошук» - Sort, Filter / Filtered, Locate (одне й два поля), Lookup;
  3. «Запити SQL»              - аналог ADOQuery: текст запиту в Memo, результат у таблиці, пошук LIKE під час введення;
  4. «Навчальна система»       - уроки з бази даних, прогрес, відгуки, кнопка запуску відповідної практичної.

Дані й обчислення - у lab14_core.py (та lab13_core.py). Python 3.13, тільки стандартна бібліотека.
Окремий запуск:  python lab14.py
"""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk
from typing import Any

from lab13 import BG, BORDER, CARD, DARK, GREEN, HEADER, MUTED, PANEL, UI, UI_B, UI_S, DBGrid, make_button
from lab14_core import OPERATORS, Condition, DataModule14, Dataset14, DatasetError, QueryResult, QueryRunner

STATE_NAMES = {"browse": "перегляд", "insert": "вставка нового запису", "edit": "редагування", "closed": "закрито"}


def error(parent: tk.Misc, exc: Exception) -> None:
    messagebox.showerror("Помилка", str(exc), parent=parent)


def set_entry(entry: tk.Entry, text: str, editable: bool) -> None:
    entry.configure(state="normal")
    entry.delete(0, "end")
    entry.insert(0, text)
    entry.configure(state="normal" if editable else "readonly")


def set_text(widget: tk.Text, text: str, editable: bool) -> None:
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", text)
    widget.configure(state="normal" if editable else "disabled")


# ---------------------------------------------------------------- поля запису (DBEdit, DBMemo, DBLookupComboBox)
class FormPanel(tk.LabelFrame):
    """Поля поточного запису. У режимі перегляду вони лише для читання, у вставці й редагуванні - доступні."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, text="Запис", bg=BG, fg=DARK, font=UI_B, padx=10, pady=8)
        self.ds: Dataset14 | None = None
        self.widgets: dict[str, tuple[Any, str, Any]] = {}  # поле -> (Field, вид, віджет або змінна)
        self.choices: dict[str, dict[str, Any]] = {}

    def bind(self, ds: Dataset14) -> None:
        if self.ds is not None:
            self.ds.unsubscribe(self.refresh)
        for child in self.winfo_children():
            child.destroy()
        self.ds, self.widgets, self.choices = ds, {}, {}
        row = 0
        for f in ds.fields:
            if f.kind == "blob" or not (f.form or (f.kind in ("auto", "calc") and f.visible)):
                continue
            tk.Label(self, text=f.caption, bg=BG, fg=DARK, font=UI_B).grid(row=row, column=0, sticky="nw",
                                                                            padx=(0, 10), pady=3)
            if f.kind == "memo":
                widget: Any = tk.Text(self, width=36, height=3, font=UI, relief="solid", bd=1, wrap="word")
                self.widgets[f.name] = (f, "memo", widget)
            elif f.kind == "bool":
                widget = tk.BooleanVar(value=False)
                self.widgets[f.name] = (f, "bool", widget)
                tk.Checkbutton(self, variable=widget, text="Так", bg=BG, activebackground=BG, font=UI).grid(
                    row=row, column=1, sticky="w")
                row += 1
                continue
            elif f.kind == "lookup":
                pairs = ds.lookup_choices(f)
                self.choices[f.name] = {text: key for key, text in pairs}
                widget = ttk.Combobox(self, values=[t for _k, t in pairs], state="readonly", width=34)
                self.widgets[f.name] = (f, "lookup", widget)
            else:
                widget = tk.Entry(self, width=38, font=UI, relief="solid", bd=1)
                self.widgets[f.name] = (f, "entry", widget)
            widget.grid(row=row, column=1, sticky="w", pady=3)
            row += 1
        ds.subscribe(self.refresh)
        self.refresh()

    def refresh(self, _kind: str = "") -> None:
        ds = self.ds
        if ds is None:
            return
        editing = ds.state in ("edit", "insert")
        for name, (f, kind, widget) in self.widgets.items():
            editable = editing and f.kind not in ("auto", "calc")
            if kind == "bool":
                widget.set(bool(ds.value(name)))
            elif kind == "memo":
                set_text(widget, ds.edit_text(name), editable)
            elif kind == "lookup":
                text = ds.edit_text(name) if editing else str(ds.value(name) or "")
                widget.set(text)
                widget.configure(state="readonly" if editable else "disabled")
            elif f.kind == "calc":
                set_entry(widget, ds.display(f, ds.current) if ds.current else "", False)
            elif f.kind == "auto":
                set_entry(widget, "(автоматично)" if ds.state == "insert" else
                          str(ds.current[f.name]) if ds.current else "", False)
            else:
                set_entry(widget, ds.edit_text(name), editable)

    def collect(self) -> None:
        """Передати значення з полів у буфер набору даних (перед Post)."""
        assert self.ds is not None
        for name, (f, kind, widget) in self.widgets.items():
            if f.kind in ("auto", "calc"):
                continue
            if kind == "lookup":
                assert f.lookup is not None
                key = self.choices[name].get(widget.get())
                if key is None:
                    raise DatasetError(f"Оберіть значення в полі «{f.caption}» зі списку.")
                self.ds.set_value(f.lookup.key_field, key)
            elif kind == "bool":
                self.ds.set_value(name, widget.get())
            elif kind == "memo":
                self.ds.set_value(name, widget.get("1.0", "end-1c"))
            else:
                self.ds.set_value(name, widget.get())


# ---------------------------------------------------------------- сторінка 1: керування даними
class FormPage(tk.Frame):
    title = "Керування даними"

    def __init__(self, master: tk.Misc, module: DataModule14) -> None:
        super().__init__(master, bg=BG)
        self.datasets = {"Касети": module.cassettes, "Клієнти": module.clients,
                         "Прокат": module.rentals, "Студенти": module.students}
        self.ds = module.cassettes
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=14, pady=(12, 4))
        tk.Label(top, text="Таблиця:", bg=BG, fg=DARK, font=UI_B).pack(side="left")
        self.table = tk.StringVar(value="Касети")
        combo = ttk.Combobox(top, textvariable=self.table, values=list(self.datasets), state="readonly", width=14)
        combo.pack(side="left", padx=8)
        combo.bind("<<ComboboxSelected>>", lambda _e: self.select(self.table.get()))
        tk.Label(top, text="Керування записами програмно: Insert, Edit, Delete, Cancel, Post.", bg=BG, fg=MUTED,
                 font=UI_S).pack(side="left", padx=10)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=4)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", anchor="n")
        self.panel = FormPanel(left)
        self.panel.pack(fill="x")
        self.state_label = tk.Label(left, bg=BG, fg=GREEN, font=UI_B, anchor="w")
        self.state_label.pack(fill="x", pady=(6, 0))
        self.counter = tk.Label(left, bg=BG, fg=MUTED, font=UI_S, anchor="w")
        self.counter.pack(fill="x")

        actions = tk.Frame(left, bg=BG)
        actions.pack(anchor="w", pady=(8, 4))
        self.buttons: dict[str, tk.Button] = {}
        for text, name, command in (("Додати", "append", lambda: self.run(self.ds.append)),
                                    ("Редагувати", "edit", lambda: self.run(self.ds.edit)),
                                    ("Видалити", "delete", self.delete),
                                    ("Скасувати", "cancel", lambda: self.run(self.ds.cancel)),
                                    ("Зберегти", "post", self.save)):
            self.buttons[name] = make_button(actions, text, command, primary=name == "post", small=True)
            self.buttons[name].pack(side="left", padx=2)
        nav = tk.Frame(left, bg=BG)
        nav.pack(anchor="w", pady=4)
        for text, name, command in (("<<", "first", lambda: self.run(self.ds.first)),
                                    ("<", "prior", lambda: self.run(self.ds.prior)),
                                    (">", "next", lambda: self.run(self.ds.next)),
                                    (">>", "last", lambda: self.run(self.ds.last))):
            self.buttons[name] = make_button(nav, text, command, small=True)
            self.buttons[name].pack(side="left", padx=2)
        self.step = tk.IntVar(value=2)
        tk.Spinbox(nav, from_=-50, to=50, textvariable=self.step, width=4, font=UI).pack(side="left", padx=(10, 2))
        self.buttons["moveby"] = make_button(nav, "MoveBy", self.move_by, small=True)
        self.buttons["moveby"].pack(side="left", padx=2)

        right = tk.LabelFrame(body, text="Обхід записів: First - while (!Eof) - Next", bg=BG, fg=DARK, font=UI_B,
                              padx=8, pady=6)
        right.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self.log = tk.Text(right, width=56, height=16, font=("Consolas", 10), relief="solid", bd=1, state="disabled")
        self.log.pack(fill="both", expand=True)
        row = tk.Frame(right, bg=BG)
        row.pack(anchor="w", pady=(6, 0))
        make_button(row, "Вивести всі записи", self.walk, primary=True, small=True).pack(side="left", padx=2)
        make_button(row, "Очистити", lambda: set_text(self.log, "", False), small=True).pack(side="left", padx=2)
        self.select("Касети")
        self.bind("<Destroy>", lambda e: self.ds.unsubscribe(self.refresh_state) if e.widget is self else None)

    def select(self, name: str) -> None:
        self.ds.unsubscribe(self.refresh_state)
        if self.ds.state in ("edit", "insert"):
            self.ds.cancel()
        self.ds = self.datasets[name]
        self.panel.bind(self.ds)
        self.ds.subscribe(self.refresh_state)
        self.refresh_state()

    def refresh_state(self, _kind: str = "") -> None:
        ds = self.ds
        editing = ds.state in ("edit", "insert")
        browse = ds.state == "browse"
        can = lambda ok: "normal" if ok else "disabled"  # noqa: E731
        self.buttons["append"].configure(state=can(browse))
        for name in ("edit", "delete", "first", "prior", "next", "last", "moveby"):
            self.buttons[name].configure(state=can(browse and not ds.is_empty))
        for name in ("cancel", "post"):
            self.buttons[name].configure(state=can(editing))
        self.state_label.configure(text=f"Режим: {STATE_NAMES.get(ds.state, ds.state)}")
        self.counter.configure(text="Набір даних порожній (IsEmpty)" if ds.is_empty
                               else f"Запис {ds.index + 1} з {ds.count}")

    def run(self, action: Callable[[], None]) -> None:
        try:
            action()
        except DatasetError as exc:
            error(self, exc)

    def delete(self) -> None:
        if messagebox.askyesno("Видалення", "Видалити поточний запис?", parent=self):
            self.run(self.ds.delete)

    def save(self) -> None:
        try:
            self.panel.collect()
            self.ds.post()
        except DatasetError as exc:
            error(self, exc)

    def move_by(self) -> None:
        try:
            self.run(lambda: self.ds.move_by(int(self.step.get())))
        except (tk.TclError, ValueError):
            messagebox.showerror("Помилка", "MoveBy: введіть ціле число.", parent=self)

    def walk(self) -> None:
        """Обхід записів у циклі та виведення значень полів у журнал."""
        ds = self.ds
        visible = [f for f in ds.fields if f.visible]
        remember = ds.current[ds.key] if ds.current else None
        lines = [" | ".join(f.caption for f in visible), "-" * 60]
        for row in ds.iterate():
            lines.append(" | ".join(ds.display(f, row) for f in visible))
        if ds.is_empty:
            lines.append("(немає записів)")
        lines.append(f"Усього записів: {ds.count}")
        set_text(self.log, "\n".join(lines), False)
        if remember is not None:
            ds.refresh()  # повернути курсор на запис, з якого починали
            for i, row in enumerate(ds.rows):
                if row[ds.key] == remember:
                    ds.move_to(i)


# ---------------------------------------------------------------- сторінка 2: сортування, фільтр, пошук
class SortFilterPage(tk.Frame):
    title = "Сортування, фільтр, пошук"

    def __init__(self, master: tk.Misc, module: DataModule14) -> None:
        super().__init__(master, bg=BG)
        self.datasets = {"Касети": module.cassettes, "Клієнти": module.clients, "Прокат": module.rentals}
        self.ds = module.cassettes
        self.cassettes = module.cassettes
        self.captions: dict[str, str] = {}
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=14, pady=(12, 4))
        tk.Label(top, text="Таблиця:", bg=BG, fg=DARK, font=UI_B).pack(side="left")
        self.table = tk.StringVar(value="Касети")
        combo = ttk.Combobox(top, textvariable=self.table, values=list(self.datasets), state="readonly", width=14)
        combo.pack(side="left", padx=8)
        combo.bind("<<ComboboxSelected>>", lambda _e: self.select(self.table.get()))
        self.info = tk.Label(top, bg=BG, fg=MUTED, font=UI_S)
        self.info.pack(side="left", padx=12)
        self.holder = tk.Frame(self, bg=BG)
        self.holder.pack(fill="both", expand=True, padx=14, pady=4)
        controls = tk.Frame(self, bg=BG)
        controls.pack(fill="x", padx=14, pady=(2, 10))

        def group(title: str) -> tk.LabelFrame:
            box = tk.LabelFrame(controls, text=title, bg=BG, fg=DARK, font=UI_B, padx=8, pady=4)
            box.pack(side="left", fill="y", padx=(0, 8))
            return box

        # --- сортування
        box = group("Сортування (Sort)")
        self.sort_field, self.sort_desc = tk.StringVar(), tk.BooleanVar(value=False)
        self.sort_combo = ttk.Combobox(box, textvariable=self.sort_field, state="readonly", width=18)
        self.sort_combo.pack(anchor="w")
        tk.Checkbutton(box, text="за спаданням", variable=self.sort_desc, bg=BG, activebackground=BG, font=UI).pack(anchor="w")
        make_button(box, "Сортувати", self.sort, primary=True, small=True).pack(anchor="w", pady=2)
        make_button(box, "Скинути", lambda: self.run(self.ds.clear_sort), small=True).pack(anchor="w")

        # --- фільтр
        box = group("Фільтр (Filter, Filtered)")
        self.f_field = [tk.StringVar(), tk.StringVar()]
        self.f_op = [tk.StringVar(value="="), tk.StringVar(value="=")]
        self.f_value = [tk.StringVar(), tk.StringVar()]
        self.logic = tk.StringVar(value="І")
        self.f_combos: list[ttk.Combobox] = []
        for i in range(2):
            row = tk.Frame(box, bg=BG)
            row.pack(anchor="w", pady=1)
            combo = ttk.Combobox(row, textvariable=self.f_field[i], state="readonly", width=16)
            combo.pack(side="left")
            self.f_combos.append(combo)
            ttk.Combobox(row, textvariable=self.f_op[i], values=list(OPERATORS), state="readonly", width=13).pack(side="left", padx=2)
            tk.Entry(row, textvariable=self.f_value[i], width=14, font=UI, relief="solid", bd=1).pack(side="left")
            if i == 0:
                ttk.Combobox(row, textvariable=self.logic, values=["І", "АБО"], state="readonly", width=5).pack(side="left", padx=4)
        row = tk.Frame(box, bg=BG)
        row.pack(anchor="w", pady=2)
        make_button(row, "Фільтрувати", self.apply_filter, primary=True, small=True).pack(side="left", padx=2)
        make_button(row, "Зняти фільтр", lambda: self.run(self.ds.clear_filter), small=True).pack(side="left", padx=2)

        # --- пошук
        box = group("Пошук (Locate, Lookup)")
        self.s_field = [tk.StringVar(), tk.StringVar()]
        self.s_value = [tk.StringVar(), tk.StringVar()]
        self.use_second = tk.BooleanVar(value=False)
        self.ignore_case, self.partial = tk.BooleanVar(value=True), tk.BooleanVar(value=False)
        self.s_combos: list[ttk.Combobox] = []
        for i in range(2):
            row = tk.Frame(box, bg=BG)
            row.pack(anchor="w", pady=1)
            combo = ttk.Combobox(row, textvariable=self.s_field[i], state="readonly", width=16)
            combo.pack(side="left")
            self.s_combos.append(combo)
            tk.Entry(row, textvariable=self.s_value[i], width=16, font=UI, relief="solid", bd=1).pack(side="left", padx=2)
            if i == 1:
                tk.Checkbutton(row, text="друге поле", variable=self.use_second, bg=BG, activebackground=BG, font=UI_S).pack(side="left")
        row = tk.Frame(box, bg=BG)
        row.pack(anchor="w")
        tk.Checkbutton(row, text="без урахування регістру", variable=self.ignore_case, bg=BG, activebackground=BG, font=UI_S).pack(side="left")
        tk.Checkbutton(row, text="початок рядка", variable=self.partial, bg=BG, activebackground=BG, font=UI_S).pack(side="left")
        make_button(box, "Знайти (Locate)", self.locate, primary=True, small=True).pack(anchor="w", pady=2)
        self.lookup_title, self.lookup_kind = tk.StringVar(), tk.StringVar()
        row = tk.Frame(box, bg=BG)
        row.pack(anchor="w")
        tk.Label(row, text="Lookup, касета:", bg=BG, font=UI_S).pack(side="left")
        tk.Entry(row, textvariable=self.lookup_title, width=11, font=UI, relief="solid", bd=1).pack(side="left", padx=2)
        tk.Entry(row, textvariable=self.lookup_kind, width=11, font=UI, relief="solid", bd=1).pack(side="left", padx=2)
        make_button(row, "Lookup", self.lookup, small=True).pack(side="left", padx=2)
        self.lookup_result = tk.Label(box, bg=BG, fg=GREEN, font=UI_S, anchor="w")
        self.lookup_result.pack(anchor="w")
        self.select("Касети")

    def select(self, name: str) -> None:
        self.ds.unsubscribe(self.update_info)
        self.ds = self.datasets[name]
        for child in self.holder.winfo_children():
            child.destroy()
        DBGrid(self.holder, self.ds, height=9).pack(fill="both", expand=True)
        usable = [f for f in self.ds.fields if f.visible and f.kind not in ("blob", "memo")]
        self.captions = {f.caption: f.name for f in usable}
        values = list(self.captions)
        for combo in (self.sort_combo, *self.f_combos, *self.s_combos):
            combo.configure(values=values)
        for var in (self.sort_field, *self.f_field, *self.s_field):
            var.set(values[0] if values else "")
        if len(values) > 1:
            self.s_field[1].set(values[1])
            self.f_field[1].set(values[1])
        self.ds.subscribe(self.update_info)
        self.update_info()
        self.lookup_result.configure(text="" if name == "Касети" else "Lookup за назвою й типом - для таблиці «Касети».")

    def update_info(self, _kind: str = "") -> None:
        ds = self.ds
        parts = [f"Записів: {ds.count} з {ds.total}"]
        if ds.sort_field:
            parts.append(f"сортування: {ds.field(ds.sort_field).caption}{' (↓)' if ds.sort_desc else ''}")
        if ds.filtered:
            parts.append("фільтр увімкнено")
        self.info.configure(text="; ".join(parts))

    def run(self, action: Callable[[], None]) -> None:
        try:
            action()
        except DatasetError as exc:
            error(self, exc)

    def _name(self, var: tk.StringVar) -> str:
        if var.get() not in self.captions:
            raise DatasetError("Оберіть поле зі списку.")
        return self.captions[var.get()]

    def sort(self) -> None:
        self.run(lambda: self.ds.sort_by(self._name(self.sort_field), self.sort_desc.get()))

    def apply_filter(self) -> None:
        def apply() -> None:
            conditions = [Condition(self._name(self.f_field[i]), self.f_op[i].get(), self.f_value[i].get())
                          for i in range(2) if self.f_value[i].get().strip() or self.f_op[i].get() in ("<>",)]
            if not conditions:
                raise DatasetError("Введіть значення хоча б для однієї умови.")
            self.ds.set_filter(conditions, match_all=self.logic.get() == "І")
        self.run(apply)

    def locate(self) -> None:
        def find() -> None:
            count = 2 if self.use_second.get() else 1
            names = [self._name(self.s_field[i]) for i in range(count)]
            values = [self.s_value[i].get() for i in range(count)]
            if not self.ds.locate(names, values, partial=self.partial.get(), case_insensitive=self.ignore_case.get()):
                messagebox.showinfo("Пошук", "Таких даних немає!", parent=self)
        self.run(find)

    def lookup(self) -> None:
        def find() -> None:
            found = self.cassettes.lookup(["title", "kind"], [self.lookup_title.get(), self.lookup_kind.get()],
                                          ["cassette_id", "price"], case_insensitive=self.ignore_case.get())
            self.lookup_result.configure(text="Касету не знайдено." if found is None
                                         else f"Знайдено: Код_касети = {found[0]}, Ціна = {found[1]}")
        self.run(find)


# ---------------------------------------------------------------- сторінка 3: запити SQL
class ResultGrid(tk.Frame):
    """Таблиця результату запиту: стовпці будуються з результату."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=BG)
        self.tree = ttk.Treeview(self, show="headings", height=10)
        scroll_y = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def show(self, result: QueryResult) -> None:
        self.tree.delete(*self.tree.get_children())
        self.tree.configure(columns=result.columns)
        for column in result.columns:
            self.tree.heading(column, text=column)
            self.tree.column(column, width=max(90, 11 * len(column)), stretch=False, anchor="w")
        for i, row in enumerate(result.rows):
            self.tree.insert("", "end", iid=str(i), values=["" if v is None else str(v) for v in row])


class QueryPage(tk.Frame):
    title = "Запити SQL"
    SCHEMA_HINT = ("Таблиці й поля:\n\ncassettes: cassette_id, title, kind, price, info\n"
                   "clients: client_id, full_name, info\nrentals: op_id, cassette_id, issue_date,\n"
                   "  receive_date, client_id, copies,\n  return_date, returned\n"
                   "students: id, last_name, first_name,\n  middle_name, birth_date, grp\n"
                   "lessons: lesson_id, title, practice, module\n\nUL(x) - нижній регістр для кирилиці:\n"
                   "UL(full_name) LIKE '%ов%'")

    def __init__(self, master: tk.Misc, module: DataModule14) -> None:
        super().__init__(master, bg=BG)
        self.runner: QueryRunner = module.query
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=14, pady=(12, 4))
        tk.Label(top, text="Приклад запиту:", bg=BG, fg=DARK, font=UI_B).pack(side="left")
        self.example = tk.StringVar(value=QueryRunner.EXAMPLES[0][0])
        ttk.Combobox(top, textvariable=self.example, values=[t for t, _s in QueryRunner.EXAMPLES],
                     state="readonly", width=44).pack(side="left", padx=8)
        make_button(top, "Вставити в запит", self.insert_example, small=True).pack(side="left", padx=2)
        make_button(top, "Виконати запит", self.execute, primary=True, small=True).pack(side="left", padx=2)
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=4)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        self.sql = tk.Text(left, height=6, font=("Consolas", 11), relief="solid", bd=1, wrap="word")
        self.sql.pack(fill="x")
        self.sql.insert("1.0", QueryRunner.EXAMPLES[0][1])
        self.status = tk.Label(left, bg=BG, fg=GREEN, font=UI_S, anchor="w")
        self.status.pack(fill="x", pady=2)
        self.grid_view = ResultGrid(left)
        self.grid_view.pack(fill="both", expand=True)
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="y", padx=(12, 0))
        tk.Label(right, text="Пошук клієнта під час введення (LIKE):", bg=BG, fg=DARK, font=UI_B).pack(anchor="w")
        self.search = tk.StringVar()
        tk.Entry(right, textvariable=self.search, width=28, font=UI, relief="solid", bd=1).pack(anchor="w", pady=3)
        self.search.trace_add("write", lambda *_a: self.live_search())
        hint = tk.Label(right, text=self.SCHEMA_HINT, bg=CARD, fg=DARK, font=("Consolas", 9), justify="left",
                        anchor="nw", padx=8, pady=6, relief="solid", bd=1)
        hint.pack(anchor="w", pady=8)

    def insert_example(self) -> None:
        for title, sql in QueryRunner.EXAMPLES:
            if title == self.example.get():
                self.sql.delete("1.0", "end")
                self.sql.insert("1.0", sql)

    def _show(self, action: Callable[[], QueryResult]) -> None:
        try:
            result = action()
        except DatasetError as exc:
            self.status.configure(text="", fg="#a33")
            error(self, exc)
            return
        self.grid_view.show(result)
        note = " (показано перші 1000)" if result.truncated else ""
        self.status.configure(text=f"Рядків: {len(result.rows)}{note}", fg=GREEN)

    def execute(self) -> None:
        self._show(lambda: self.runner.run(self.sql.get("1.0", "end")))

    def live_search(self) -> None:
        text = self.search.get()
        if text.strip():
            self._show(lambda: self.runner.search_clients(text))


# ---------------------------------------------------------------- сторінка 4: навчальна система
class CoursePage(tk.Frame):
    title = "Навчальна система"

    def __init__(self, master: tk.Misc, module: DataModule14, opener: Callable[[str], bool] | None = None) -> None:
        super().__init__(master, bg=BG)
        self.module, self.opener = module, opener
        self.ds = module.lessons
        tk.Label(self, text="Курс: програмування й ООП", bg=BG, fg=DARK, font=("Segoe UI", 15, "bold")).pack(
            anchor="w", padx=14, pady=(12, 0))
        tk.Label(self, text="Уроки зберігаються в базі даних; кожна практична відкривається кнопкою.", bg=BG,
                 fg=MUTED, font=UI_S).pack(anchor="w", padx=14)
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=8)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        DBGrid(left, self.ds, height=11).pack(fill="both", expand=True)
        self.progress_label = tk.Label(left, bg=BG, fg=DARK, font=UI_B, anchor="w")
        self.progress_label.pack(fill="x", pady=(8, 2))
        self.bar = ttk.Progressbar(left, orient="horizontal", mode="determinate", length=300)
        self.bar.pack(anchor="w")
        feedback = tk.LabelFrame(left, text="Відгук про систему", bg=BG, fg=DARK, font=UI_B, padx=8, pady=4)
        feedback.pack(fill="x", pady=8)
        self.message = tk.StringVar()
        tk.Entry(feedback, textvariable=self.message, width=48, font=UI, relief="solid", bd=1).pack(side="left", padx=(0, 6))
        make_button(feedback, "Надіслати", self.send, primary=True, small=True).pack(side="left")
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self.content = tk.Text(right, width=50, height=7, font=UI, relief="solid", bd=1, wrap="word", state="disabled")
        self.content.pack(fill="x")
        self.code = tk.Text(right, width=50, height=9, font=("Consolas", 10), relief="solid", bd=1, state="disabled", bg="#fbfffc")
        self.code.pack(fill="x", pady=6)
        row = tk.Frame(right, bg=BG)
        row.pack(anchor="w")
        self.open_button = make_button(row, "Відкрити практичну", self.open_module, primary=True, small=True)
        self.open_button.pack(side="left", padx=2)
        self.mark_button = make_button(row, "Позначити пройденим", self.toggle, small=True)
        self.mark_button.pack(side="left", padx=2)
        self.ds.subscribe(self.refresh)
        self.bind("<Destroy>", lambda e: self.ds.unsubscribe(self.refresh) if e.widget is self else None)
        self.refresh()

    def refresh(self, _kind: str = "") -> None:
        row = self.ds.current
        set_text(self.content, (row.get("content") or "") if row else "", False)
        set_text(self.code, (row.get("code") or "") if row else "", False)
        done, total = self.module.progress()
        self.progress_label.configure(text=f"Пройдено уроків: {done} з {total}")
        self.bar.configure(maximum=max(total, 1), value=done)
        finished = bool(row) and row["lesson_id"] in self.ds.cache.get("done", ())
        self.mark_button.configure(text="Зняти позначку" if finished else "Позначити пройденим",
                                   state="normal" if row else "disabled")
        has_module = bool(row and row.get("module")) and self.opener is not None
        self.open_button.configure(state="normal" if has_module else "disabled")

    def toggle(self) -> None:
        row = self.ds.current
        if row:
            done = row["lesson_id"] in self.ds.cache.get("done", ())
            self.module.mark(row["lesson_id"], not done)

    def open_module(self) -> None:
        row = self.ds.current
        if row and row.get("module") and self.opener is not None:
            if not self.opener(row["module"]):
                messagebox.showinfo("Практична", "Цей модуль не знайдено (перевірте файли поруч із програмою).", parent=self)

    def send(self) -> None:
        try:
            self.module.add_feedback(self.message.get())
        except DatasetError as exc:
            error(self, exc)
            return
        self.message.set("")
        messagebox.showinfo("Відгук", "Дякуємо! Відгук збережено.", parent=self)


# ---------------------------------------------------------------- вікно
class Lab14App(tk.Toplevel):
    START = {"form": 0, "filter": 1, "query": 2, "course": 3}

    def __init__(self, master: tk.Misc | None = None, module: DataModule14 | None = None,
                 opener: Callable[[str], bool] | None = None, start: str = "form") -> None:
        super().__init__(master)
        self.owns_module = module is None
        self.module = module or DataModule14()
        self.module.open_all()
        self.title("Практична робота №14 - Доступ до бази даних")
        self.geometry("1180x800")
        self.minsize(1050, 720)
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self.close)
        head = tk.Frame(self, bg=HEADER)
        head.pack(fill="x")
        tk.Label(head, text="ПРАКТИЧНА РОБОТА №14", bg=HEADER, fg="white", font=("Segoe UI", 18, "bold")).pack(
            anchor="w", padx=26, pady=(12, 0))
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 6), background=PANEL, foreground=DARK, font=UI)
        style.map("TNotebook.Tab", background=[("selected", GREEN)], foreground=[("selected", "white")])
        style.configure("Treeview", rowheight=24, font=UI)
        style.configure("Treeview.Heading", font=UI_B)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.pages: list[tk.Frame] = [FormPage(self.notebook, self.module), SortFilterPage(self.notebook, self.module),
                                      QueryPage(self.notebook, self.module), CoursePage(self.notebook, self.module, opener)]
        for page in self.pages:
            self.notebook.add(page, text=page.title)  # type: ignore[attr-defined]
        self.notebook.select(self.pages[self.START.get(start, 0)])
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=10, pady=8)
        make_button(bottom, "Вихід", self.close).pack(side="right")

    def show_page(self, key: str) -> None:
        self.notebook.select(self.pages[self.START.get(key, 0)])

    def close(self) -> None:
        self.destroy()
        if self.owns_module:
            self.module.close()


def main() -> None:
    root = tk.Tk()
    root.withdraw()
    win = Lab14App(root)
    win.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
