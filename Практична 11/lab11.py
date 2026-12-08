"""Практична робота №11 з ООП.
Удосконалений інтерпретатор математичних виразів: шлях, швидкість,
прискорення та похідні довільного порядку.
Python 3 + Tkinter; без сторонніх залежностей.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
import math
import re
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Mapping


class ExpressionError(ValueError):
    """Помилка синтаксису або обчислення математичного виразу."""


class Telement(ABC):
    """Базовий клас - елемент дерева математичного виразу."""

    @abstractmethod
    def rezult(self, variables: Mapping[str, float]) -> float:
        raise NotImplementedError

    @abstractmethod
    def copy(self) -> "Telement":
        raise NotImplementedError

    @abstractmethod
    def differ(self, variable: str = "x") -> "Telement":
        raise NotImplementedError

    def simplify(self) -> "Telement":
        return simplify(self)

    def set_var(self, value: float, name: str = "x") -> None:
        """Присвоїти значення змінній (аналог віртуального set_var з методички)."""
        if hasattr(self, "left") and self.left is not None:
            self.left.set_var(value, name)
        if hasattr(self, "right") and self.right is not None:
            self.right.set_var(value, name)
        if hasattr(self, "argument") and self.argument is not None:
            self.argument.set_var(value, name)

    @abstractmethod
    def to_string(self, parent_precedence: int = 0) -> str:
        raise NotImplementedError

    def describe(self, level: int = 0) -> str:
        return "  " * level + self.__class__.__name__


class Real(Telement):
    def __init__(self, value: float):
        self.value = float(value)

    def rezult(self, variables: Mapping[str, float]) -> float:
        return self.value

    def copy(self) -> Telement:
        return Real(self.value)

    def differ(self, variable: str = "x") -> Telement:
        return Real(0.0)

    def to_string(self, parent_precedence: int = 0) -> str:
        if self.value.is_integer():
            return str(int(self.value))
        return format(self.value, ".10g")

    def describe(self, level: int = 0) -> str:
        return "  " * level + f"Real({self.to_string()})"


class Var(Telement):
    def __init__(self, name: str, value: float = 0.0):
        self.name = name
        self.value = float(value)

    def rezult(self, variables: Mapping[str, float]) -> float:
        return float(variables.get(self.name, self.value))

    def set_var(self, value: float, name: str = "x") -> None:
        if self.name == name:
            self.value = float(value)

    def copy(self) -> Telement:
        return Var(self.name, self.value)

    def differ(self, variable: str = "x") -> Telement:
        return Real(1.0 if self.name == variable else 0.0)

    def to_string(self, parent_precedence: int = 0) -> str:
        return self.name

    def describe(self, level: int = 0) -> str:
        return "  " * level + f"Var({self.name}={self.value:g})"


class Binary(Telement):
    symbol = "?"
    precedence = 1

    def __init__(self, left: Telement, right: Telement):
        self.left = left
        self.right = right

    def describe(self, level: int = 0) -> str:
        return ("  " * level + self.__class__.__name__ + "\n" +
                self.left.describe(level + 1) + "\n" +
                self.right.describe(level + 1))


class Plus(Binary):
    symbol, precedence = "+", 1

    def rezult(self, variables: Mapping[str, float]) -> float:
        return self.left.rezult(variables) + self.right.rezult(variables)

    def copy(self) -> Telement:
        return Plus(self.left.copy(), self.right.copy())

    def differ(self, variable: str = "x") -> Telement:
        return Plus(self.left.differ(variable), self.right.differ(variable)).simplify()

    def to_string(self, parent_precedence: int = 0) -> str:
        s = f"{self.left.to_string(self.precedence)} + {self.right.to_string(self.precedence)}"
        return f"({s})" if self.precedence < parent_precedence else s


class Minus(Binary):
    symbol, precedence = "-", 1

    def rezult(self, variables: Mapping[str, float]) -> float:
        return self.left.rezult(variables) - self.right.rezult(variables)

    def copy(self) -> Telement:
        return Minus(self.left.copy(), self.right.copy())

    def differ(self, variable: str = "x") -> Telement:
        return Minus(self.left.differ(variable), self.right.differ(variable)).simplify()

    def to_string(self, parent_precedence: int = 0) -> str:
        s = f"{self.left.to_string(self.precedence)} - {self.right.to_string(self.precedence + 1)}"
        return f"({s})" if self.precedence < parent_precedence else s


class Mult(Binary):
    symbol, precedence = "*", 2

    def rezult(self, variables: Mapping[str, float]) -> float:
        return self.left.rezult(variables) * self.right.rezult(variables)

    def copy(self) -> Telement:
        return Mult(self.left.copy(), self.right.copy())

    def differ(self, variable: str = "x") -> Telement:
        # (u*v)' = u'*v + u*v'
        return Plus(
            Mult(self.left.differ(variable), self.right.copy()),
            Mult(self.left.copy(), self.right.differ(variable))
        ).simplify()

    def to_string(self, parent_precedence: int = 0) -> str:
        s = f"{self.left.to_string(self.precedence)} * {self.right.to_string(self.precedence)}"
        return f"({s})" if self.precedence < parent_precedence else s


class Div(Binary):
    symbol, precedence = "/", 2

    def rezult(self, variables: Mapping[str, float]) -> float:
        denominator = self.right.rezult(variables)
        if abs(denominator) < 1e-15:
            raise ExpressionError("Ділення на нуль: знаменник дорівнює нулю.")
        return self.left.rezult(variables) / denominator

    def copy(self) -> Telement:
        return Div(self.left.copy(), self.right.copy())

    def differ(self, variable: str = "x") -> Telement:
        # (u/v)' = (u'*v - u*v') / v^2
        numerator = Minus(
            Mult(self.left.differ(variable), self.right.copy()),
            Mult(self.left.copy(), self.right.differ(variable))
        )
        denominator = Mult(self.right.copy(), self.right.copy())
        return Div(numerator, denominator).simplify()

    def to_string(self, parent_precedence: int = 0) -> str:
        s = f"{self.left.to_string(self.precedence)} / {self.right.to_string(self.precedence + 1)}"
        return f"({s})" if self.precedence < parent_precedence else s


class Neg(Telement):
    def __init__(self, argument: Telement):
        self.argument = argument

    def rezult(self, variables: Mapping[str, float]) -> float:
        return -self.argument.rezult(variables)

    def copy(self) -> Telement:
        return Neg(self.argument.copy())

    def differ(self, variable: str = "x") -> Telement:
        return Neg(self.argument.differ(variable)).simplify()

    def to_string(self, parent_precedence: int = 0) -> str:
        s = "-" + self.argument.to_string(3)
        return f"({s})" if 3 < parent_precedence else s

    def describe(self, level: int = 0) -> str:
        return "  " * level + "Neg\n" + self.argument.describe(level + 1)


class UnaryFunction(Telement):
    name = "func"

    def __init__(self, argument: Telement):
        self.argument = argument

    def describe(self, level: int = 0) -> str:
        return "  " * level + self.__class__.__name__ + "\n" + self.argument.describe(level + 1)


class Sin(UnaryFunction):
    name = "sin"

    def rezult(self, variables: Mapping[str, float]) -> float:
        return math.sin(self.argument.rezult(variables))

    def copy(self) -> Telement:
        return Sin(self.argument.copy())

    def differ(self, variable: str = "x") -> Telement:
        return Mult(Cos(self.argument.copy()), self.argument.differ(variable)).simplify()

    def to_string(self, parent_precedence: int = 0) -> str:
        return f"sin({self.argument.to_string()})"


class Cos(UnaryFunction):
    name = "cos"

    def rezult(self, variables: Mapping[str, float]) -> float:
        return math.cos(self.argument.rezult(variables))

    def copy(self) -> Telement:
        return Cos(self.argument.copy())

    def differ(self, variable: str = "x") -> Telement:
        return Neg(Mult(Sin(self.argument.copy()), self.argument.differ(variable))).simplify()

    def to_string(self, parent_precedence: int = 0) -> str:
        return f"cos({self.argument.to_string()})"


# --------------------------- спрощення дерева ---------------------------
def _flatten_product(node: Telement):
    """Повертає числовий коефіцієнт і множники для пошуку однакових доданків."""
    if isinstance(node, Mult):
        c1, f1 = _flatten_product(node.left)
        c2, f2 = _flatten_product(node.right)
        return c1 * c2, f1 + f2
    if isinstance(node, Real):
        return node.value, []
    if isinstance(node, Neg):
        c, f = _flatten_product(node.argument)
        return -c, f
    return 1.0, [node]


def _make_product(coefficient: float, factors: list[Telement]) -> Telement:
    if abs(coefficient) < 1e-14:
        return Real(0)
    result: Telement | None = None
    for factor in factors:
        result = factor if result is None else Mult(result, factor)
    if result is None:
        return Real(coefficient)
    if abs(coefficient - 1.0) < 1e-14:
        return result
    if abs(coefficient + 1.0) < 1e-14:
        return Neg(result)
    return Mult(Real(coefficient), result)


def simplify(node: Telement) -> Telement:
    if isinstance(node, (Real, Var)):
        return node.copy()
    if isinstance(node, Neg):
        a = simplify(node.argument)
        if isinstance(a, Real):
            return Real(-a.value)
        if isinstance(a, Neg):
            return simplify(a.argument)
        return Neg(a)
    if isinstance(node, Sin):
        a = simplify(node.argument)
        if isinstance(a, Real):
            return Real(math.sin(a.value))
        return Sin(a)
    if isinstance(node, Cos):
        a = simplify(node.argument)
        if isinstance(a, Real):
            return Real(math.cos(a.value))
        return Cos(a)
    left, right = simplify(node.left), simplify(node.right)
    if isinstance(node, Plus):
        if isinstance(left, Real) and isinstance(right, Real):
            return Real(left.value + right.value)
        if isinstance(left, Real) and abs(left.value) < 1e-14:
            return right
        if isinstance(right, Real) and abs(right.value) < 1e-14:
            return left
        c1, f1 = _flatten_product(left)
        c2, f2 = _flatten_product(right)
        k1 = tuple(sorted(x.to_string() for x in f1))
        k2 = tuple(sorted(x.to_string() for x in f2))
        if k1 == k2:
            return _make_product(c1 + c2, f1)
        return Plus(left, right)
    if isinstance(node, Minus):
        if isinstance(left, Real) and isinstance(right, Real):
            return Real(left.value - right.value)
        if isinstance(right, Real) and abs(right.value) < 1e-14:
            return left
        if left.to_string() == right.to_string():
            return Real(0)
        if isinstance(left, Real) and abs(left.value) < 1e-14:
            return Neg(right)
        return Minus(left, right)
    if isinstance(node, Mult):
        if isinstance(left, Real) and isinstance(right, Real):
            return Real(left.value * right.value)
        if (isinstance(left, Real) and abs(left.value) < 1e-14) or (isinstance(right, Real) and abs(right.value) < 1e-14):
            return Real(0)
        c1, f1 = _flatten_product(left)
        c2, f2 = _flatten_product(right)
        return _make_product(c1 * c2, f1 + f2)
    if isinstance(node, Div):
        if isinstance(left, Real) and isinstance(right, Real) and abs(right.value) > 1e-14:
            return Real(left.value / right.value)
        if isinstance(left, Real) and abs(left.value) < 1e-14:
            return Real(0)
        if isinstance(right, Real) and abs(right.value - 1.0) < 1e-14:
            return left
        if isinstance(right, Real) and abs(right.value + 1.0) < 1e-14:
            return Neg(left)
        return Div(left, right)
    return node




# ------------------------------ парсер ---------------------------------
TOKEN_RE = re.compile(r"\s*(((?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)|([A-Za-z_][A-Za-z_0-9]*)|(.))")


class Parser:
    def __init__(self, text: str):
        self.tokens: list[tuple[str, str]] = []
        pos = 0
        while pos < len(text):
            match = TOKEN_RE.match(text, pos)
            if not match:
                raise ExpressionError(f"Не вдалося розпізнати символ у позиції {pos + 1}.")
            whole, number, ident, other = match.groups()
            pos = match.end()
            if number:
                self.tokens.append(("NUMBER", number))
            elif ident:
                self.tokens.append(("IDENT", ident.lower()))
            elif other and not other.isspace():
                if other in "+-*/()":
                    self.tokens.append((other, other))
                else:
                    raise ExpressionError(f"Недопустимий символ: {other!r}.")
        self.index = 0

    def peek(self) -> str | None:
        return self.tokens[self.index][0] if self.index < len(self.tokens) else None

    def take(self, expected: str | None = None) -> tuple[str, str]:
        if self.index >= len(self.tokens):
            raise ExpressionError("Неочікуваний кінець виразу.")
        token = self.tokens[self.index]
        if expected and token[0] != expected:
            raise ExpressionError(f"Очікувався символ {expected!r}, отримано {token[1]!r}.")
        self.index += 1
        return token

    def parse(self) -> Telement:
        if not self.tokens:
            raise ExpressionError("Введіть математичний вираз.")
        result = self.expression()
        if self.peek() is not None:
            raise ExpressionError(f"Зайвий фрагмент виразу: {self.tokens[self.index][1]!r}.")
        return result

    def expression(self) -> Telement:
        node = self.term()
        while self.peek() in ("+", "-"):
            op = self.take()[0]
            right = self.term()
            node = Plus(node, right) if op == "+" else Minus(node, right)
        return node

    def term(self) -> Telement:
        node = self.unary()
        while self.peek() in ("*", "/"):
            op = self.take()[0]
            right = self.unary()
            node = Mult(node, right) if op == "*" else Div(node, right)
        return node

    def unary(self) -> Telement:
        if self.peek() == "+":
            self.take("+")
            return self.unary()
        if self.peek() == "-":
            self.take("-")
            return Neg(self.unary())
        return self.primary()

    def primary(self) -> Telement:
        kind, value = self.tokens[self.index] if self.index < len(self.tokens) else (None, None)
        if kind == "NUMBER":
            self.take("NUMBER")
            return Real(float(value))
        if kind == "IDENT":
            self.take("IDENT")
            if value in ("sin", "cos"):
                self.take("(")
                argument = self.expression()
                self.take(")")
                return Sin(argument) if value == "sin" else Cos(argument)
            if value in ("x", "y"):
                return Var(value)
            raise ExpressionError(f"Невідома змінна або функція: {value!r}. Дозволено x, y, sin(), cos().")
        if kind == "(":
            self.take("(")
            node = self.expression()
            self.take(")")
            return node
        raise ExpressionError("Очікувалося число, змінна або вираз у дужках.")


def form(text: str) -> Telement:
    """Побудувати дерево виразу з текстового рядка."""
    if len(text) > 500:
        raise ExpressionError("Вираз задовгий (максимум 500 символів).")
    return Parser(text).parse()


def evaluate_expression(text: str, values: Mapping[str, float], order: int = 3):
    tree = form(text)
    derivatives = [tree]
    for _ in range(order):
        derivatives.append(derivatives[-1].differ("x").simplify())
    for item in derivatives:
        for name, value in values.items():
            item.set_var(float(value), name)
    results = [item.rezult(values) for item in derivatives]
    return tree, derivatives, results


# ----------------------------- графічний інтерфейс ----------------------
class RocketApp:
    BG = "#eef8f0"
    GREEN = "#176b3a"
    GREEN2 = "#23834c"
    LIGHT = "#d9f0df"
    TEXT = "#183326"

    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Політ ракети — інтерпретатор математичних виразів")
        root.geometry("1040x760")
        root.minsize(900, 650)
        root.configure(bg=self.BG)
        self._style()
        self._build()

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=self.BG)
        style.configure("Card.TFrame", background="#ffffff", relief="solid", borderwidth=1)
        style.configure("TLabel", background=self.BG, foreground=self.TEXT, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=self.BG, foreground=self.GREEN, font=("Segoe UI", 19, "bold"))
        style.configure("Sub.TLabel", background=self.BG, foreground="#466955", font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background="#ffffff", foreground=self.GREEN, font=("Segoe UI", 12, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8))
        style.configure("Green.TButton", background=self.GREEN2, foreground="white")
        style.map("Green.TButton", background=[("active", self.GREEN), ("pressed", self.GREEN)])
        style.configure("TEntry", padding=6)
        style.configure("TCombobox", padding=5)

    def _build(self):
        top = ttk.Frame(self.root, padding=(22, 18, 22, 8))
        top.pack(fill="x")
        ttk.Label(top, text="ПОЛІТ РАКЕТИ", style="Title.TLabel").pack(anchor="w")
        ttk.Label(top, text="Інтерпретатор математичних виразів • шлях, швидкість і прискорення", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))

        body = ttk.Frame(self.root, padding=(20, 10, 20, 18))
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, style="Card.TFrame", padding=18)
        left.pack(side="left", fill="y", padx=(0, 12))
        right = ttk.Frame(body, style="Card.TFrame", padding=18)
        right.pack(side="left", fill="both", expand=True)

        ttk.Label(left, text="Параметри обчислення", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 12))
        self.time_var = tk.StringVar(value="2")
        self.y_var = tk.StringVar(value="3")
        self.expr_var = tk.StringVar(value="x*x*x + 2*x*x + x + y")
        self.prec_var = tk.StringVar(value="4")
        self.diff_var = tk.StringVar(value="x")

        self._field(left, "Час польоту x (секунди)", self.time_var)
        self._field(left, "Додатковий параметр y (відстань)", self.y_var)
        ttk.Label(left, text="Функція положення s(x, y)", background="#ffffff", foreground=self.TEXT).pack(anchor="w", pady=(10, 4))
        self.expr_entry = ttk.Entry(left, textvariable=self.expr_var, width=38)
        self.expr_entry.pack(fill="x")
        ttk.Label(left, text="Дозволено: числа, x, y, +, -, *, /, дужки, sin(), cos()", background="#ffffff", foreground="#5b7564", wraplength=300, font=("Segoe UI", 8)).pack(anchor="w", pady=(5, 10))

        ttk.Label(left, text="Точність (знаків після коми)", background="#ffffff", foreground=self.TEXT).pack(anchor="w", pady=(6, 4))
        ttk.Combobox(left, textvariable=self.prec_var, values=["2", "4", "6", "8", "10"], state="readonly", width=10).pack(anchor="w")
        ttk.Label(left, text="Диференціювати за змінною x (час)", background="#ffffff", foreground=self.TEXT).pack(anchor="w", pady=(10, 2))
        ttk.Label(left, text="Змінна y залишається параметром.", background="#ffffff", foreground="#5b7564", font=("Segoe UI", 8)).pack(anchor="w")

        buttons = ttk.Frame(left, style="Card.TFrame")
        buttons.pack(fill="x", pady=(14, 4))
        ttk.Button(buttons, text="Обчислити", style="Green.TButton", command=self.calculate).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(buttons, text="Очистити", command=self.clear).pack(side="left", padx=2)
        ttk.Button(buttons, text="Вихід", command=self.root.destroy).pack(side="left", padx=(4, 0))

        ttk.Label(left, text="Приклад: s = x³ + 2x² + x + y", background="#ffffff", foreground=self.GREEN, wraplength=300, font=("Segoe UI", 9, "italic")).pack(anchor="w", pady=(12, 2))
        ttk.Label(left, text="Множення позначайте *. sin() і cos() працюють у радіанах.", background="#ffffff", foreground="#5b7564", wraplength=300, font=("Segoe UI", 8)).pack(anchor="w")

        ttk.Label(right, text="Результати", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))
        self.output = tk.Text(right, height=18, wrap="word", font=("Consolas", 10), bg="#f8fcf9", fg=self.TEXT, relief="flat", padx=12, pady=12, insertbackground=self.GREEN)
        self.output.pack(fill="both", expand=True)
        self.output.insert("1.0", "Введіть функцію положення ракети s(x, y) та значення параметрів.\n\nНатисніть «Обчислити», щоб отримати шлях, швидкість, прискорення та третю похідну.\n\nПохідні обчислюються символічно за правилами диференціювання, а потім обчислюються для заданого x.")
        self.output.configure(state="disabled")
        self.root.bind("<Return>", lambda _event: self.calculate())

    def _field(self, parent, label, variable):
        ttk.Label(parent, text=label, background="#ffffff", foreground=self.TEXT).pack(anchor="w", pady=(8, 4))
        ttk.Entry(parent, textvariable=variable, width=38).pack(fill="x")

    def calculate(self):
        try:
            x = float(self.time_var.get().replace(",", "."))
            y = float(self.y_var.get().replace(",", "."))
            digits = int(self.prec_var.get())
            expression = self.expr_var.get().strip()
            tree, derivatives, values = evaluate_expression(expression, {"x": x, "y": y}, order=3)
            if not all(math.isfinite(v) for v in values):
                raise ExpressionError("Результат не є скінченним числом.")
        except (ValueError, OverflowError, RecursionError, ZeroDivisionError) as exc:
            if isinstance(exc, ExpressionError):
                message = str(exc)
            else:
                message = f"Перевірте введені дані та вираз. Деталі: {exc}"
            messagebox.showerror("Помилка обчислення", message)
            return

        fmt = lambda v: f"{v:.{digits}f}"
        lines = [
            "ОБЧИСЛЕННЯ ПОЛЬОТУ РАКЕТИ",
            "=" * 54,
            f"Час x = {fmt(x)} с",
            f"Параметр y = {fmt(y)}",
            f"Функція положення: s(x, y) = {tree.to_string()}",
            "",
            f"Шлях / положення s = {fmt(values[0])}",
            f"Швидкість v = ds/dx = {fmt(values[1])}",
            f"Прискорення a = d²s/dx² = {fmt(values[2])}",
            f"Третя похідна d³s/dx³ = {fmt(values[3])}",
            "",
            "АНАЛІТИЧНИЙ ВИГЛЯД",
            "-" * 54,
            f"s(x, y) = {tree.to_string()}",
            f"v(x, y) = {derivatives[1].to_string()}",
            f"a(x, y) = {derivatives[2].to_string()}",
            f"d³s/dx³ = {derivatives[3].to_string()}",
            "",
            "Пояснення: похідні обчислено за x; y вважається сталим параметром.",
            "Якщо s задано в метрах, а x — у секундах, одиниці v — м/с, a — м/с².",
        ]
        self.output.configure(state="normal")
        self.output.delete("1.0", tk.END)
        self.output.insert("1.0", "\n".join(lines))
        self.output.configure(state="disabled")

    def clear(self):
        self.time_var.set("")
        self.y_var.set("")
        self.expr_var.set("")
        self.output.configure(state="normal")
        self.output.delete("1.0", tk.END)
        self.output.insert("1.0", "Поля очищено. Введіть параметри та функцію положення.")
        self.output.configure(state="disabled")


def run_self_tests() -> None:
    tests = []
    tree, d, r = evaluate_expression("x*x*x + 2*x*x + x + y", {"x": 2, "y": 3}, 3)
    assert abs(r[0] - 21) < 1e-9
    assert abs(r[1] - 21) < 1e-9
    assert abs(r[2] - 16) < 1e-9
    assert abs(r[3] - 6) < 1e-9
    tests.append(("Поліном з двома змінними", r, [21, 21, 16, 6]))

    _, _, r2 = evaluate_expression("(x*x + 1)/(x + 1)", {"x": 2, "y": 0}, 3)
    expected = [5/3, 7/9, 4/27, -12/81]
    for actual, exp in zip(r2, expected):
        assert abs(actual - exp) < 1e-9, (actual, exp)
    tests.append(("Частка функцій", r2, expected))

    _, _, r3 = evaluate_expression("sin(x) + cos(x)", {"x": 0, "y": 0}, 3)
    expected3 = [1, 1, -1, -1]
    for actual, exp in zip(r3, expected3):
        assert abs(actual - exp) < 1e-9, (actual, exp)
    tests.append(("Тригонометричні функції", r3, expected3))

    _, _, r4 = evaluate_expression("10 - 3 - 2", {"x": 0, "y": 0}, 2)
    assert abs(r4[0] - 5) < 1e-9
    tests.append(("Ліва асоціативність віднімання", r4, [5, 0, 0]))

    try:
        evaluate_expression("1/(x-2)", {"x": 2, "y": 0}, 2)
    except ExpressionError:
        tests.append(("Обробка ділення на нуль", "помилку коректно перехоплено", "ExpressionError"))
    else:
        raise AssertionError("Не виявлено ділення на нуль")

    for name, actual, expected in tests:
        print(f"[OK] {name}: {actual}")
    print(f"Успішно пройдено тестів: {len(tests)}")


def main():
    if "--self-test" in sys.argv:
        run_self_tests()
        return
    root = tk.Tk()
    app = RocketApp(root)
    if "--demo" in sys.argv:
        app.calculate()
    if "--screenshot" in sys.argv:
        try:
            from PIL import ImageGrab
            path = sys.argv[sys.argv.index("--screenshot") + 1]
            def save_and_close():
                root.update_idletasks()
                ImageGrab.grab().save(path)
                root.destroy()
            root.after(1400, save_and_close)
        except Exception as exc:
            print(f"Не вдалося створити скриншот: {exc}")
    root.mainloop()


if __name__ == "__main__":
    main()
