"""
app.py - «Інформаційна система вивчення програмування із використанням ООП».
Практична робота №14: усе разом.

Головне вікно об'єднує в одну програму всі практичні:
    8  - віконний інтерфейс (анкета, обмін валют, милі)       lab08.py + currency.py
    9  - табулювання функції та її похідної                    lab09.py
    10 - інтерпретатор математичних виразів                   lab10.py
    12 - основні функції базової графіки                       lab06.py (+ lab06_core.py)
    13 - розробка додатка управління БД                       lab13.py (+ lab13_core.py)
    14 - доступ до БД: сортування, фільтри, пошук, запити     lab14.py (+ lab14_core.py)

Усі модулі - нащадки абстрактного класу AppModule (поліморфізм): кожен створює своє вікно методом
create_window(). Єдина база даних (lab13.db) містить таблиці практичної №13 і навчальної системи
(користувачі, уроки, прогрес, відгуки). Якщо якогось файлу немає поруч - картка модуля вимкнена.

Python 3.13, тільки стандартна бібліотека. Запуск:  python app.py
"""
from __future__ import annotations

import importlib
import tkinter as tk
from abc import ABC, abstractmethod
from tkinter import messagebox, ttk
from typing import Any

try:  # чіткий (не розмитий) інтерфейс у Windows
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:  # noqa: BLE001
    pass

from lab13 import BG, BORDER, CARD, DARK, GREEN, HEADER, MUTED, PANEL, UI, UI_B, UI_S, make_button
from lab14_core import DataModule14


def import_class(module: str, name: str) -> Any | None:
    """Клас із модуля або None, якщо файлу немає (тоді картка модуля вимкнена)."""
    try:
        return getattr(importlib.import_module(module), name)
    except (ImportError, AttributeError):
        return None


class AppModule(ABC):
    """Модуль програми: картка у головному вікні й одне вікно (повторне натискання піднімає його)."""

    key = ""
    title = ""
    description = ""
    window_class: Any | None = None

    def __init__(self, app: MainApp) -> None:
        self.app = app
        self._window: tk.Toplevel | None = None

    def available(self) -> bool:
        return self.window_class is not None

    @abstractmethod
    def create_window(self) -> tk.Toplevel:
        """Створити вікно модуля."""

    def show(self) -> bool:
        if not self.available():
            return False
        if self._window is not None and self._window.winfo_exists():
            self._window.deiconify()
            self._window.lift()
            return True
        self._window = self.create_window()
        return True


class CourseModule(AppModule):
    key, title = "course", "Навчальна система (курс)"
    description = "Уроки й прогрес з бази даних, відгуки; з уроку відкривається відповідна практична."
    window_class = import_class("lab14", "Lab14App")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app, self.app.data, opener=self.app.open_module, start="course")


class Lab14Module(AppModule):
    key, title = "lab14", "Практична №14 - Доступ до БД"
    description = "Керування записами, сортування, фільтри, пошук (Locate, Lookup), запити SQL."
    window_class = import_class("lab14", "Lab14App")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app, self.app.data, opener=self.app.open_module, start="form")


class Lab13Module(AppModule):
    key, title = "lab13", "Практична №13 - Управління БД"
    description = "Таблиця студентів із фотографією; база «Прокат касет» із полями підстановки."
    window_class = import_class("lab13", "Lab13App")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app, self.app.data)  # спільний DataModule: дані синхронні з практичною №14


class Lab06Module(AppModule):
    key, title = "lab06", "Практична №12 - Базова графіка"
    description = "Піксель і перо, фігури, стилі ліній, синусоїди, мультиплікація, перо й пензель, графіки."
    window_class = import_class("lab06", "Lab06App")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app)


class Lab08Module(AppModule):
    key, title = "lab08", "Практична №8 - Віконний інтерфейс"
    description = "Анкета студента, обмін валюти (довільні валюти, автооновлення курсів), милі й кілометри."
    window_class = import_class("lab08", "Lab08App")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app, self.app.rates)


class Lab09Module(AppModule):
    key, title = "lab09", "Практична №9 - Табулювання"
    description = "Табулювання функції y = sin(x) + 1 та її похідної, масив, CSV, графік."
    window_class = import_class("lab09", "Lab09App")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app)


class Lab10Module(AppModule):
    key, title = "lab10", "Практична №10 - Інтерпретатор виразів"
    description = "Дерево виразу (Telement, Number, Plus, Mult), розширений режим, курси валют як змінні."
    window_class = import_class("lab10", "ExpressionApp")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app, self.app.rates)


class CurrencyModule(AppModule):
    key, title = "currency", "Курси валют"
    description = "Налаштування курсів: ручне введення, нові валюти, автооновлення з джерела."
    window_class = import_class("lab08", "CurrencySettings")

    def create_window(self) -> tk.Toplevel:
        return self.window_class(self.app, self.app.rates)

    def available(self) -> bool:
        return super().available() and self.app.rates is not None


