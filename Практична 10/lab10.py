"""Практична робота №10. Інтерпретатор математичних виразів (розширена версія).

Python 3.13, лише стандартна бібліотека (tkinter). Дерево виразу побудовано засобами ООП:

    Telement (абстрактний)
    ├── Number, Variable, Negate, Func
    └── BinaryOp (абстрактний) ── Plus, Mult, Minus, Divide, Power

ЗВИЧАЙНИЙ РЕЖИМ - як за умовою роботи: числа, змінні x та y, операції + та *, дужки.
РОЗШИРЕНИЙ РЕЖИМ (прапорець у вікні): ще - / ^, унарний мінус, sin cos sqrt abs ln,
константи pi та e і, якщо вікно відкрито з програми, - курси валют (продаж, грн) як змінні.

Також: малюнок дерева виразу, позначка місця помилки в журналі, збереження журналу.

Окремий запуск:  python lab10.py        Перевірка без вікна:  python lab10.py --self-test
"""

from __future__ import annotations

import math
import re
import sys
import tkinter as tk
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from tkinter import filedialog, messagebox, ttk


class ExpressionError(ValueError):
    """Помилка синтаксису або обчислення математичного виразу."""

    def __init__(self, message: str, position: int | None = None) -> None:
        super().__init__(message)
        self.position = position  # номер символу (з 0), де помилка
        self.source = ""          # вираз, у якому вона сталася


# ---------------------------------------------------------------------
# Ієрархія елементів дерева виразу
# ---------------------------------------------------------------------

class Telement(ABC):
    """Базовий абстрактний клас - вершина дерева математичного виразу."""

    @abstractmethod
    def rezult(self, variables: Mapping[str, float] | None = None) -> float:
        """Обчислити значення піддерева."""

    @abstractmethod
    def title(self) -> str:
        """Довгий підпис вершини для текстового виведення дерева."""

    @abstractmethod
    def label(self) -> str:
        """Короткий підпис вершини для малюнка."""

    def children(self) -> tuple[Telement, ...]:
        return ()

    def is_leaf(self) -> bool:
        return not self.children()

    def describe(self, level: int = 0) -> str:
        """Текстове подання дерева (поліморфізм: кожен клас сам каже, хто він і хто його нащадки)."""
        lines = ["  " * level + self.title()]
        lines += [child.describe(level + 1) for child in self.children()]
        return "\n".join(lines)


class Number(Telement):
    """Лист дерева: числова константа."""

    def __init__(self, value: float) -> None:
        self.value = float(value)

    def rezult(self, variables: Mapping[str, float] | None = None) -> float:
        return self.value

    def title(self) -> str:
        return f"Number({self.value:g})"

    def label(self) -> str:
        return f"{self.value:g}"


class Variable(Telement):
    """Лист дерева: змінна (x, y або, в розширеному режимі, код валюти)."""

    def __init__(self, name: str) -> None:
        self.name = name

    def rezult(self, variables: Mapping[str, float] | None = None) -> float:
        variables = variables or {}
        if self.name not in variables:
            raise ExpressionError(f"Не задано значення змінної '{self.name}'.")
        return float(variables[self.name])

    def title(self) -> str:
        return f"Variable({self.name})"

    def label(self) -> str:
        return self.name


class BinaryOp(Telement):
    """Абстрактна бінарна операція: два нащадки і правило apply()."""

    symbol = "?"
    name = "BinaryOp"

    def __init__(self, left: Telement, right: Telement) -> None:
        self.left = left
        self.right = right

    @abstractmethod
    def apply(self, a: float, b: float) -> float:
        """Застосувати операцію до двох чисел."""

    def rezult(self, variables: Mapping[str, float] | None = None) -> float:
        return self.apply(self.left.rezult(variables), self.right.rezult(variables))

    def title(self) -> str:
        return f"{self.name} ({self.symbol})"

    def label(self) -> str:
        return self.symbol

    def children(self) -> tuple[Telement, ...]:
        return (self.left, self.right)


class Plus(BinaryOp):
    symbol, name = "+", "Plus"

    def apply(self, a: float, b: float) -> float:
        return a + b


class Mult(BinaryOp):
    symbol, name = "*", "Mult"

    def apply(self, a: float, b: float) -> float:
        return a * b


