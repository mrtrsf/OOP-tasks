"""
lab09.py - Лабораторна робота №9: табулювання функції та її похідної.

Інтерфейс як у прототипі: параметри a, b, h; група виведення (Memo / масив /
CSV / похідна); результати в Memo; графік (Chart); статистика; рядок стану.

Python 3.13, тільки стандартна бібліотека (tkinter) - нічого встановлювати не треба.
Запуск:  python lab09.py
"""
from __future__ import annotations

import csv
import math
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox

try:  # чіткий (не розмитий) інтерфейс у Windows
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:  # noqa: BLE001
    pass

# ---------------------------------------------------------------- кольори і шрифти
BG, DARK, GREEN = "#f0f7f2", "#145c3a", "#1a7347"
LIGHT, PANEL, CARD, BORDER = "#dcf7e1", "#e6f2e9", "#f7fbf8", "#b7cdbf"
ORANGE, MUTED = "#e08a00", "#5c7a68"
UI = ("Segoe UI", 10)
UI_B = ("Segoe UI", 10, "bold")
MONO = ("Consolas", 10)

MAX_POINTS = 100_000
HEAD_Y, HEAD_DY = "y=sin(x)+1", "y'=cos(x)"


# ---------------------------------------------------------------- модель
@dataclass(frozen=True)
class Row:
    """Один рядок таблиці: аргумент, значення функції і похідної."""
    x: float
    y: float
    dy: float


class Function:
    """Функція варіанта та її похідна."""
    TITLE = "y = sin(x) + 1"
    D_TITLE = "y' = cos(x)"

    @staticmethod
    def value(x: float) -> float:
        return math.sin(x) + 1

    @staticmethod
    def derivative(x: float) -> float:
        return math.cos(x)


class Tabulator:
    """Табулювання функції на відрізку [a; b] з кроком h."""

    @staticmethod
    def tabulate(a: float, b: float, h: float) -> list[Row]:
        if h <= 0:
            raise ValueError("Крок h має бути більшим за 0.")
        if a > b:
            raise ValueError("Ліва межа a не може бути більшою за праву межу b.")
        n = math.floor((b - a) / h + 1e-9) + 1
        if n > MAX_POINTS:
            raise ValueError(f"Забагато точок ({n}); максимум {MAX_POINTS}. Збільште крок h.")
        xs = (a + i * h for i in range(n))  # x = a + i*h: похибка не накопичується
        return [Row(x, Function.value(x), Function.derivative(x)) for x in xs]


@dataclass(frozen=True)
class Stats:
    count: int
    y_min: float
    x_min: float
    y_max: float
    x_max: float
    inside: int  # скільки значень y задовольняє 0,5 < y < 1

    @staticmethod
    def of(rows: list[Row]) -> Stats:
        lo = min(rows, key=lambda r: r.y)
        hi = max(rows, key=lambda r: r.y)
        inside = sum(1 for r in rows if 0.5 < r.y < 1)
        return Stats(len(rows), lo.y, lo.x, hi.y, hi.x, inside)


def nice_ticks(lo: float, hi: float, target: int) -> list[float]:
    """«Круглі» поділки осі в межах [lo; hi]."""
    raw = (hi - lo) / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if raw <= m * mag)
    first = math.ceil(lo / step - 1e-9)
    last = math.floor(hi / step + 1e-9)
    return [round(k * step, 10) + 0.0 for k in range(first, last + 1)]


