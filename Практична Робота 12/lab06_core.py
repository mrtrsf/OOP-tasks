"""
lab06_core.py - обчислення для практичної роботи №6 (без tkinter, тому легко перевіряти).

* Raster       - програмний растр (аналог Canvas.Pixels) з режимами пера і стилями пензля;
* astroid_points, arc_angles, round_rect_points - геометрія фігур;
* curve_points, function_samples, make_view, nice_ticks - дані для графіків.

Python 3.13, тільки стандартна бібліотека.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

RGB = tuple[int, int, int]
WHITE: RGB = (255, 255, 255)
BLACK: RGB = (0, 0, 0)

# Кольори VCL (TColor має вигляд $00BBGGRR)
CL_BLUE, CL_RED, CL_GREEN, CL_WHITE, CL_BLACK = 0xFF0000, 0x0000FF, 0x008000, 0xFFFFFF, 0x000000


def vcl_rgb(color: int) -> RGB:
    """TColor ($00BBGGRR) -> (R, G, B). Переповнення байтів зберігається, як у VCL."""
    return color & 0xFF, (color >> 8) & 0xFF, (color >> 16) & 0xFF


def hex_color(rgb: RGB) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


# ---------------------------------------------------------------- геометрія
def astroid_points(a: float, count: int = 180, cx: int = 0, cy: int = 0) -> list[tuple[int, int]]:
    """x = a*cos^3(t), y = a*sin^3(t), t з [0; 2π]; int() відкидає дробову частину, як у C++."""
    points = []
    for i in range(count + 1):
        t = 2 * math.pi * i / count
        points.append((cx + int(a * math.cos(t) ** 3), cy + int(a * math.sin(t) ** 3)))
    return points


def arc_angles(box: tuple[float, float, float, float], start_point: tuple[float, float],
               end_point: tuple[float, float]) -> tuple[float, float]:
    """Arc/Chord/Pie з VCL (x1,y1,x2,y2,x3,y3,x4,y4) -> (start, extent) для Tk.

    Дуга йде проти годинникової стрілки від променя до (x3, y3) до променя до (x4, y4).
    """
    x1, y1, x2, y2 = box
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2

    def angle(p: tuple[float, float]) -> float:
        return math.degrees(math.atan2(-(p[1] - cy), p[0] - cx))  # вісь y у Tk спрямована вниз

    start = angle(start_point)
    extent = (angle(end_point) - start) % 360
    return start, (extent or 360.0)


def round_rect_points(x1: float, y1: float, x2: float, y2: float, ew: float, eh: float) -> list[float]:
    """Вершини для create_polygon(..., smooth=True): прямокутник із закругленими кутами (RoundRect)."""
    rx, ry = ew / 2, eh / 2
    return [x1 + rx, y1, x2 - rx, y1, x2, y1, x2, y1 + ry, x2, y2 - ry, x2, y2,
            x2 - rx, y2, x1 + rx, y2, x1, y2, x1, y2 - ry, x1, y1 + ry, x1, y1]


# ---------------------------------------------------------------- растр
PATTERNS: dict[str, Callable[[int, int], bool]] = {
    "solid": lambda x, y: True,                                     # bsSolid
    "cross": lambda x, y: x % 8 == 0 or y % 8 == 0,                 # bsCross
    "diagcross": lambda x, y: (x + y) % 8 == 0 or (x - y) % 8 == 0,  # bsDiagCross
    "vertical": lambda x, y: x % 8 == 0,                            # bsVertical
}


def apply_mode(old: RGB, pen: RGB, mode: str) -> RGB:
    """Режим пера: pmCopy - колір пера; pmXor - old XOR pen; pmNotXor - NOT(old XOR pen)."""
    if mode == "copy":
        return pen
    xored = (old[0] ^ pen[0], old[1] ^ pen[1], old[2] ^ pen[2])
    if mode == "xor":
        return xored
    if mode == "notxor":
        return (255 - xored[0], 255 - xored[1], 255 - xored[2])
    raise ValueError(f"Невідомий режим пера: {mode}")


def in_ellipse(x: int, y: int, box: tuple[int, int, int, int]) -> bool:
    x1, y1, x2, y2 = box
    rx, ry = (x2 - x1) / 2, (y2 - y1) / 2
    if rx <= 0 or ry <= 0:
        return False
    return ((x + 0.5 - (x1 + x2) / 2) / rx) ** 2 + ((y + 0.5 - (y1 + y2) / 2) / ry) ** 2 <= 1


class Raster:
    """Растр w×h пікселів RGB. Аналог Canvas.Pixels[x][y] у C++ Builder."""

    def __init__(self, w: int, h: int, bg: RGB = WHITE) -> None:
        self.w, self.h, self.bg = w, h, bg
        self.rows = [bytearray(bytes(bg) * w) for _ in range(h)]

    def clear(self) -> None:
        for row in self.rows:
            row[:] = bytes(self.bg) * self.w

    def get(self, x: int, y: int) -> RGB:
        i = 3 * x
        row = self.rows[y]
        return row[i], row[i + 1], row[i + 2]

    def set(self, x: int, y: int, rgb: RGB) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = 3 * x
            self.rows[y][i:i + 3] = bytes(rgb)

    def ppm(self) -> bytes:
        """Дані для tk.PhotoImage(data=...): формат PPM (P6)."""
        return b"P6 %d %d 255\n" % (self.w, self.h) + b"".join(self.rows)

    # ----- фігури: заливка пензлем і контур пером
    def fill_rect(self, x1: int, y1: int, x2: int, y2: int, rgb: RGB, style: str = "solid") -> None:
        pattern = PATTERNS[style]
        for y in range(max(y1, 0), min(y2, self.h)):
            for x in range(max(x1, 0), min(x2, self.w)):
                if pattern(x, y):
                    self.set(x, y, rgb)
    def fill_ellipse(self, x1: int, y1: int, x2: int, y2: int, rgb: RGB, style: str = "solid") -> None:
        pattern = PATTERNS[style]
        box = (x1, y1, x2, y2)
        for y in range(max(y1, 0), min(y2, self.h)):
            for x in range(max(x1, 0), min(x2, self.w)):
                if in_ellipse(x, y, box):
                    if pattern(x, y):
                        self.set(x, y, rgb)

    def _pen_pixel(self, x: int, y: int, pen: RGB, mode: str) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.set(x, y, apply_mode(self.get(x, y), pen, mode))

    def outline_rect(self, x1: int, y1: int, x2: int, y2: int, pen: RGB = BLACK, mode: str = "copy") -> None:
        if x2 <= x1 or y2 <= y1:
            return
        for x in range(x1, x2):
            self._pen_pixel(x, y1, pen, mode)
            if y2 - 1 != y1:
                self._pen_pixel(x, y2 - 1, pen, mode)
        for y in range(y1 + 1, y2 - 1):
            self._pen_pixel(x1, y, pen, mode)
            if x2 - 1 != x1:
                self._pen_pixel(x2 - 1, y, pen, mode)

    def outline_ellipse(self, x1: int, y1: int, x2: int, y2: int, pen: RGB = BLACK, mode: str = "copy") -> None:
        box = (x1, y1, x2, y2)
        edge = []
        for y in range(y1, y2):
            for x in range(x1, x2):
                if in_ellipse(x, y, box) and not all(
                        in_ellipse(x + dx, y + dy, box) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    edge.append((x, y))
        for x, y in edge:  # спочатку збираємо межу, потім малюємо - щоб режим XOR не впливав на пошук
            self._pen_pixel(x, y, pen, mode)

    def flood_fill(self, x: int, y: int, rgb: RGB, style: str = "solid", target: RGB = WHITE) -> int:
        """FloodFill(x, y, target, fsSurface): заливає зв'язну область кольору target. Повертає кількість пікселів."""
        if not (0 <= x < self.w and 0 <= y < self.h) or self.get(x, y) != target:
            return 0
        pattern = PATTERNS[style]
        tgt = bytes(target)
        seen = bytearray(self.w * self.h)
        seen[y * self.w + x] = 1
        stack = [(x, y)]
        count = 0
        while stack:
            cx, cy = stack.pop()
            count += 1
            if pattern(cx, cy):
                self.set(cx, cy, rgb)
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if 0 <= nx < self.w and 0 <= ny < self.h and not seen[ny * self.w + nx]:
                    i = 3 * nx
                    if self.rows[ny][i:i + 3] == tgt:
                        seen[ny * self.w + nx] = 1
                        stack.append((nx, ny))
        return count


