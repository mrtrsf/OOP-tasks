from __future__ import annotations

import math
import random
import tkinter as tk
from abc import ABC, abstractmethod
from collections.abc import Callable
from tkinter import messagebox, ttk

from lab06_core import (BLACK, CL_BLUE, CL_GREEN, CL_RED, CURVES, Raster, View, arc_angles, astroid_points,
                        curve_points, function_samples, hex_color, make_view, nice_ticks, robust_range,
                        round_rect_points, split_segments, vcl_rgb)

try:  # інтерпретатор виразів із практичної №10 (для додаткового завдання)
    from lab10 import build_tree
except ImportError:
    build_tree = None  # type: ignore[assignment]

try:  # чіткий (не розмитий) інтерфейс у Windows
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:  # noqa: BLE001
    pass

HEADER, BG, DARK, GREEN = "#133b2b", "#f1f8f3", "#133b2b", "#17864b"
PANEL, CARD, BORDER, MUTED = "#e3f1e7", "#f7fbf8", "#a9cdb5", "#587a66"
UI, UI_B, UI_S = ("Segoe UI", 10), ("Segoe UI", 10, "bold"), ("Segoe UI", 9)


# ---------------------------------------------------------------- допоміжне
def make_button(parent: tk.Misc, text: str, command: Callable[[], None], primary: bool = False) -> tk.Button:
    if primary:
        return tk.Button(parent, text=text, command=command, bg=GREEN, fg="white", activebackground=DARK,
                         activeforeground="white", relief="flat", font=UI_B, pady=6, padx=12, cursor="hand2")
    return tk.Button(parent, text=text, command=command, bg=PANEL, fg=DARK, activebackground="#cfe6d6",
                     relief="flat", font=UI, pady=6, padx=12, highlightbackground=BORDER,
                     highlightthickness=1, cursor="hand2")


def radio_group(parent: tk.Misc, title: str, var: tk.Variable, items: list[tuple[str, object]]) -> tk.LabelFrame:
    """Аналог RadioGroup із C++ Builder."""
    box = tk.LabelFrame(parent, text=title, bg=CARD, fg=DARK, font=UI_B, padx=10, pady=4,
                        bd=1, relief="solid")
    for text, value in items:
        tk.Radiobutton(box, text=text, value=value, variable=var, bg=CARD, activebackground=CARD,
                       fg=DARK, font=UI, anchor="w").pack(anchor="w")
    return box


class RasterView:
    """Полотно з програмним растром: аналог Image із Canvas.Pixels[x][y]."""

    def __init__(self, parent: tk.Misc, w: int, h: int) -> None:
        self.raster = Raster(w, h)
        self.canvas = tk.Canvas(parent, width=w, height=h, bg="white", highlightthickness=1,
                                highlightbackground=BORDER)
        self.photo = tk.PhotoImage(data=self.raster.ppm(), format="PPM")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")

    def refresh(self) -> None:
        self.photo.configure(data=self.raster.ppm(), format="PPM")

    def clear(self) -> None:
        """Очищення: растр заливається білим, лінії й текст зверху видаляються."""
        self.raster.clear()
        self.canvas.delete("overlay")
        self.refresh()


class GraphicsPage(tk.Frame, ABC):
    """Базовий клас сторінки PageControl. Кожна сторінка перевизначає build()."""

    title = ""
    description = ""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=BG)
        tk.Label(self, text=self.description, bg=BG, fg=MUTED, font=UI_S, wraplength=800,
                 justify="left").pack(anchor="w", padx=12, pady=(10, 0))
        row = tk.Frame(self, bg=BG)
        row.pack(fill="both", expand=True, padx=12, pady=8)
        self.left = tk.Frame(row, bg=BG)
        self.left.pack(side="left", anchor="n")
        self.right = tk.Frame(row, bg=BG)
        self.right.pack(side="left", anchor="n", padx=(12, 0))
        self.build()

    @abstractmethod
    def build(self) -> None:
        """Створити елементи сторінки: self.left - полотна, self.right - кнопки та групи."""

    def on_hide(self) -> None:
        """Викликається, коли вкладку залишають (зупиняє таймери)."""