class Minus(BinaryOp):
    symbol, name = "-", "Minus"

    def apply(self, a: float, b: float) -> float:
        return a - b


class Divide(BinaryOp):
    symbol, name = "/", "Divide"

    def apply(self, a: float, b: float) -> float:
        if b == 0:
            raise ExpressionError("Ділення на нуль.")
        return a / b


class Power(BinaryOp):
    symbol, name = "^", "Power"

    def apply(self, a: float, b: float) -> float:
        try:
            return math.pow(a, b)
        except (ValueError, OverflowError) as exc:
            raise ExpressionError("Піднесення до степеня неможливе для цих значень.") from exc


class Negate(Telement):
    """Унарний мінус."""

    def __init__(self, operand: Telement) -> None:
        self.operand = operand

    def rezult(self, variables: Mapping[str, float] | None = None) -> float:
        return -self.operand.rezult(variables)

    def title(self) -> str:
        return "Negate (-)"

    def label(self) -> str:
        return "neg"

    def children(self) -> tuple[Telement, ...]:
        return (self.operand,)


class Func(Telement):
    """Функція одного аргументу: sin, cos, sqrt, abs, ln."""

    FUNCS = {"sin": math.sin, "cos": math.cos, "sqrt": math.sqrt, "abs": abs, "ln": math.log}

    def __init__(self, name: str, argument: Telement) -> None:
        self.name = name
        self.argument = argument

    def rezult(self, variables: Mapping[str, float] | None = None) -> float:
        value = self.argument.rezult(variables)
        try:
            return float(self.FUNCS[self.name](value))
        except (ValueError, OverflowError) as exc:
            raise ExpressionError(f"Аргумент {value:g} поза областю визначення функції {self.name}.") from exc

    def title(self) -> str:
        return f"Func ({self.name})"

    def label(self) -> str:
        return self.name

    def children(self) -> tuple[Telement, ...]:
        return (self.argument,)


CONSTANTS = {"pi": math.pi, "e": math.e}


# ---------------------------------------------------------------------
# Рекурсивний аналізатор.
# вираз  := доданок { (+ | -) доданок }        (« - » лише в розширеному режимі)
# доданок := унарний { (* | /) унарний }       (« / » лише в розширеному режимі)
# унарний := (- | +) унарний | степінь         (унарні знаки лише в розширеному режимі)
# степінь := атом [ ^ унарний ]                (« ^ » лише в розширеному режимі)
# атом    := число | змінна | функція ( вираз ) | ( вираз )
# ---------------------------------------------------------------------

TOKEN_PATTERN = re.compile(
    r"\s*(?:(?P<number>\d+(?:\.\d*)?|\.\d+)|"
    r"(?P<name>[A-Za-z_][A-Za-z_0-9]*)|"
    r"(?P<operator>[-+*/^()])|(?P<invalid>.))"
)