class MainApp(tk.Tk):
    MODULE_CLASSES: tuple[type[AppModule], ...] = (CourseModule, Lab08Module, Lab09Module, Lab10Module,
                                                   Lab06Module, Lab13Module, Lab14Module, CurrencyModule)

    def __init__(self) -> None:
        super().__init__()
        self.title("Інформаційна система вивчення програмування (ООП)")
        self.geometry("1060x720")
        self.minsize(960, 640)
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        rate_book = import_class("currency", "RateBook")
        self.rates = rate_book() if rate_book else None
        self.data = DataModule14()
        self.data.open_all()
        self.modules: list[AppModule] = [cls(self) for cls in self.MODULE_CLASSES]
        self._build()
        self.data.lessons.subscribe(lambda kind: self.refresh_progress() if kind == "data" else None)
        self.refresh_progress()
        if self.rates is not None and self.rates.auto_update:  # автооновлення курсів під час запуску
            update = import_class("lab08", "update_rates_async")
            if update:
                self.after(800, lambda: update(self, self.rates, True))

    def _build(self) -> None:
        head = tk.Frame(self, bg=HEADER)
        head.pack(fill="x")
        tk.Label(head, text="Інформаційна система вивчення програмування", bg=HEADER, fg="white",
                 font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=26, pady=(14, 0))
        strip = tk.Frame(self, bg=BG)
        strip.pack(fill="x", padx=26, pady=(12, 4))
        self.progress_label = tk.Label(strip, bg=BG, fg=DARK, font=UI_B)
        self.progress_label.pack(side="left")
        self.bar = ttk.Progressbar(strip, orient="horizontal", mode="determinate", length=260)
        self.bar.pack(side="left", padx=12)

        grid = tk.Frame(self, bg=BG)
        grid.pack(fill="both", expand=True, padx=20, pady=6)
        for column in (0, 1):
            grid.columnconfigure(column, weight=1, uniform="cards")
        self.buttons: dict[str, tk.Button] = {}
        for i, module in enumerate(self.modules):
            card = tk.Frame(grid, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
            tk.Label(card, text=module.title, bg=CARD, fg=DARK, font=("Segoe UI", 12, "bold"), anchor="w").pack(
                fill="x", padx=14, pady=(10, 2))
            tk.Label(card, text=module.description, bg=CARD, fg=MUTED, font=UI_S, anchor="w", justify="left",
                     wraplength=420).pack(fill="x", padx=14)
            button = make_button(card, "Відкрити", lambda m=module: self.open_module(m.key), primary=True, small=True)
            button.pack(anchor="w", padx=14, pady=10)
            if not module.available():
                button.configure(state="disabled", text="Файл модуля не знайдено")
            self.buttons[module.key] = button

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=20, pady=10)
        tk.Label(bottom, text="База даних: lab13.db (спільна для практичних №13 і №14)", bg=BG, fg=MUTED, font=UI_S).pack(side="left")
        make_button(bottom, "Вихід", self.quit_app).pack(side="right")
        make_button(bottom, "Про програму", self.about).pack(side="right", padx=8)

        menu = tk.Menu(self)
        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="Вихід", command=self.quit_app)
        menu.add_cascade(label="Файл", menu=file_menu)
        modules_menu = tk.Menu(menu, tearoff=0)
        for module in self.modules:
            modules_menu.add_command(label=module.title, command=lambda m=module: self.open_module(m.key),
                                     state="normal" if module.available() else "disabled")
        menu.add_cascade(label="Модулі", menu=modules_menu)
        help_menu = tk.Menu(menu, tearoff=0)
        help_menu.add_command(label="Про програму", command=self.about)
        menu.add_cascade(label="Довідка", menu=help_menu)
        self.configure(menu=menu)

    def open_module(self, key: str) -> bool:
        """Відкрити модуль за ключем; повертає False, якщо його файлу немає."""
        module = next((m for m in self.modules if m.key == key), None)
        return bool(module and module.show())

    def refresh_progress(self) -> None:
        done, total = self.data.progress()
        self.progress_label.configure(text=f"Прогрес курсу: {done} з {total} уроків")
        self.bar.configure(maximum=max(total, 1), value=done)

    def about(self) -> None:
        messagebox.showinfo(
            "Про програму",
            "Інформаційна система вивчення програмування (ООП).\n\n"
            "Практичні роботи об’єднано в одну програму: кожен модуль - нащадок AppModule, "
            "дані зберігаються в єдиній базі lab13.db (SQLite).\n\n"
            "Курс: уроки, прогрес і відгуки з бази даних; з уроку відкривається відповідна практична.", parent=self)

    def quit_app(self) -> None:
        self.destroy()
        self.data.close()


def main() -> None:
    MainApp().mainloop()


if __name__ == "__main__":
    main()