# ---------------------------------------------------------------- 1. Піксель і перо
class PixelPenPage(GraphicsPage):
    title = "Піксель і перо"
    description = ("«Піксель» малює астроїду x = a·cos³t, y = a·sin³t точками (аналог Pixels), «Перо» - "
                   "ламаною лінією (MoveTo/LineTo). Клацання мишею: у режимі «Точки» - точка, "
                   "у режимі «Відрізки» - відрізок від попередньої точки пера.")
    W, H, A = 560, 340, 100

    def build(self) -> None:
        self.view = RasterView(self.left, self.W, self.H)
        self.view.canvas.pack()
        self.view.canvas.bind("<Button-1>", self.on_click)
        self.click_mode = tk.StringVar(value="points")
        self.pen_pos = None          # поточна позиція пера (як у TCanvas: спочатку 0,0)
        self.pen_color = hex_color(vcl_rgb(CL_RED))
        make_button(self.right, "Піксель", self.draw_pixels, primary=True).pack(fill="x", pady=2)
        make_button(self.right, "Перо", self.draw_pen, primary=True).pack(fill="x", pady=2)
        radio_group(self.right, "Клацання мишею", self.click_mode,
                    [("Точки", "points"), ("Відрізки", "lines")]).pack(fill="x", pady=8)
        make_button(self.right, "Очищення", self.clear).pack(fill="x", pady=2)

    def center(self) -> tuple[int, int]:
        return self.W // 2, self.H // 2

    def draw_pixels(self) -> None:
        cx, cy = self.center()
        for x, y in astroid_points(self.A, 180, cx, cy):
            self.view.raster.set(x, y, vcl_rgb(CL_BLUE))
        self.view.refresh()

    def move_to(self, x: int, y: int) -> None:
        self.pen_pos = (x, y)

    def line_to(self, x: int, y: int) -> None:
        if self.pen_pos is None:
            self.move_to(x, y)
            return

        self.view.canvas.create_line(*self.pen_pos, x, y, fill=self.pen_color, tags="overlay")
        self.pen_pos = (x, y)
        
    def draw_pen(self) -> None:
        cx, cy = self.center()
        self.move_to(cx, cy)
        for x, y in astroid_points(self.A, 180, cx, cy):
            self.line_to(x, y)

    def on_click(self, event: tk.Event) -> None:
        if self.click_mode.get() == "points":
            for dx in (0, 1):
                for dy in (0, 1):
                    self.view.raster.set(event.x + dx, event.y + dy, vcl_rgb(CL_BLUE))
            self.view.refresh()
        else:
            if self.pen_pos is None:
                self.move_to(event.x, event.y)
                return

            self.line_to(event.x, event.y)

    def clear(self) -> None:
        self.view.clear()
        self.pen_pos = None
# ---------------------------------------------------------------- 2. Фігури
class ShapesPage(GraphicsPage):
    title = "Фігури"
    description = "Елементарні фігури: Arc, Chord, Ellipse, Pie, Polygon, Polyline, Rectangle, RoundRect."
    W, H = 420, 210

    def build(self) -> None:
        self.canvas = tk.Canvas(self.left, width=self.W, height=self.H, bg="white", highlightthickness=1,
                                highlightbackground=BORDER)
        self.canvas.pack()
        make_button(self.right, "Показати", self.show, primary=True).pack(fill="x", pady=2)
        make_button(self.right, "Очистити", lambda: self.canvas.delete("all")).pack(fill="x", pady=2)

    def show(self) -> None:
        c = self.canvas
        c.delete("all")
        bold = ("Segoe UI", 9, "bold")

        def label(x: int, y: int, text: str) -> None:  # TextOut
            c.create_text(x, y, text=text, anchor="nw", font=bold)

        s, e = arc_angles((10, 10, 90, 90), (90, 50), (10, 50))                 # Arc(10,10,90,90,90,50,10,50)
        c.create_arc(10, 10, 90, 90, start=s, extent=e, style=tk.ARC)
        label(40, 60, "Arc")
        s, e = arc_angles((110, 10, 190, 90), (190, 50), (110, 50))             # Chord(110,10,190,90,190,50,110,50)
        c.create_arc(110, 10, 190, 90, start=s, extent=e, style=tk.CHORD, fill="white", outline="black")
        label(135, 60, "Chord")
        c.create_oval(210, 10, 290, 50, fill="white", outline="black")          # Ellipse(210,10,290,50)
        label(230, 60, "Ellipse")
        s, e = arc_angles((310, 10, 390, 90), (390, 30), (310, 30))             # Pie(310,10,390,90,390,30,310,30)
        c.create_arc(310, 10, 390, 90, start=s, extent=e, style=tk.PIESLICE, fill="white", outline="black")
        label(340, 60, "Pie")

        points = [(30, 150), (40, 130), (50, 140), (60, 130), (70, 150)]
        c.create_polygon(*[v for p in points for v in p], fill="white", outline="black")   # Polygon
        label(30, 170, "Polygon")
        shifted = [(x + 100, y) for x, y in points]
        c.create_line(*[v for p in shifted for v in p], fill="black")                      # Polyline
        label(130, 170, "Polyline")
        c.create_rectangle(230, 120, 280, 160, fill="white", outline="black")              # Rectangle
        label(230, 170, "Rectangle")
        c.create_polygon(round_rect_points(330, 120, 380, 160, 20, 20), smooth=True,       # RoundRect(…,20,20)
                         fill="white", outline="black")
        label(325, 170, "RoundRect")