class ExpressionParser:
    """Перетворює рядок на дерево об'єктів класів Telement."""

    def __init__(self, expression: str, extended: bool = False,
                 names: Sequence[str] = ("x", "y")) -> None:
        self.expression = (expression or "").replace(",", ".")
        self.extended = extended
        self.names = set(names)
        if not self.expression.strip():
            raise ExpressionError("Вираз не може бути порожнім.", 0)
        self.tokens = self._tokenize()
        self.position = 0

    def _tokenize(self) -> list[tuple[str, str, int]]:
        text = self.expression
        end = len(text.rstrip())
        tokens: list[tuple[str, str, int]] = []
        pos = 0
        while pos < end:
            match = TOKEN_PATTERN.match(text, pos)
            if not match:
                raise ExpressionError(f"Не вдалося прочитати символ у позиції {pos + 1}.", pos)
            pos = match.end()
            kind = match.lastgroup or ""
            value = match.group(kind)
            start = match.start(kind)
            if kind == "invalid":
                hint = (" Схоже, це кирилична літера - введіть латинську." if value in "хХуУ" else "")
                allowed = ("числа, x, y, + - * / ^, функції, дужки" if self.extended
                           else "числа, x, y, +, *, дужки")
                raise ExpressionError(f"Недопустимий символ '{value}'. Дозволено: {allowed}.{hint}", start)
            if kind in ("number", "name"):
                tokens.append((kind.upper(), value, start))
                continue
            if value in "-/^" and not self.extended:
                raise ExpressionError(
                    f"Оператор '{value}' недоступний у звичайному режимі (дозволені + та *). "
                    "Увімкніть розширений режим.", start)
            tokens.append((value, value, start))
        return tokens

    # ----- допоміжні методи розбору
    def _peek(self) -> tuple[str, str, int] | None:
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def _accept(self, kind: str) -> bool:
        token = self._peek()
        if token is not None and token[0] == kind:
            self.position += 1
            return True
        return False

    def _end_pos(self) -> int:
        return len(self.expression.rstrip())

    # ----- граматика
    def parse(self) -> Telement:
        tree = self._expression()
        token = self._peek()
        if token is not None:
            raise ExpressionError(f"Неочікуваний фрагмент '{token[1]}' у виразі.", token[2])
        return tree

    def _expression(self) -> Telement:
        node = self._term()
        while True:
            if self._accept("+"):
                node = Plus(node, self._term())
            elif self.extended and self._accept("-"):
                node = Minus(node, self._term())
            else:
                return node

    def _term(self) -> Telement:
        node = self._unary()
        while True:
            if self._accept("*"):
                node = Mult(node, self._unary())
            elif self.extended and self._accept("/"):
                node = Divide(node, self._unary())
            else:
                return node

    def _unary(self) -> Telement:
        if self.extended:
            if self._accept("-"):
                return Negate(self._unary())
            if self._accept("+"):
                return self._unary()
        return self._power()

    def _power(self) -> Telement:
        base = self._atom()
        if self.extended and self._accept("^"):
            return Power(base, self._unary())  # правоасоціативно: 2^3^2 = 2^(3^2)
        return base

    def _atom(self) -> Telement:
        token = self._peek()
        if token is None:
            raise ExpressionError("Не вистачає операнда у виразі.", self._end_pos())
        kind, value, pos = token

        if kind == "NUMBER":
            self.position += 1
            number = float(value)
            if not math.isfinite(number):
                raise ExpressionError("Число має бути скінченним.", pos)
            return Number(number)

        if kind == "NAME":
            self.position += 1
            following = self._peek()
            if self.extended and value in Func.FUNCS and following is not None and following[0] == "(":
                self.position += 1
                argument = self._expression()
                if not self._accept(")"):
                    raise ExpressionError(f"Не закрито дужку після аргументу функції {value}.", self._end_pos())
                return Func(value, argument)
            if self.extended and value in CONSTANTS:
                return Number(CONSTANTS[value])
            if value in self.names:
                return Variable(value)
            raise ExpressionError(f"Невідома змінна '{value}'. Дозволені: {', '.join(sorted(self.names))}.", pos)

        if self._accept("("):
            node = self._expression()
            if not self._accept(")"):
                raise ExpressionError("Не закрито круглу дужку.", self._end_pos())
            return node

        raise ExpressionError(f"Неочікуваний символ '{value}'. Очікується число, змінна або '('.", pos)


def build_tree(expression: str, extended: bool = False, extra_names: Sequence[str] = ()) -> Telement:
    """Зручна функція побудови дерева математичного виразу."""
    try:
        return ExpressionParser(expression, extended, ("x", "y", *extra_names)).parse()
    except ExpressionError as exc:
        exc.source = expression
        raise


def evaluate_constant_expression(expression: str, extended: bool = False,
                                 variables: Mapping[str, float] | None = None) -> tuple[float, Telement]:
    """Обчислює вираз, у якому немає x та y (допускаються лише додаткові змінні, наприклад валюти)."""
    variables = dict(variables or {})
    tree = build_tree(expression, extended, tuple(variables))
    value = tree.rezult(variables)
    if not math.isfinite(value):
        raise ExpressionError("Результат обчислення не є скінченним числом.")
    return value, tree


def format_number(value: float, decimals: int) -> str:
    return f"{value:.{decimals}f}"