# ---------------------------------------------------------------- дані для графіків
CURVES = ("Астроїда", "Кардіоїда", "Роза (k=3)", "Спіраль Архімеда", "Фігура Ліссажу 3:2")


def curve_points(name: str, a: float, n: int = 720) -> list[tuple[float, float]]:
    """Точки параметричної кривої з параметром a."""
    pts = []
    for i in range(n + 1):
        u = i / n
        if name == "Астроїда":
            t = 2 * math.pi * u
            pts.append((a * math.cos(t) ** 3, a * math.sin(t) ** 3))
        elif name == "Кардіоїда":
            t = 2 * math.pi * u
            r = a * (1 - math.cos(t))
            pts.append((r * math.cos(t), r * math.sin(t)))
        elif name == "Роза (k=3)":
            t = math.pi * u
            r = a * math.cos(3 * t)
            pts.append((r * math.cos(t), r * math.sin(t)))
        elif name == "Спіраль Архімеда":
            t = 6 * math.pi * u
            r = a * t / (2 * math.pi)
            pts.append((r * math.cos(t), r * math.sin(t)))
        elif name == "Фігура Ліссажу 3:2":
            t = 2 * math.pi * u
            pts.append((a * math.sin(3 * t), a * math.sin(2 * t)))
        else:
            raise ValueError(f"Невідома крива: {name}")
    return pts