# ---------------------------------------------------------------- 3. Стилі ліній
class LineStylesPage(GraphicsPage):
    title = "Стилі ліній"
    description = "Сім стилів пера (TPenStyle): лінії та відповідні назви."
    W, H = 480, 130
    STYLES: tuple[tuple[str, tuple[int, ...] | None], ...] = (
        ("psSolid", ()), ("psDash", (10, 5)), ("psDot", (2, 4)), ("psDashDot", (10, 4, 2, 4)),
        ("psDashDotDot", (10, 4, 2, 4, 2, 4)), ("psClear", None), ("psInsideFrame", ()),
    )

    def build(self) -> None:
        self.canvas = tk.Canvas(self.left, width=self.W, height=self.H, bg="white", highlightthickness=1,
                                highlightbackground=BORDER)
        self.canvas.pack()
        make_button(self.right, "Показати", self.show, primary=True).pack(fill="x", pady=2)
        make_button(self.right, "Очистити", lambda: self.canvas.delete("all")).pack(fill="x", pady=2)

    def show(self) -> None:
        c = self.canvas
        c.delete("all")
        for i, (name, dash) in enumerate(self.STYLES, start=1):   # for (i = 1; i < 8; i++)
            y = i * 15
            if dash is not None:                                   # psClear - лінію не видно
                c.create_line(0, y, self.W - 140, y, dash=dash or None)
            c.create_text(self.W - 130, y, text=name, anchor="w", font=UI_S)