def layout_tree(root: Telement) -> tuple[list[tuple[Telement, float, int]], list[tuple[int, int]], int]:
    """Координати вершин для малюнка: листки - по порядку, батьки - над серединою нащадків."""
    nodes: list[list] = []
    edges: list[tuple[int, int]] = []
    counter = [0]

    def walk(node: Telement, depth: int) -> tuple[int, float]:
        index = len(nodes)
        nodes.append([node, 0.0, depth])
        kids = node.children()
        if not kids:
            x = float(counter[0])
            counter[0] += 1
        else:
            xs = []
            for kid in kids:
                kid_index, kid_x = walk(kid, depth + 1)
                edges.append((index, kid_index))
                xs.append(kid_x)
            x = sum(xs) / len(xs)
        nodes[index][1] = x
        return index, x

    walk(root, 0)
    return [(n, x, d) for n, x, d in nodes], edges, counter[0]


# ---------------------------------------------------------------------
# Графічний інтерфейс
# ---------------------------------------------------------------------

class ExpressionApp(tk.Toplevel):
    """Вікно інтерпретатора математичних виразів.

    master - головне вікно програми (або приховане корінне вікно при окремому запуску);
    rates  - необов'язковий довідник курсів валют (RateBook із currency.py).
    """

    GREEN = "#166534"
    GREEN_DARK = "#14532d"
    BG = "#f4faf5"
    TEXT = "#183226"

    def __init__(self, master: tk.Misc | None = None, rates: object | None = None) -> None:
        super().__init__(master)
        self.rates = rates
        self.title("Практична №10 - Інтерпретатор математичних виразів")
        self.geometry("1200x860")
        self.minsize(1050, 740)
        self.configure(bg=self.BG)

        self.x_expression = tk.StringVar(value="2+3")
        self.fx_expression = tk.StringVar(value="x*x+2*x+3")
        self.xy_x_value = tk.StringVar(value="2")
        self.xy_y_value = tk.StringVar(value="3")
        self.fxy_expression = tk.StringVar(value="x*y+x+y")
        self.precision = tk.StringVar(value="2")
        self.extended = tk.BooleanVar(value=False)
        self.mode_hint = tk.StringVar()
        self._tree: Telement | None = None

        self._configure_styles()
        self._build_interface()
        self._mode_changed()
        self._write_log("Готово до роботи. Звичайний режим: числа, x, y, + та *, дужки. "
                        "Для - / ^ та функцій увімкніть розширений режим.")

    # ----- вигляд
    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=self.BG)
        style.configure("TLabel", background=self.BG, foreground=self.TEXT, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=self.GREEN, foreground="white", font=("Segoe UI", 18, "bold"))
        style.configure("Sub.TLabel", background=self.GREEN, foreground="#e8f5e9", font=("Segoe UI", 9))
        style.configure("Section.TLabelframe", background="white", bordercolor="#bbd8c1", relief="solid")
        style.configure("Section.TLabelframe.Label", background="white", foreground=self.GREEN_DARK,
                        font=("Segoe UI", 11, "bold"))
        style.configure("TEntry", padding=6, fieldbackground="white")
        style.configure("TCombobox", padding=5)
        style.configure("TCheckbutton", background="white", foreground=self.TEXT, font=("Segoe UI", 10, "bold"))
        style.configure("Green.TButton", background=self.GREEN, foreground="white",
                        font=("Segoe UI", 10, "bold"), padding=(12, 7))
        style.map("Green.TButton", background=[("active", self.GREEN_DARK), ("pressed", self.GREEN_DARK)])
        style.configure("Secondary.TButton", background="#e6f4e9", foreground=self.GREEN_DARK,
                        padding=(10, 7), font=("Segoe UI", 10))
        style.map("Secondary.TButton", background=[("active", "#c9ebd1")])

    def _build_interface(self) -> None:
        header = tk.Frame(self, bg=self.GREEN, padx=20, pady=16)
        header.pack(fill="x")
        ttk.Label(header, text="Інтерпретатор математичних виразів", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Дерево виразу • власні класи • наслідування • поліморфізм",
                  style="Sub.TLabel").pack(anchor="w", pady=(4, 0))

        footer = tk.Frame(self, bg=self.BG, padx=16, pady=9)
        footer.pack(side="bottom", fill="x")
        tk.Label(footer, textvariable=self.mode_hint, bg=self.BG, fg="#486653", font=("Segoe UI", 9),
                 anchor="w", justify="left", wraplength=760).pack(side="left")
        ttk.Button(footer, text="Вихід", style="Green.TButton", command=self.destroy).pack(side="right")
        ttk.Button(footer, text="Очистити", style="Secondary.TButton",
                   command=self.clear_results).pack(side="right", padx=7)
        ttk.Button(footer, text="Зберегти журнал…", style="Secondary.TButton",
                   command=self.save_log).pack(side="right")

        body = ttk.Frame(self, padding=(16, 12, 16, 4))
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="n", padx=(0, 12))
        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=3)
        right.rowconfigure(1, weight=2)

        # --- режим
        mode = ttk.LabelFrame(left, text="Режим", style="Section.TLabelframe", padding=10)
        mode.pack(fill="x", pady=(0, 10))
        ttk.Checkbutton(mode, text="Розширений режим", variable=self.extended,
                        command=self._mode_changed).pack(anchor="w")
        ttk.Label(mode, text="−  /  ^,  унарний мінус,  sin cos sqrt abs ln,  pi, e,  курси валют",
                  wraplength=440).pack(anchor="w", pady=(4, 0))

        # --- основне завдання
        main = ttk.LabelFrame(left, text="Основне завдання - обчислення f(x)", style="Section.TLabelframe", padding=12)
        main.pack(fill="x", pady=(0, 10))
        main.columnconfigure(1, weight=1)
        ttk.Label(main, text="Вираз для x (без змінних):").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        ttk.Entry(main, textvariable=self.x_expression, width=26).grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(main, text="Функція f(x):").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=5)
        ttk.Entry(main, textvariable=self.fx_expression, width=26).grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Label(main, text="Точність:").grid(row=0, column=2, sticky="e", padx=(12, 5))
        self.precision_box = ttk.Combobox(main, textvariable=self.precision, values=[str(i) for i in range(9)],
                                          width=4, state="readonly")
        self.precision_box.grid(row=0, column=3, sticky="w")
        ttk.Label(main, text="знаків після коми").grid(row=1, column=2, columnspan=2, sticky="w", padx=(12, 0))
        self.precision_box.bind("<<ComboboxSelected>>", self._precision_changed)
        ttk.Button(main, text="Обчислити f(x)", style="Green.TButton",
                   command=self.calculate_fx).grid(row=2, column=1, sticky="w", pady=(8, 5))
        row = ttk.Frame(main)
        row.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(7, 0))
        self.x_result_label = ttk.Label(row, text="x = —", font=("Segoe UI", 10, "bold"))
        self.x_result_label.pack(side="left", padx=(0, 26))
        self.fx_result_label = ttk.Label(row, text="f(x) = —", font=("Segoe UI", 10, "bold"))
        self.fx_result_label.pack(side="left")

        # --- вправа 2
        two = ttk.LabelFrame(left, text="Вправа 2 - функція двох змінних f(x, y)",
                             style="Section.TLabelframe", padding=12)
        two.pack(fill="x", pady=(0, 10))
        two.columnconfigure(3, weight=1)
        ttk.Label(two, text="Значення x:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=5)
        ttk.Entry(two, textvariable=self.xy_x_value, width=10).grid(row=0, column=1, sticky="w", pady=5)
        ttk.Label(two, text="Значення y:").grid(row=0, column=2, sticky="w", padx=(12, 6), pady=5)
        ttk.Entry(two, textvariable=self.xy_y_value, width=10).grid(row=0, column=3, sticky="w", pady=5)
        ttk.Label(two, text="Функція f(x, y):").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=5)
        ttk.Entry(two, textvariable=self.fxy_expression, width=36).grid(row=1, column=1, columnspan=3,
                                                                          sticky="ew", pady=5)
        ttk.Button(two, text="Обчислити f(x, y)", style="Green.TButton",
                   command=self.calculate_fxy).grid(row=2, column=1, sticky="w", pady=(8, 4))
        self.fxy_result_label = ttk.Label(two, text="f(x, y) = —", font=("Segoe UI", 10, "bold"))
        self.fxy_result_label.grid(row=2, column=2, columnspan=2, sticky="w", padx=12)

        # --- вправа 1
        ex = ttk.LabelFrame(left, text="Вправа 1 - дерево виразу 3*4+2", style="Section.TLabelframe", padding=12)
        ex.pack(fill="x")
        ttk.Label(ex, text="Побудова дерева: p = Plus(m, c), m = Mult(a, b), a = Number(3).",
                  wraplength=440).pack(anchor="w")
        ttk.Button(ex, text="Побудувати та обчислити дерево", style="Secondary.TButton",
                   command=self.calculate_exercise_tree).pack(anchor="w", pady=(8, 6))
        res = ttk.Frame(ex)
        res.pack(fill="x")
        self.p_label = ttk.Label(res, text="p.rezult() = —", font=("Segoe UI", 10, "bold"))
        self.p_label.pack(side="left", padx=(0, 18))
        self.m_label = ttk.Label(res, text="m.rezult() = —", font=("Segoe UI", 10, "bold"))
        self.m_label.pack(side="left", padx=(0, 18))
        self.a_label = ttk.Label(res, text="a.rezult() = —", font=("Segoe UI", 10, "bold"))
        self.a_label.pack(side="left")

        # --- праворуч: малюнок дерева і журнал
        tree_frame = ttk.LabelFrame(right, text="Дерево виразу", style="Section.TLabelframe", padding=6)
        tree_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        self.tree_canvas = tk.Canvas(tree_frame, bg="white", highlightthickness=0, height=260)
        self.tree_canvas.pack(fill="both", expand=True)
        self.tree_canvas.bind("<Configure>", lambda _e: self._redraw_tree())

        log_frame = ttk.LabelFrame(right, text="Хід обчислень і структура дерева",
                                   style="Section.TLabelframe", padding=8)
        log_frame.grid(row=1, column=0, sticky="nsew")
        self.log = tk.Text(log_frame, height=8, wrap="word", font=("Consolas", 10), bg="#fbfffc", fg=self.TEXT,
                           relief="flat", padx=8, pady=8, state="disabled")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True)

    # ----- режим і змінні
    def _opts(self) -> tuple[bool, dict[str, float]]:
        """Чи розширений режим і додаткові змінні (курси валют: продаж, грн за 1 одиницю)."""
        extended = self.extended.get()
        extra: dict[str, float] = {}
        if extended and self.rates is not None:
            try:
                extra = {code: float(self.rates.get(code).sell) for code in self.rates.codes()}  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001 - довідник недоступний: працюємо без валют
                extra = {}
        return extended, extra

    def _mode_changed(self) -> None:
        extended, extra = self._opts()
        if not extended:
            self.mode_hint.set("Звичайний режим: числа, x, y, операції + та *, круглі дужки.")
        else:
            text = "Розширений режим: + - * / ^, унарний мінус, sin cos sqrt abs ln, pi, e."
            if extra:
                text += " Курси валют (продаж, грн) як змінні: " + ", ".join(extra) + "."
            self.mode_hint.set(text)

    # ----- журнал
    def _write_log(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", message.rstrip() + "\n\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _report_error(self, exc: Exception) -> None:
        text = str(exc)
        source = getattr(exc, "source", "")
        position = getattr(exc, "position", None)
        if source and position is not None:
            text += f"\n    {source}\n    {' ' * position}^"  # стрілка вказує місце помилки
        self._write_log("Помилка: " + text)
        messagebox.showerror("Помилка обчислення", str(exc), parent=self)

    def save_log(self) -> None:
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".txt", initialfile="journal.txt",
                                            filetypes=[("Текстовий файл", "*.txt"), ("Усі файли", "*.*")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.log.get("1.0", "end").rstrip() + "\n")
        except OSError as exc:
            messagebox.showerror("Збереження журналу", str(exc), parent=self)

    # ----- малюнок дерева
    def _show_tree(self, tree: Telement | None) -> None:
        self._tree = tree
        self._redraw_tree()

    def _redraw_tree(self) -> None:
        c = self.tree_canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if self._tree is None:
            c.create_text(w / 2, h / 2, text="Дерево з’явиться після обчислення", fill="#5c7a68",
                          font=("Segoe UI", 10))
            return
        nodes, edges, leaves = layout_tree(self._tree)
        depth = max(d for _n, _x, d in nodes)
        pad_x, pad_y = 40, 32
        sx = min(86, (w - 2 * pad_x) / (leaves - 1)) if leaves > 1 else 0
        sy = min(70, (h - 2 * pad_y) / depth) if depth > 0 else 0
        ox = (w - sx * (leaves - 1)) / 2
        pos = [(ox + x * sx, pad_y + d * sy) for _n, x, d in nodes]
        for parent, child in edges:
            c.create_line(*pos[parent], *pos[child], fill="#6b8f78", width=1.6)
        for (node, _x, _d), (cx, cy) in zip(nodes, pos):
            text = node.label()
            half = max(17, 4.6 * len(text) + 9)
            leaf = node.is_leaf()
            c.create_rectangle(cx - half, cy - 15, cx + half, cy + 15, outline=self.GREEN_DARK, width=1.5,
                               fill="#dcfce7" if leaf else self.GREEN)
            c.create_text(cx, cy, text=text, fill=self.TEXT if leaf else "white", font=("Segoe UI", 10, "bold"))

    # ----- обчислення
    def _decimals(self) -> int:
        try:
            return int(self.precision.get())
        except (TypeError, ValueError):
            return 2

    def _precision_changed(self, _event: object = None) -> None:
        # Аналог події Change для ComboBox1 з методички: повторно показати останні результати.
        if self.x_result_label.cget("text") != "x = —":
            self.calculate_fx(show_errors=False, write_log=False)
        if self.fxy_result_label.cget("text") != "f(x, y) = —":
            self.calculate_fxy(show_errors=False, write_log=False)

    def calculate_fx(self, show_errors: bool = True, write_log: bool = True):
        try:
            extended, extra = self._opts()
            x_value, x_tree = evaluate_constant_expression(self.x_expression.get(), extended, extra)
            fx_tree = build_tree(self.fx_expression.get(), extended, tuple(extra))
            fx_value = fx_tree.rezult({"x": x_value, **extra})
            if not math.isfinite(fx_value):
                raise ExpressionError("Результат f(x) не є скінченним числом.")
            dec = self._decimals()
            self.x_result_label.configure(text=f"x = {format_number(x_value, dec)}")
            self.fx_result_label.configure(text=f"f(x) = {format_number(fx_value, dec)}")
            if write_log:
                self._show_tree(fx_tree)
                self._write_log(
                    "Основне завдання:\n"
                    f"x = {self.x_expression.get()}\nДерево x:\n{x_tree.describe()}\n"
                    f"f(x) = {self.fx_expression.get()}\nДерево f(x):\n{fx_tree.describe()}\n"
                    f"Результат: x = {format_number(x_value, dec)}, f(x) = {format_number(fx_value, dec)}")
            return x_value, fx_value
        except (ExpressionError, TypeError, ValueError, OverflowError) as exc:
            if show_errors:
                self._report_error(exc)
            return None

    def calculate_fxy(self, show_errors: bool = True, write_log: bool = True):
        try:
            extended, extra = self._opts()
            x_value, _x_tree = evaluate_constant_expression(self.xy_x_value.get(), extended, extra)
            y_value, _y_tree = evaluate_constant_expression(self.xy_y_value.get(), extended, extra)
            f_tree = build_tree(self.fxy_expression.get(), extended, tuple(extra))
            result = f_tree.rezult({"x": x_value, "y": y_value, **extra})
            if not math.isfinite(result):
                raise ExpressionError("Результат f(x, y) не є скінченним числом.")
            dec = self._decimals()
            self.fxy_result_label.configure(text=f"f(x, y) = {format_number(result, dec)}")
            if write_log:
                self._show_tree(f_tree)
                self._write_log(
                    "Вправа 2 - функція двох змінних:\n"
                    f"x = {self.xy_x_value.get()} = {format_number(x_value, dec)}\n"
                    f"y = {self.xy_y_value.get()} = {format_number(y_value, dec)}\n"
                    f"f(x, y) = {self.fxy_expression.get()}\nДерево f(x, y):\n{f_tree.describe()}\n"
                    f"Результат: {format_number(result, dec)}")
            return result
        except (ExpressionError, TypeError, ValueError, OverflowError) as exc:
            if show_errors:
                self._report_error(exc)
            return None

    def calculate_exercise_tree(self) -> None:
        # Відтворення прикладу з методички: a=3, b=4, c=2; m=a*b; p=m+c.
        a, b, c = Number(3), Number(4), Number(2)
        m = Mult(a, b)
        p = Plus(m, c)
        dec = self._decimals()
        self.p_label.configure(text=f"p.rezult() = {format_number(p.rezult(), dec)}")
        self.m_label.configure(text=f"m.rezult() = {format_number(m.rezult(), dec)}")
        self.a_label.configure(text=f"a.rezult() = {format_number(a.rezult(), dec)}")
        self._show_tree(p)
        self._write_log(
            "Вправа 1 - побудова дерева 3*4+2:\n"
            f"Дерево:\n{p.describe()}\n"
            f"p.rezult() = {format_number(p.rezult(), dec)}\n"
            f"m.rezult() = {format_number(m.rezult(), dec)}\n"
            f"a.rezult() = {format_number(a.rezult(), dec)}")

    def clear_results(self) -> None:
        self.x_result_label.configure(text="x = —")
        self.fx_result_label.configure(text="f(x) = —")
        self.fxy_result_label.configure(text="f(x, y) = —")
        self.p_label.configure(text="p.rezult() = —")
        self.m_label.configure(text="m.rezult() = —")
        self.a_label.configure(text="a.rezult() = —")
        self._show_tree(None)
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")


Lab10App = ExpressionApp  # коротка назва для підключення в головну програму


def run_self_tests() -> None:
    """Самоперевірка: приклади з методички + розширений режим (вікно не відкривається)."""
    # Приклад з рисунка 16: x=2+3, f(x)=x*x+2*x+3 -> 38.
    x_val, _ = evaluate_constant_expression("2+3")
    assert x_val == 5.0
    assert build_tree("x*x+2*x+3").rezult({"x": x_val}) == 38.0

    # Вправа 1: 3*4+2; p=14, m=12, a=3.
    a, b, c = Number(3), Number(4), Number(2)
    m = Mult(a, b)
    p = Plus(m, c)
    assert (p.rezult(), m.rezult(), a.rezult()) == (14.0, 12.0, 3.0)

    # Вправа 2: f(x,y)=x*y+x+y для x=2, y=3 -> 11.
    assert build_tree("x*y+x+y").rezult({"x": 2, "y": 3}) == 11.0

    # Пріоритет множення і дужки.
    assert build_tree("3+4*2").rezult() == 11.0
    assert build_tree("(3+4)*2").rezult() == 14.0

    # Звичайний режим: усе зайве - помилка.
    for bad in ("z+2", "2/3", "3**4", "2+", "2-1", "8/2", "2^3", "-5", "sin(1)", "pi"):
        try:
            build_tree(bad).rezult({"x": 1, "y": 1})
        except ExpressionError:
            continue
        raise AssertionError(f"Для виразу {bad!r} очікувалася помилка.")

    # Розширений режим.
    def ext(text: str, variables: Mapping[str, float] | None = None, names: Sequence[str] = ()) -> float:
        return build_tree(text, True, names).rezult(variables or {})

    assert ext("2-3") == -1.0
    assert ext("8/2") == 4.0
    assert ext("2^3^2") == 512.0
    assert ext("-2^2") == -4.0
    assert ext("2*-3") == -6.0
    assert ext("sqrt(16)+abs(-3)") == 7.0
    assert abs(ext("sin(pi/2)") - 1.0) < 1e-12
    assert abs(ext("e^ln(5)") - 5.0) < 1e-9
    assert ext("100*USD", {"USD": 41.5}, ("USD",)) == 4150.0
    for bad in ("2/0", "(-8)^0.5", "sqrt(-1)", "ln(0)"):
        try:
            ext(bad)
        except ExpressionError:
            continue
        raise AssertionError(f"Для виразу {bad!r} очікувалася помилка.")

    # Позиція помилки.
    try:
        build_tree("2+*3")
    except ExpressionError as exc:
        assert exc.position == 2
    else:
        raise AssertionError("Очікувалася помилка в '2+*3'.")


def main() -> None:
    if "--self-test" in sys.argv:
        run_self_tests()
        print("Усі автоматичні тести пройдено успішно.")
        return
    root = tk.Tk()
    root.withdraw()
    app = ExpressionApp(root)
    app.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