# ---------------------------------------------------------------- інтерфейс
class Lab09App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Лабораторна робота №9 - Табулювання функції та її похідної")
        self.geometry("990x690")
        self.minsize(880, 620)
        self.configure(bg=BG)

        self.rows: list[Row] = []  # «масив» значень
        self.var_a = tk.StringVar(value="0")
        self.var_b = tk.StringVar(value="7")
        self.var_h = tk.StringVar(value="0.1")
        self.opt_screen = tk.BooleanVar(value=True)
        self.opt_array = tk.BooleanVar(value=True)
        self.opt_csv = tk.BooleanVar(value=False)
        self.opt_deriv = tk.BooleanVar(value=True)
        self.stats_text = tk.StringVar(value="")
        self.status_text = tk.StringVar(
            value="Готово до роботи. Введіть межі та крок і натисніть «Протабулювати».")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_header()
        self._build_body()
        tk.Label(self, textvariable=self.status_text, bg=LIGHT, fg=DARK, font=UI,
                 anchor="w", padx=14, pady=8).grid(row=2, column=0, sticky="ew")
        self.bind("<Return>", lambda _e: self.on_tabulate())

    # ----- побудова вікна
    def _build_header(self) -> None:
        head = tk.Frame(self, bg=DARK)
        head.grid(row=0, column=0, sticky="ew")
        tk.Label(head, text="ЛАБОРАТОРНА РОБОТА №9", bg=DARK, fg="#a5d6b5",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=18, pady=(10, 0))
        tk.Label(head, text="Табулювання функції та її похідної", bg=DARK, fg="white",
                 font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=18)
        tk.Label(head, text=f"{Function.TITLE}          {Function.D_TITLE}", bg=DARK,
                 fg="white", font=UI).pack(anchor="w", padx=18, pady=(2, 12))

    @staticmethod
    def _section(parent: tk.Misc, text: str) -> tk.Label:
        return tk.Label(parent, text=text, bg=BG, fg=DARK, font=UI_B, anchor="w")

    @staticmethod
    def _card(parent: tk.Misc) -> tk.Frame:
        return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)

    def _build_body(self) -> None:
        body = tk.Frame(self, bg=BG)
        body.grid(row=1, column=0, sticky="nsew", padx=12, pady=10)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # --- ліва колонка: параметри, виведення, кнопки, статистика
        left = tk.Frame(body, bg=BG)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        left.columnconfigure(0, minsize=244)

        self._section(left, "Параметри табулювання").grid(row=0, column=0, sticky="w")
        params = self._card(left)
        params.grid(row=1, column=0, sticky="ew", pady=(2, 10))
        for i, (label, var) in enumerate((("Ліва межа a", self.var_a),
                                          ("Права межа b", self.var_b),
                                          ("Крок h", self.var_h))):
            tk.Label(params, text=label, bg=CARD, fg=DARK, font=UI).grid(
                row=i, column=0, sticky="w", padx=(14, 6), pady=8)
            tk.Entry(params, textvariable=var, width=14, relief="solid", bd=1,
                     font=UI).grid(row=i, column=1, padx=(0, 12))
        tk.Label(params, text="Аргумент x задається в радіанах.", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9)).grid(row=3, column=0, columnspan=2, sticky="w",
                                            padx=14, pady=(0, 10))

        self._section(left, "Виведення (GroupBox / CheckBox)").grid(row=2, column=0, sticky="w")
        group = self._card(left)
        group.grid(row=3, column=0, sticky="ew", pady=(2, 10))
        options = (("На екран (Memo)", self.opt_screen, None),
                   ("У масив", self.opt_array, None),
                   ("У файл CSV", self.opt_csv, None),
                   ("Похідна", self.opt_deriv, self.draw_chart))
        for text, var, cmd in options:
            tk.Checkbutton(group, text=text, variable=var, command=cmd, bg=CARD,
                           activebackground=CARD, fg=DARK, font=UI, anchor="w"
                           ).pack(fill="x", padx=12, pady=4)

        tk.Button(left, text="Протабулювати", command=self.on_tabulate, bg=GREEN, fg="white",
                  activebackground=DARK, activeforeground="white", relief="flat",
                  font=UI_B, pady=9, cursor="hand2").grid(row=4, column=0, sticky="ew")
        tk.Button(left, text="Нарисувати графік", command=self.on_chart, bg=LIGHT, fg=DARK,
                  activebackground="#c9eed0", relief="flat", font=UI, pady=9,
                  highlightbackground=BORDER, highlightthickness=1, cursor="hand2"
                  ).grid(row=5, column=0, sticky="ew", pady=(8, 10))
        tk.Label(left, textvariable=self.stats_text, bg=PANEL, fg=DARK, font=UI,
                 justify="left", anchor="nw", padx=12, pady=10, wraplength=230
                 ).grid(row=6, column=0, sticky="ew")

        # --- права колонка: Memo і Chart
        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=2)
        right.rowconfigure(3, weight=3)

        self._section(right, "Результати табулювання (Memo)").grid(row=0, column=0, sticky="w")
        memo_box = tk.Frame(right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        memo_box.grid(row=1, column=0, sticky="nsew", pady=(2, 10))
        memo_box.columnconfigure(0, weight=1)
        memo_box.rowconfigure(0, weight=1)
        self.memo = tk.Text(memo_box, font=MONO, wrap="none", height=8, bg="white",
                            relief="flat", padx=10, pady=8, state="disabled")
        self.memo.grid(row=0, column=0, sticky="nsew")
        sy = tk.Scrollbar(memo_box, orient="vertical", command=self.memo.yview)
        sx = tk.Scrollbar(memo_box, orient="horizontal", command=self.memo.xview)
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        self.memo.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)

        self._section(right, "Графік функції (Chart)").grid(row=2, column=0, sticky="w")
        self.chart = tk.Canvas(right, bg="white", highlightthickness=0, height=260)
        self.chart.grid(row=3, column=0, sticky="nsew", pady=(2, 0))
        self.chart.bind("<Configure>", lambda _e: self.draw_chart())

    # ----- допоміжне
    @staticmethod
    def _number(var: tk.StringVar, name: str) -> float:
        text = var.get().strip().replace(",", ".")
        try:
            value = float(text)
        except ValueError:
            raise ValueError(f"У полі «{name}» потрібно ввести число.") from None
        if not math.isfinite(value):
            raise ValueError(f"У полі «{name}» потрібно ввести скінченне число.")
        return value

    def _set_memo(self, text: str) -> None:
        self.memo.configure(state="normal")
        self.memo.delete("1.0", "end")
        self.memo.insert("1.0", text)
        self.memo.configure(state="disabled")

    # ----- дії
    def on_tabulate(self) -> None:
        try:
            a = self._number(self.var_a, "Ліва межа a")
            b = self._number(self.var_b, "Права межа b")
            h = self._number(self.var_h, "Крок h")
            rows = Tabulator.tabulate(a, b, h)
        except ValueError as exc:
            messagebox.showerror("Помилка введення", str(exc), parent=self)
            return

        deriv = self.opt_deriv.get()
        notes: list[str] = []

        if self.opt_screen.get():
            self._set_memo(self._format_table(rows, deriv))
        else:
            self._set_memo("")

        if self.opt_array.get():
            self.rows = rows
            s = Stats.of(rows)
            self.stats_text.set(
                f"Кількість точок: {s.count}\n"
                f"Мінімум: {s.y_min:.6f} при x={s.x_min:.4f}\n"
                f"Максимум: {s.y_max:.6f} при x={s.x_max:.4f}\n"
                f"Кількість 0,5 < y < 1: {s.inside}")
            notes.append(f"Обчислено {s.count} значень; мінімум {s.y_min:.4f}; "
                         f"максимум {s.y_max:.4f}.")
        else:
            self.rows = []
            self.stats_text.set("Статистика і графік недоступні:\nувімкніть «У масив».")
            notes.append(f"Обчислено {len(rows)} значень (масив не збережено).")

        if self.opt_csv.get():
            notes.append(self._save_csv(rows, deriv))
        self.status_text.set(" ".join(notes))
        self.draw_chart()

    def on_chart(self) -> None:
        if not self.rows:
            self.on_tabulate()
        self.draw_chart()

    @staticmethod
    def _format_table(rows: list[Row], deriv: bool) -> str:
        head = f"{'x':>10}{HEAD_Y:>16}" + (f"{HEAD_DY:>16}" if deriv else "")
        lines = [f"Табулювання функції {Function.TITLE}", head, "─" * len(head)]
        for r in rows:
            lines.append(f"{r.x:10.4f}{r.y:16.6f}" + (f"{r.dy:16.6f}" if deriv else ""))
        return "\n".join(lines)

    def _save_csv(self, rows: list[Row], deriv: bool) -> str:
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv", initialfile="tabulation.csv",
            filetypes=[("CSV", "*.csv"), ("Усі файли", "*.*")])
        if not path:
            return "CSV не збережено."
        try:
            # роздільник «;» і десяткова кома - щоб файл правильно відкрився в українському Excel
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["x", "y"] + (["y'"] if deriv else []))
                for r in rows:
                    cells = [f"{r.x:.4f}", f"{r.y:.6f}"] + ([f"{r.dy:.6f}"] if deriv else [])
                    w.writerow([c.replace(".", ",") for c in cells])
        except OSError as exc:
            messagebox.showerror("Помилка запису файлу", str(exc), parent=self)
            return "CSV не збережено (помилка запису)."
        return f"CSV збережено: {path}"

    # ----- графік на Canvas
    def draw_chart(self) -> None:
        c = self.chart
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 220 or h < 160:
            return
        if not self.rows:
            c.create_text(w / 2, h / 2, fill=MUTED, font=UI,
                          text="Немає даних: натисніть «Протабулювати» (з опцією «У масив»)")
            return

        series = [(Function.TITLE, [r.y for r in self.rows], GREEN, None)]
        if self.opt_deriv.get():
            series.append((Function.D_TITLE, [r.dy for r in self.rows], ORANGE, (7, 4)))
        xs = [r.x for r in self.rows]
        x0, x1 = min(xs), max(xs)
        if x1 == x0:
            x0, x1 = x0 - 1, x1 + 1
        allv = [v for _n, vals, _c, _d in series for v in vals]
        y0, y1 = min(allv), max(allv)
        if y1 == y0:
            y0, y1 = y0 - 1, y1 + 1
        pad = (y1 - y0) * 0.06
        y0, y1 = y0 - pad, y1 + pad

        left, right, top, bottom = 64, 24, 40, 52
        pw, ph = w - left - right, h - top - bottom
        px = lambda x: left + (x - x0) / (x1 - x0) * pw  # noqa: E731
        py = lambda y: top + (y1 - y) / (y1 - y0) * ph  # noqa: E731

        for t in nice_ticks(x0, x1, 8):
            X = px(t)
            c.create_line(X, top, X, top + ph, fill="#e3e8e5", dash=(3, 3))
            c.create_line(X, top + ph, X, top + ph + 5, fill="#444")
            c.create_text(X, top + ph + 16, text=f"{t:g}", font=("Segoe UI", 9), fill="#333")
        for t in nice_ticks(y0, y1, 6):
            Y = py(t)
            c.create_line(left, Y, left + pw, Y, fill="#e3e8e5", dash=(3, 3))
            c.create_line(left - 5, Y, left, Y, fill="#444")
            c.create_text(left - 10, Y, text=f"{t:g}", anchor="e", font=("Segoe UI", 9), fill="#333")
        c.create_line(left, top, left, top + ph, fill="#444", width=1.5)
        c.create_line(left, top + ph, left + pw, top + ph, fill="#444", width=1.5)

        for _name, vals, color, dash in series:
            if len(xs) == 1:
                c.create_oval(px(xs[0]) - 3, py(vals[0]) - 3, px(xs[0]) + 3, py(vals[0]) + 3,
                              fill=color, outline=color)
                continue
            coords: list[float] = []
            for x, v in zip(xs, vals):
                coords += [px(x), py(v)]
            c.create_line(*coords, fill=color, width=2.2, dash=dash)

        c.create_text(w / 2, 18, text="Графік функції на заданому відрізку", fill=GREEN,
                      font=("Segoe UI", 12))
        c.create_text(left + pw / 2, h - 12, text="x (радіани)", font=UI, fill="#333")
        c.create_text(16, top + ph / 2, text="y", angle=90, font=UI, fill="#333")

        # легенда в лівому нижньому куті області графіка
        lw, lh = 150, 12 + 20 * len(series)
        lx, ly = left + 12, top + ph - lh - 10
        c.create_rectangle(lx, ly, lx + lw, ly + lh, fill="white", outline="#cccccc")
        for i, (name, _v, color, dash) in enumerate(series):
            yy = ly + 16 + i * 20
            c.create_line(lx + 8, yy, lx + 36, yy, fill=color, width=2.2, dash=dash)
            c.create_text(lx + 44, yy, text=name, anchor="w", font=("Segoe UI", 9), fill="#222")


def main() -> None:
    Lab09App().mainloop()


if __name__ == "__main__":
    main()