# ---------------------------------------------------------------- 4. Синусоїди
class SinePage(GraphicsPage):
    title = "Синусоїди"
    description = ("Зліва синусоїда малюється пікселями (Pixels), справа - пером (LineTo). "
                   "Додатково можна змінити кількість періодів і амплітуду.")
    W, H = 330, 220

    def build(self) -> None:
        self.view = RasterView(self.left, self.W, self.H)
        self.view.canvas.pack(side="left")
        self.pen_canvas = tk.Canvas(self.left, width=self.W, height=self.H, bg="white", highlightthickness=1,
                                    highlightbackground=BORDER)
        self.pen_canvas.pack(side="left", padx=(8, 0))
        self.periods = tk.IntVar(value=2)
        self.amp = tk.DoubleVar(value=1.0)
        make_button(self.right, "Намалювати", self.draw, primary=True).pack(fill="x", pady=2)
        make_button(self.right, "Очистити лівий", self.clear_left).pack(fill="x", pady=2)
        make_button(self.right, "Очистити правий", self.clear_right).pack(fill="x", pady=2)
        tk.Label(self.right, text="Періодів", bg=BG, fg=DARK, font=UI_B).pack(anchor="w", pady=(10, 0))
        tk.Spinbox(self.right, from_=1, to=6, textvariable=self.periods, width=6, font=UI).pack(anchor="w")
        tk.Label(self.right, text="Амплітуда", bg=BG, fg=DARK, font=UI_B).pack(anchor="w", pady=(10, 0))
        tk.Scale(self.right, from_=0.1, to=1.0, resolution=0.1, orient="horizontal", variable=self.amp,
                 bg=BG, highlightthickness=0, length=120).pack(anchor="w")

    def clear_left(self) -> None:
        self.view.clear()

    def clear_right(self) -> None:
        self.pen_canvas.delete("all")

    def clear(self) -> None:
        self.clear_left()
        self.clear_right()

    def draw(self) -> None:
        try:
            periods = max(1, int(self.periods.get()))
        except (tk.TclError, ValueError):
            periods = 2
        amp = float(self.amp.get())
        w, h = self.W, self.H
        self.pen_canvas.create_line(0, h // 2, w, h // 2, fill="#cccccc")
        prev = (0, h // 2)                                   # MoveTo(0, Height / 2)
        for px in range(w + 1):
            x = px * 2 * periods * math.pi / w               # X - координата, що відповідає пікселю PX
            y = amp * math.sin(x)
            py = int(h - (y + 1) * h / 2)                    # PY - піксель, що відповідає Y
            self.view.raster.set(px, py, BLACK)              # лівий графік: Pixels[PX][PY]
            self.pen_canvas.create_line(*prev, px, py)       # правий графік: LineTo(PX, PY)
            prev = (px, py)
        self.view.refresh()


# ---------------------------------------------------------------- 5. Мультиплікація
class AnimationPage(GraphicsPage):
    title = "Мультиплікація"
    description = ("Постать у русі: кожні 500 мс (властивість Interval таймера) стираємо попередній кадр, "
                   "зсуваємо постать на крок, змінюємо позу (num = 1 - num) і малюємо новий кадр. "
                   "На краях напрям руху змінюється.")
    W, H = 520, 160

    def build(self) -> None:
        self.canvas = tk.Canvas(self.left, width=self.W, height=self.H, bg="white", highlightthickness=1,
                                highlightbackground=BORDER)
        self.canvas.pack()
        # змінні з методички
        self.num = 0
        self.step = 30                     # H - крок
        self.xpos = 2 * self.step          # координата тулуба
        self.ypos = 120                    # «земля»
        self.hmen = 30                     # висота тіла
        self.rhead = 10                    # радіус голови
        self.rhead2 = self.rhead // 2      # радіус кисті
        self.revers = 1                    # напрям руху
        self.leg = int(self.step * 1.41)   # довжина ноги
        self.running = False
        self._job: str | None = None
        self.interval = tk.IntVar(value=500)
        self.button = make_button(self.right, "Пуск", self.toggle, primary=True)
        self.button.pack(fill="x", pady=2)
        make_button(self.right, "Крок", self.tick_once).pack(fill="x", pady=2)
        tk.Label(self.right, text="Interval, мс", bg=BG, fg=DARK, font=UI_B).pack(anchor="w", pady=(10, 0))
        tk.Scale(self.right, from_=100, to=1000, resolution=50, orient="horizontal", variable=self.interval,
                 bg=BG, highlightthickness=0, length=140).pack(anchor="w")
        # FormCreate: «земля» і перший кадр
        self.canvas.create_line(0, self.ypos + 3, self.W, self.ypos + 3, width=4)
        self.draw()

    def draw(self) -> None:
        c, x, y, h = self.canvas, self.xpos, self.ypos, self.step
        r, r2, rv = self.rhead, self.rhead2, self.revers
        tag = {"tags": "man"}
        if self.num == 0:
            yhead = y - h - self.hmen
            c.create_line(x - h, y, x, y - h, x + h, y, **tag)                 # ноги
            c.create_line(x, y - h, x, yhead, **tag)                            # тулуб
            c.create_line(x + rv * h, yhead - h, x, yhead + 4, **tag)           # рука
            c.create_oval(x + rv * h - r2, yhead - h - r2, x + rv * h + r2, yhead - h + r2, **tag)
            c.create_line(x, yhead + 4, x + rv * h, yhead + h, **tag)           # інша рука
            c.create_oval(x + rv * h - r2, yhead + h - r2, x + rv * h + r2, yhead + h + r2, **tag)
            c.create_oval(x - r, yhead - 2 * r, x + r, yhead, **tag)            # голова
            c.create_rectangle(x - r, yhead - 2 * r - 4, x + r, yhead - 2 * r - 1, **tag)   # капелюх
        else:
            yhead = y - self.leg - self.hmen
            c.create_line(x, y, x, yhead, **tag)
            c.create_line(x, yhead + 4, x + rv * self.leg, yhead + 4, **tag)
            c.create_oval(x + rv * self.leg - r2, yhead + 4 - r2, x + rv * self.leg + r2, yhead + 4 + r2, **tag)
            c.create_oval(x - r, yhead - 2 * r, x + r, yhead, **tag)
            c.create_rectangle(x - h // 2, yhead - 2 * r - 4, x + h // 2, yhead - 2 * r - 1, **tag)

    def tick_once(self) -> None:
        """Timer1Timer: стерти кадр, змінити позицію і позу, намалювати знову."""
        self.canvas.delete("man")
        if self.xpos >= self.W - self.step or self.xpos <= self.step:
            self.revers = -self.revers
        self.xpos += self.revers * self.step
        self.num = 1 - self.num
        self.draw()

    def _loop(self) -> None:
        if not self.running:
            return
        try:
            self.tick_once()
            self._job = self.after(int(self.interval.get()), self._loop)
        except tk.TclError:
            self.running = False  # вікно закрили

    def toggle(self) -> None:
        """Timer1->Enabled = !Timer1->Enabled."""
        self.running = not self.running
        self.button.configure(text="Стоп" if self.running else "Пуск")
        if self.running:
            self._job = self.after(int(self.interval.get()), self._loop)
        elif self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def on_hide(self) -> None:
        if self.running:
            self.toggle()


# ---------------------------------------------------------------- 6. Перо і пензель
class BrushPenPage(GraphicsPage):
    title = "Перо і пензель"
    description = ("Клацніть по полотну: з’являється фігура або напис випадкового розміру й кольору. "
                   "Стиль пензля задає штриховку, режим пера - спосіб накладання контуру (copy / XOR / NOT XOR). "
                   "У режимі «Заливка» область білого кольору заливається пензлем (FloodFill).")
    W, H = 560, 340
    PEN_COLORS = {"Чорний": BLACK, "Червоний": (255, 0, 0), "Синій": (0, 0, 255)}

    def build(self) -> None:
        self.view = RasterView(self.left, self.W, self.H)
        self.view.canvas.pack()
        self.view.canvas.bind("<Button-1>", self.on_click)
        self.action = tk.IntVar(value=0)
        self.style = tk.StringVar(value="solid")
        self.mode = tk.StringVar(value="copy")
        self.pen_name = tk.StringVar(value="Чорний")
        radio_group(self.right, "Дії", self.action,
                    [("Прямокутник", 0), ("Еліпс", 1), ("Напис", 2), ("Заливка", 3)]).pack(fill="x", pady=2)
        radio_group(self.right, "Стилі кистей", self.style,
                    [("Суцільна (bsSolid)", "solid"), ("Сітка (bsCross)", "cross"),
                     ("Діагональна (bsDiagCross)", "diagcross"),
                     ("Вертикальна (bsVertical)", "vertical")]).pack(fill="x", pady=2)
        radio_group(self.right, "Режими пера", self.mode,
                    [("pmCopy", "copy"), ("pmXor", "xor"), ("pmNotXor", "notxor")]).pack(fill="x", pady=2)
        tk.Label(self.right, text="Колір пера", bg=BG, fg=DARK, font=UI_B).pack(anchor="w", pady=(6, 0))
        ttk.Combobox(self.right, textvariable=self.pen_name, values=list(self.PEN_COLORS), state="readonly",
                     width=14).pack(anchor="w")
        tk.Label(self.right, text="Чорне перо в режимі pmXor\nпіксель не змінює (a XOR 0 = a).",
                 bg=BG, fg=MUTED, font=UI_S, justify="left").pack(anchor="w", pady=(4, 6))
        make_button(self.right, "Очищення", self.view.clear).pack(fill="x", pady=2)


    def on_click(self, event: tk.Event) -> None:
        x, y = event.x, event.y

        raster = self.view.raster
        pen = self.PEN_COLORS[self.pen_name.get()]
        style = self.style.get()
        mode = self.mode.get()

        if not (0 <= x < raster.w and 0 <= y < raster.h):
            return

        if self.action.get() == 0:  # Прямокутник
            x1, y1, x2, y2 = x - 30, y - 20, x + 30, y + 20
            raster.fill_rect(x1, y1, x2, y2, pen, style)
            raster.outline_rect(x1, y1, x2, y2, pen, mode)
            self.view.refresh()

        elif self.action.get() == 1:  # Еліпс
            x1, y1, x2, y2 = x - 30, y - 20, x + 30, y + 20
            raster.fill_ellipse(x1, y1, x2, y2, pen, style)
            raster.outline_ellipse(x1, y1, x2, y2, pen, mode)
            self.view.refresh()

        elif self.action.get() == 2:  # Напис
            self.view.canvas.create_text(
                x, y,
                text="Привіт!",
                fill=hex_color(pen),
                font=("Arial", 14),
                tags="overlay"
            )

        elif self.action.get() == 3:  # Заливка
            raster.flood_fill(x, y, pen, style)
            self.view.refresh()
# ---------------------------------------------------------------- 7. Додаткове завдання
class FunctionPage(GraphicsPage):
    title = "Додаткове завдання"
    description = ("Графік функції y = f(x) (вираз обчислює інтерпретатор із практичної №10: + - * / ^, "
                   "sin cos sqrt abs ln, pi, e) або параметрична крива за індивідуальним завданням.")
    W, H = 600, 360

    def build(self) -> None:
        self.canvas = tk.Canvas(self.left, width=self.W, height=self.H, bg="white", highlightthickness=1,
                                highlightbackground=BORDER)
        self.canvas.pack()
        self.kind = tk.StringVar(value="function")
        self.expr = tk.StringVar(value="x*sin(x)")
        self.x_from = tk.StringVar(value="-10")
        self.x_to = tk.StringVar(value="10")
        self.curve = tk.StringVar(value=CURVES[0])
        self.size = tk.DoubleVar(value=2.0)
        radio_group(self.right, "Що будувати", self.kind,
                    [("y = f(x)", "function"), ("Крива", "curve")]).pack(fill="x", pady=2)
        tk.Label(self.right, text="f(x) =", bg=BG, fg=DARK, font=UI_B).pack(anchor="w", pady=(6, 0))
        tk.Entry(self.right, textvariable=self.expr, width=24, relief="solid", bd=1, font=UI).pack(anchor="w")
        row = tk.Frame(self.right, bg=BG)
        row.pack(anchor="w", pady=4)
        tk.Label(row, text="x від", bg=BG, font=UI).pack(side="left")
        tk.Entry(row, textvariable=self.x_from, width=6, relief="solid", bd=1, font=UI).pack(side="left", padx=3)
        tk.Label(row, text="до", bg=BG, font=UI).pack(side="left")
        tk.Entry(row, textvariable=self.x_to, width=6, relief="solid", bd=1, font=UI).pack(side="left", padx=3)
        ttk.Combobox(self.right, textvariable=self.curve, values=list(CURVES), state="readonly",
                     width=22).pack(anchor="w", pady=(8, 0))
        tk.Label(self.right, text="Параметр a", bg=BG, fg=DARK, font=UI_B).pack(anchor="w")
        tk.Scale(self.right, from_=0.5, to=5.0, resolution=0.5, orient="horizontal", variable=self.size,
                 bg=BG, highlightthickness=0, length=150).pack(anchor="w")
        make_button(self.right, "Побудувати", self.draw, primary=True).pack(fill="x", pady=(8, 2))
        make_button(self.right, "Очистити", lambda: self.canvas.delete("all")).pack(fill="x", pady=2)

    def draw(self) -> None:
        self.canvas.delete("all")
        try:
            if self.kind.get() == "function":
                self.draw_function()
            else:
                self.draw_curve()
        except ValueError as exc:  # у т.ч. помилки виразу (ExpressionError - нащадок ValueError)
            messagebox.showerror("Графік", str(exc), parent=self)

    def draw_function(self) -> None:
        if build_tree is None:
            raise ValueError("Для побудови графіка за формулою потрібен файл lab10.py поруч із цією програмою.")
        a = float(self.x_from.get().replace(",", "."))
        b = float(self.x_to.get().replace(",", "."))
        if not a < b:
            raise ValueError("Ліва межа x має бути меншою за праву.")
        tree = build_tree(self.expr.get(), True)
        samples = function_samples(lambda x: tree.rezult({"x": x}), a, b, 600)
        values = [y for _x, y in samples if y is not None]
        if not values:
            raise ValueError("Функцію не вдалося обчислити на цьому відрізку.")
        ylo, yhi = robust_range(values)
        view = make_view(a, b, ylo, yhi, self.W, self.H)
        self.draw_axes(view)
        for segment in split_segments(samples, ylo, yhi):
            coords = [v for x, y in segment for v in (view.px(x), view.py(y))]
            self.canvas.create_line(*coords, fill="#c0392b", width=2)

    def draw_curve(self) -> None:
        points = curve_points(self.curve.get(), float(self.size.get()))
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        view = make_view(min(xs), max(xs), min(ys), max(ys), self.W, self.H, equal=True)
        self.draw_axes(view)
        coords = [v for x, y in points for v in (view.px(x), view.py(y))]
        self.canvas.create_line(*coords, fill="#1f6fb2", width=2)

    def draw_axes(self, view: View) -> None:
        c = self.canvas
        bottom, right = view.top + view.height, view.left + view.width
        for t in nice_ticks(view.x0, view.x1, 8):
            x = view.px(t)
            c.create_line(x, view.top, x, bottom, fill="#e3e8e5", dash=(3, 3))
            c.create_text(x, bottom + 12, text=f"{t:g}", font=UI_S, fill="#333")
        for t in nice_ticks(view.y0, view.y1, 6):
            y = view.py(t)
            c.create_line(view.left, y, right, y, fill="#e3e8e5", dash=(3, 3))
            c.create_text(view.left - 8, y, text=f"{t:g}", anchor="e", font=UI_S, fill="#333")
        if view.x0 <= 0 <= view.x1:
            c.create_line(view.px(0), view.top, view.px(0), bottom, fill="#555", width=1.5)
        if view.y0 <= 0 <= view.y1:
            c.create_line(view.left, view.py(0), right, view.py(0), fill="#555", width=1.5)
        c.create_rectangle(view.left, view.top, right, bottom, outline="#999")


# ---------------------------------------------------------------- вікно
class Lab06App(tk.Toplevel):
    PAGES: tuple[type[GraphicsPage], ...] = (PixelPenPage, ShapesPage, LineStylesPage, SinePage,
                                             AnimationPage, BrushPenPage, FunctionPage)

    def __init__(self, master: tk.Misc | None = None) -> None:
        super().__init__(master)
        self.title("Практична робота №6")
        self.geometry("920x640")
        self.minsize(900, 600)
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self.close)

        head = tk.Frame(self, bg=HEADER)
        head.pack(fill="x")
        tk.Label(head, text="ПРАКТИЧНА РОБОТА №6", bg=HEADER, fg="white",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=26, pady=(12, 0))
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(12, 6), background=PANEL, foreground=DARK, font=UI)
        style.map("TNotebook.Tab", background=[("selected", GREEN)], foreground=[("selected", "white")])

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.pages = [page_class(self.notebook) for page_class in self.PAGES]
        for page in self.pages:
            self.notebook.add(page, text=page.title)
        self.notebook.bind("<<NotebookTabChanged>>", self._tab_changed)

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=10, pady=8)
        make_button(bottom, "Закрити вікно", self.close).pack(side="right")

    def _tab_changed(self, _event: object = None) -> None:
        current = self.nametowidget(self.notebook.select())
        for page in self.pages:
            if page is not current:
                page.on_hide()  # зупинити таймер мультиплікації

    def close(self) -> None:
        for page in self.pages:
            page.on_hide()
        self.destroy()


def main() -> None:
    root = tk.Tk()
    root.withdraw()
    win = Lab06App(root)
    win.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