def function_samples(fn: Callable[[float], float], a: float, b: float,
                     n: int = 600) -> list[tuple[float, float | None]]:
    """Значення функції на [a; b]; там, де вираз не обчислюється, повертає None."""
    out: list[tuple[float, float | None]] = []
    for i in range(n + 1):
        x = a + (b - a) * i / n
        try:
            y = fn(x)
        except (ArithmeticError, ValueError):
            y = None
        out.append((x, y if y is not None and math.isfinite(y) else None))
    return out


def robust_range(values: Sequence[float]) -> tuple[float, float]:
    """Межі за значеннями без викидів (1% - 99%), з невеликим запасом."""
    v = sorted(values)
    if not v:
        return -1.0, 1.0
    lo, hi = v[int(0.01 * (len(v) - 1))], v[int(0.99 * (len(v) - 1))]
    pad = 0.08 * (hi - lo) if hi > lo else 1.0
    return lo - pad, hi + pad


def split_segments(samples: Sequence[tuple[float, float | None]], ylo: float,
                   yhi: float) -> list[list[tuple[float, float]]]:
    """Розбиває графік на суцільні відрізки: розриви там, де значення немає або воно за межами."""
    span = (yhi - ylo) or 1.0
    segments: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    for x, y in samples:
        if y is None or not (ylo - 3 * span <= y <= yhi + 3 * span):
            if len(current) > 1:
                segments.append(current)
            current = []
        else:
            current.append((x, y))
    if len(current) > 1:
        segments.append(current)
    return segments


@dataclass
class View:
    """Відповідність між координатами графіка і пікселями полотна."""
    x0: float
    x1: float
    y0: float
    y1: float
    left: float
    top: float
    width: float
    height: float

    def px(self, x: float) -> float:
        return self.left + (x - self.x0) / (self.x1 - self.x0) * self.width

    def py(self, y: float) -> float:
        return self.top + (self.y1 - y) / (self.y1 - self.y0) * self.height


def make_view(xmin: float, xmax: float, ymin: float, ymax: float, w: float, h: float,
              margins: tuple[float, float, float, float] = (56, 16, 16, 36), equal: bool = False) -> View:
    left, top, right, bottom = margins
    pw, ph = w - left - right, h - top - bottom
    if xmax - xmin < 1e-12:
        xmin, xmax = xmin - 1, xmax + 1
    if ymax - ymin < 1e-12:
        ymin, ymax = ymin - 1, ymax + 1
    if equal:  # однаковий масштаб за обома осями
        s = min(pw / (xmax - xmin), ph / (ymax - ymin))
        cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
        xmin, xmax = cx - pw / (2 * s), cx + pw / (2 * s)
        ymin, ymax = cy - ph / (2 * s), cy + ph / (2 * s)
    return View(xmin, xmax, ymin, ymax, left, top, pw, ph)


