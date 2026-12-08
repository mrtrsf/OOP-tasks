"""


* Тільки стандартна бібліотека Python (перевірено для Python 3.13) - нічого встановлювати не потрібно.
* Результат - файли SVG: їх можна відкрити в браузері, вставити у Word
  (Вставлення -> Зображення) або зберегти як PNG/PDF із браузера.
* Елементи: прямокутники з градієнтною рамкою, ромби рішень, початок/кінець,
  рожеві примітки, класи (атрибути/методи), стрілки з підписами,
  діаграма послідовностей.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from html import escape
from pathlib import Path

FONT = "Segoe UI, Arial, DejaVu Sans, sans-serif"
BLUE, RED, INK = "#2f4be0", "#e0245e", "#111111"
PILL = "#c9c9c9"
CHAR_W = 8.1  # орієнтовна ширина символу при шрифті 14 px


def _est(text: str, size: float = 14) -> float:
    """Орієнтовна ширина тексту в пікселях (для автоматичного розміру блоків)."""
    return max(len(line) for line in text.split("\n")) * CHAR_W * size / 14


@dataclass
class Node:
    kind: str
    cx: float
    cy: float
    w: float
    h: float

    @property
    def left(self) -> float:
        return self.cx - self.w / 2

    @property
    def right(self) -> float:
        return self.cx + self.w / 2

    @property
    def top(self) -> float:
        return self.cy - self.h / 2

    @property
    def bottom(self) -> float:
        return self.cy + self.h / 2

    def anchor(self, side: str, off: float = 0.0) -> tuple[float, float]:
        """Точка прикріплення стрілки: top/bottom/left/right зі зсувом off."""
        return {
            "top": (self.cx + off, self.top),
            "bottom": (self.cx + off, self.bottom),
            "left": (self.left, self.cy + off),
            "right": (self.right, self.cy + off),
        }[side]


class Diagram:
    def __init__(self, margin: float = 40, grid: bool = True) -> None:
        self.parts: list[str] = []
        self.margin = margin
        self.grid = grid
        self.maxx = 0.0
        self.maxy = 0.0

    # ---------- службове ----------
    def _b(self, x: float, y: float) -> None:
        self.maxx = max(self.maxx, x)
        self.maxy = max(self.maxy, y)

    def text(self, x: float, y: float, text: str, size: float = 14,
             anchor: str = "middle", weight: str = "normal",
             style: str = "normal", fill: str = INK, halo: bool = False) -> None:
        lines = text.split("\n")
        lh = size * 1.32
        y0 = y - (len(lines) - 1) * lh / 2
        halo_attr = ' stroke="#ffffff" stroke-width="5" paint-order="stroke"' if halo else ""
        spans = "".join(
            f'<tspan x="{x:.1f}" y="{y0 + i * lh + size * 0.35:.1f}">{escape(line)}</tspan>'
            for i, line in enumerate(lines)
        )
        self.parts.append(
            f'<text font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}"{halo_attr}>{spans}</text>'
        )

    # ---------- вузли ----------
    def box(self, cx: float, cy: float, text: str, w: float | None = None,
            h: float | None = None, fill: str = "#ffffff", stroke: str = "url(#g)",
            sw: float = 2.4, size: float = 14) -> Node:
        lines = text.split("\n")
        w = w or _est(text, size) + 40
        h = h or max(46, len(lines) * 19 + 22)
        n = Node("box", cx, cy, w, h)
        self.parts.append(
            f'<rect x="{n.left:.1f}" y="{n.top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="4" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
        self.text(cx, cy, text, size)
        self._b(n.right, n.bottom)
        return n

    def note(self, cx: float, cy: float, text: str, w: float | None = None,
             h: float | None = None) -> Node:
        """Рожева примітка, як у зразку."""
        return self.box(cx, cy, text, w, h, fill="#ff85f0", stroke="#3b3bd6", sw=2)

    def diamond(self, cx: float, cy: float, text: str, w: float | None = None,
                h: float | None = None) -> Node:
        w = w or _est(text) + 80
        h = h or 100
        n = Node("diamond", cx, cy, w, h)
        pts = f"{cx},{n.top} {n.right},{cy} {cx},{n.bottom} {n.left},{cy}"
        self.parts.append(
            f'<polygon points="{pts}" fill="#ffffff" stroke="url(#g)" stroke-width="2.4"/>'
        )
        self.text(cx, cy, text)
        self._b(n.right, n.bottom)
        return n

    def start(self, cx: float, cy: float) -> Node:
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="13" fill="{INK}"/>')
        self._b(cx + 13, cy + 13)
        return Node("start", cx, cy, 26, 26)

    def end(self, cx: float, cy: float) -> Node:
        self.parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="16" fill="#fff" stroke="{INK}" stroke-width="2"/>'
            f'<circle cx="{cx}" cy="{cy}" r="9" fill="{INK}"/>'
        )
        self._b(cx + 16, cy + 16)
        return Node("end", cx, cy, 32, 32)

    def state(self, cx: float, cy: float, name: str, actions: list[str], w: float = 330) -> Node:
        """Стан UML: ім’я зверху, нижче - внутрішні дії (вхід / дія / вихід)."""
        head = 38
        h = head + len(actions) * 19 + 14
        n = Node("state", cx, cy, w, h)
        self.parts.append(
            f'<rect x="{n.left:.1f}" y="{n.top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="12" '
            f'fill="#ffffff" stroke="url(#g)" stroke-width="2.4"/>'
            f'<line x1="{n.left:.1f}" y1="{n.top + head:.1f}" x2="{n.right:.1f}" y2="{n.top + head:.1f}" '
            f'stroke="#8a8fd8" stroke-width="1.5"/>'
        )
        self.text(cx, n.top + head / 2, name, 15, weight="bold")
        for i, line in enumerate(actions):
            self.text(n.left + 14, n.top + head + 16 + i * 19, line, 12, anchor="start")
        self._b(n.right, n.bottom)
        return n


    def klass(self, cx: float, top: float, name: str, attrs: list[str],
              methods: list[str], w: float = 270, abstract: bool = False) -> Node:
        head = 56 if abstract else 40
        ah = len(attrs) * 19 + 16
        mh = len(methods) * 19 + 16
        h = head + ah + mh
        n = Node("class", cx, top + h / 2, w, h)
        self.parts.append(
            f'<rect x="{n.left:.1f}" y="{top:.1f}" width="{w}" height="{h}" rx="4" '
            f'fill="#fff" stroke="url(#g)" stroke-width="2.4"/>'
            f'<line x1="{n.left}" y1="{top + head}" x2="{n.right}" y2="{top + head}" stroke="#8a8fd8" stroke-width="1.5"/>'
            f'<line x1="{n.left}" y1="{top + head + ah}" x2="{n.right}" y2="{top + head + ah}" stroke="#8a8fd8" stroke-width="1.5"/>'
        )
        if abstract:
            self.text(cx, top + 16, "«abstract»", 12, style="italic")
            self.text(cx, top + 38, name, 15, weight="bold", style="italic")
        else:
            self.text(cx, top + 21, name, 15, weight="bold")
        for i, line in enumerate(attrs):
            self.text(n.left + 14, top + head + 16 + i * 19, line, 13, anchor="start")
        for i, line in enumerate(methods):
            self.text(n.left + 14, top + head + ah + 16 + i * 19, line, 13, anchor="start")
        self._b(n.right, n.bottom)
        return n

    # ---------- стрілки ----------
    @staticmethod
    def _unit(p: tuple[float, float], q: tuple[float, float]) -> tuple[float, float]:
        dx, dy = q[0] - p[0], q[1] - p[1]
        d = math.hypot(dx, dy) or 1.0
        return dx / d, dy / d

    def _head(self, tip: tuple[float, float], d: tuple[float, float], kind: str) -> None:
        """Наконечник у точці tip; d - одиничний напрям руху до tip."""
        nx, ny = -d[1], d[0]
        x, y = tip
        if kind == "arrow":
            L, W = 13, 6
            pts = [(x, y), (x - d[0] * L + nx * W, y - d[1] * L + ny * W),
                   (x - d[0] * L - nx * W, y - d[1] * L - ny * W)]
            fill = INK
        elif kind == "tri":
            L, W = 18, 9
            pts = [(x, y), (x - d[0] * L + nx * W, y - d[1] * L + ny * W),
                   (x - d[0] * L - nx * W, y - d[1] * L - ny * W)]
            fill = "#ffffff"
        else:  # dia_fill / dia_open
            L, W = 24, 8
            pts = [(x, y), (x - d[0] * L / 2 + nx * W, y - d[1] * L / 2 + ny * W),
                   (x - d[0] * L, y - d[1] * L),
                   (x - d[0] * L / 2 - nx * W, y - d[1] * L / 2 - ny * W)]
            fill = INK if kind == "dia_fill" else "#ffffff"
        s = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        self.parts.append(f'<polygon points="{s}" fill="{fill}" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')

    _HEAD_LEN = {"arrow": 12, "tri": 18, "dia_fill": 24, "dia_open": 24, None: 0}

    def edge(self, a: Node, b: Node, label: str | None = None, a_side: str = "bottom",
             b_side: str = "top", a_off: float = 0, b_off: float = 0,
             via: list[tuple[float, float]] | None = None, bend: float | None = None,
             straight: bool = False, dashed: bool = False, end: str | None = "arrow",
             start: str | None = None, label_at: float = 0.5,
             label_seg: int | None = None) -> None:
        p0 = a.anchor(a_side, a_off)
        p1 = b.anchor(b_side, b_off)
        vert = lambda s: s in ("top", "bottom")  # noqa: E731
        if straight:
            mid: list[tuple[float, float]] = []
        elif via is not None:
            mid = list(via)
        elif vert(a_side) and vert(b_side):
            if abs(p0[0] - p1[0]) < 1:
                mid = []
            else:
                my = bend if bend is not None else (p0[1] + p1[1]) / 2
                mid = [(p0[0], my), (p1[0], my)]
        elif not vert(a_side) and not vert(b_side):
            if abs(p0[1] - p1[1]) < 1:
                mid = []
            else:
                mx = bend if bend is not None else (p0[0] + p1[0]) / 2
                mid = [(mx, p0[1]), (mx, p1[1])]
        elif vert(a_side):
            mid = [(p0[0], p1[1])]
        else:
            mid = [(p1[0], p0[1])]
        pts = [p0] + mid + [p1]

        d_end = self._unit(pts[-2], pts[-1])
        d_start = self._unit(pts[1], pts[0])
        line = list(pts)
        le, ls = self._HEAD_LEN[end], self._HEAD_LEN[start]
        line[-1] = (pts[-1][0] - d_end[0] * (le - 1), pts[-1][1] - d_end[1] * (le - 1)) if le else pts[-1]
        line[0] = (pts[0][0] - d_start[0] * (ls - 1), pts[0][1] - d_start[1] * (ls - 1)) if ls else pts[0]
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        path = " ".join(f"{x:.1f},{y:.1f}" for x, y in line)
        self.parts.append(
            f'<polyline points="{path}" fill="none" stroke="{INK}" stroke-width="2" '
            f'stroke-linejoin="round"{dash}/>'
        )
        if end:
            self._head(pts[-1], d_end, end)
        if start:
            self._head(pts[0], d_start, start)
        for x, y in pts:
            self._b(x, y)
        if label:
            segs = list(zip(pts[:-1], pts[1:]))
            if label_seg is None:
                (x0, y0), (x1, y1) = max(segs, key=lambda s: math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]))
            else:
                (x0, y0), (x1, y1) = segs[label_seg]
            self.pill((x0 + (x1 - x0) * label_at), (y0 + (y1 - y0) * label_at), label)

    def pill(self, x: float, y: float, label: str, size: float = 12) -> None:
        w = _est(label, size) * 0.82 + 14
        self.parts.append(
            f'<rect x="{x - w / 2:.1f}" y="{y - 11:.1f}" width="{w:.1f}" height="22" rx="2" fill="{PILL}"/>'
        )
        self.text(x, y, label, size)

    # ---------- вивід ----------
    def svg(self) -> str:
        w = math.ceil(self.maxx + self.margin)
        h = math.ceil(self.maxy + self.margin)
        grid = ""
        if self.grid:
            d = "".join(
                f"M{x} {y - 4}v8M{x - 4} {y}h8"
                for x in range(20, w, 40) for y in range(20, h, 40)
            )
            grid = f'<path d="{d}" stroke="#cfe6ea" stroke-width="1.6" fill="none"/>'
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{RED}"/>'
            f'</linearGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>{grid}'
            + "".join(self.parts) + "</svg>"
        )

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.svg(), encoding="utf-8")
        return path


def sequence_diagram(participants: list[str],
                     messages: list[tuple[str, str, str, bool]],
                     col_w: float = 250, row_h: float = 58) -> Diagram:
    """
    Діаграма послідовностей.
    participants - імена життєвих ліній зліва направо;
    messages     - (від, до, текст, пунктир?); пунктир - відповідь.
    """
    d = Diagram()
    xs = {name: 110 + i * col_w for i, name in enumerate(participants)}
    top, head_h, head_w = 30, 54, min(col_w - 50, 190)
    bottom = top + head_h + 50 + len(messages) * row_h + 10
    for name, x in xs.items():
        d.parts.append(
            f'<line x1="{x}" y1="{top + head_h}" x2="{x}" y2="{bottom}" stroke="#b4b9c2" stroke-width="1.6"/>'
            f'<rect x="{x - head_w / 2}" y="{top}" width="{head_w}" height="{head_h}" rx="9" '
            f'fill="#fff" stroke="#9aa0a6" stroke-width="1.6"/>'
        )
        d.text(x, top + head_h / 2, name, 14)
        d._b(x + head_w / 2, bottom)
    for i, (src, dst, label, dashed) in enumerate(messages):
        y = top + head_h + 55 + i * row_h
        x0, x1 = xs[src], xs[dst]
        direction = 1 if x1 > x0 else -1
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        d.parts.append(
            f'<line x1="{x0}" y1="{y}" x2="{x1 - direction * 11}" y2="{y}" stroke="{INK}" '
            f'stroke-width="2"{dash}/>'
        )
        d._head((x1, y), (direction, 0.0), "arrow")
        d.text((x0 + x1) / 2, y - 12, label, 13, halo=True)
    return d