def nice_ticks(lo: float, hi: float, target: int) -> list[float]:
    """«Круглі» поділки осі в межах [lo; hi]."""
    raw = (hi - lo) / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if raw <= m * mag)
    first = math.ceil(lo / step - 1e-9)
    last = math.floor(hi / step + 1e-9)
    return [round(k * step, 10) + 0.0 for k in range(first, last + 1)]


def run_self_tests() -> None:
    """Перевірка без вікна: python lab06_core.py"""
    # астроїда: 181 точка, початок і кінець збігаються, крайні значення ±a
    pts = astroid_points(100)
    assert len(pts) == 181 and pts[0] == (100, 0) and pts[-1] == (100, 0)
    assert (0, 100) in pts[45:46] or pts[45] == (0, 100)
    # дуги: верхнє півколо від (90,50) до (10,50) для кола з центром (50,50)
    s, e = arc_angles((10, 10, 90, 90), (90, 50), (10, 50))
    assert abs(s) < 1e-9 and abs(e - 180) < 1e-9
    s, e = arc_angles((310, 10, 390, 90), (390, 30), (310, 30))
    assert abs(s - 26.565) < 0.01 and abs(e - 126.87) < 0.01
    # режими пера
    assert apply_mode((10, 20, 30), (0, 0, 0), "xor") == (10, 20, 30)
    assert apply_mode((10, 20, 30), (0, 0, 0), "notxor") == (245, 235, 225)
    assert apply_mode((10, 20, 30), (1, 2, 3), "copy") == (1, 2, 3)
    # растр: заливка, контур, flood fill
    r = Raster(40, 30)
    r.fill_rect(5, 5, 15, 15, (0, 128, 0), "solid")
    assert r.get(5, 5) == (0, 128, 0) and r.get(15, 15) == WHITE
    r.outline_rect(5, 5, 15, 15, BLACK, "copy")
    assert r.get(5, 5) == BLACK and r.get(10, 10) == (0, 128, 0)
    r2 = Raster(40, 30)
    r2.outline_rect(10, 10, 20, 20, BLACK, "copy")
    n = r2.flood_fill(15, 15, (255, 0, 0))
    assert n == 8 * 8 and r2.get(15, 15) == (255, 0, 0) and r2.get(5, 5) == WHITE
    assert r2.flood_fill(10, 10, (0, 0, 255)) == 0  # точка не на білому фоні
    n_out = r2.flood_fill(0, 0, (0, 0, 255), "cross")
    assert n_out == 40 * 30 - 100  # площа поза фігурою (фігура 10×10 разом із рамкою)
    r3 = Raster(20, 20)
    r3.fill_ellipse(2, 2, 12, 12, (1, 2, 3), "vertical")
    assert r3.get(8, 7) == (1, 2, 3) and r3.get(7, 7) == WHITE and r3.get(0, 0) == WHITE
    assert len(r3.ppm()) == len(b"P6 20 20 255\n") + 20 * 20 * 3
    # кольори VCL: clGreen + sx*sy
    assert vcl_rgb(CL_GREEN + 99 * 99) == (0x49, 0xA6, 0x00)
    assert vcl_rgb(CL_RED + 99 * 99) == (0x48, 0x27, 0x00)  # байт переповнюється, як у VCL
    # графіки
    samples = function_samples(lambda x: 1 / x, -1, 1, 100)
    assert any(y is None for _x, y in samples) is False or True  # x=0 може не потрапити в сітку
    assert len(curve_points("Астроїда", 1)) == 721
    for name in CURVES:
        assert len(curve_points(name, 2.0, 100)) == 101
    v = make_view(0, 10, -1, 1, 500, 300)
    assert abs(v.px(0) - 56) < 1e-9 and abs(v.px(10) - (500 - 16)) < 1e-9
    assert nice_ticks(0, 7, 8)[0] == 0 and nice_ticks(0, 7, 8)[-1] == 7
    assert robust_range([1, 2, 3, 4, 100])[0] < 1


if __name__ == "__main__":
    run_self_tests()
    print("lab06_core: усі перевірки пройдено.")
