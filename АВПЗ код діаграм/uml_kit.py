"""UML/SVG primitives in the style of the project's original uml_kit.py.

The API keeps the explicit, coordinate-based workflow used in
build_lab14_diagrams.py: create a Diagram, add boxes/classes, connect returned
Node objects with edge(), then save SVG files.  It uses only the Python
standard library.

Notation follows the supplied Umbrello UML Modeller handbook:
- class boxes: name / attributes / operations compartments;
- visibility: + public, # protected, - private;
- generalization: hollow triangle pointing to the base class;
- composition / aggregation: filled / hollow diamond at the whole end;
- use cases: actors, ellipses and a system boundary;
- activity/state: initial/final nodes, actions, decisions and transitions;
- ER: entities with attribute compartments and labelled key constraints.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Iterable, Sequence

FONT = "Segoe UI, Arial, DejaVu Sans, sans-serif"
BLUE, RED, INK = "#2f4be0", "#e0245e", "#111111"
PILL = "#c9c9c9"
CHAR_W = 8.1


def _est(text: str, size: float = 14) -> float:
    """Approximate text width for automatically sized diagram blocks."""
    rows = str(text).split("\n") or [""]
    return max(len(line) for line in rows) * CHAR_W * size / 14


@dataclass
class Node:
    """A positioned diagram element; connectors attach to its four sides."""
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
        """Return top/bottom/left/right anchor with an optional offset."""
        anchors = {
            "top": (self.cx + off, self.top),
            "bottom": (self.cx + off, self.bottom),
            "left": (self.left, self.cy + off),
            "right": (self.right, self.cy + off),
        }
        try:
            return anchors[side]
        except KeyError as exc:
            raise ValueError(f"Невідома сторона якоря: {side}") from exc


class Diagram:
    """SVG canvas with explicit UML primitives and automatic page bounds."""

    def __init__(self, margin: float = 48, grid: bool = True, title: str = "") -> None:
        self.parts: list[str] = []
        self.margin = margin
        self.grid = grid
        self.maxx = 0.0
        self.maxy = 0.0
        self.minx = 0.0
        self.miny = 0.0
        self.title = title
        if title:
            self.heading(title)

    # ---------- службове ----------
    def _b(self, x: float, y: float) -> None:
        self.maxx = max(self.maxx, x)
        self.maxy = max(self.maxy, y)

    def _min(self, x: float, y: float) -> None:
        self.minx = min(self.minx, x)
        self.miny = min(self.miny, y)

    def heading(self, title: str, subtitle: str = "") -> None:
        self.text(40, 24, title, 19, anchor="start", weight="bold", fill=INK)
        if subtitle:
            self.text(40, 49, subtitle, 11, anchor="start", fill="#555555")
        self._b(50, 62)

    def text(
        self, x: float, y: float, text: str, size: float = 14,
        anchor: str = "middle", weight: str = "normal", style: str = "normal",
        fill: str = INK, halo: bool = False,
    ) -> None:
        rows = str(text).split("\n")
        line_height = size * 1.32
        y0 = y - (len(rows) - 1) * line_height / 2
        halo_attr = ' stroke="#ffffff" stroke-width="5" paint-order="stroke"' if halo else ""
        spans = "".join(
            f'<tspan x="{x:.1f}" y="{y0 + i * line_height + size * 0.35:.1f}">{escape(row)}</tspan>'
            for i, row in enumerate(rows)
        )
        self.parts.append(
            f'<text font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}"{halo_attr}>{spans}</text>'
        )
        estimated_h = max(size, len(rows) * line_height)
        self._b(x + _est(str(text), size) / 2, y + estimated_h / 2)
        self._min(x - _est(str(text), size) / 2, y - estimated_h / 2)

    # ---------- вузли ----------
    def box(
        self, cx: float, cy: float, text: str, w: float | None = None,
        h: float | None = None, fill: str = "#ffffff", stroke: str = "url(#g)",
        sw: float = 2.4, size: float = 14, radius: float = 4,
    ) -> Node:
        rows = str(text).split("\n")
        w = w or _est(text, size) + 40
        h = h or max(46, len(rows) * 19 + 22)
        n = Node("box", cx, cy, w, h)
        self.parts.append(
            f'<rect x="{n.left:.1f}" y="{n.top:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
        self.text(cx, cy, text, size)
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def note(self, cx: float, cy: float, text: str, w: float | None = None,
             h: float | None = None) -> Node:
        """UML note with the folded upper-right corner and pink project accent."""
        rows = str(text).split("\n")
        w = w or _est(text, 12) + 42
        h = h or max(58, len(rows) * 18 + 28)
        fold = min(22.0, h / 4, w / 8)
        n = Node("note", cx, cy, w, h)
        points = (
            f"{n.left:.1f},{n.top:.1f} {n.right-fold:.1f},{n.top:.1f} "
            f"{n.right:.1f},{n.top+fold:.1f} {n.right:.1f},{n.bottom:.1f} "
            f"{n.left:.1f},{n.bottom:.1f}"
        )
        self.parts.append(
            f'<polygon points="{points}" fill="#ff85f0" stroke="#3b3bd6" stroke-width="2"/>'
            f'<polyline points="{n.right-fold:.1f},{n.top:.1f} {n.right-fold:.1f},{n.top+fold:.1f} '
            f'{n.right:.1f},{n.top+fold:.1f}" fill="none" stroke="#3b3bd6" stroke-width="1.6"/>'
        )
        self.text(cx - fold / 2, cy + 2, text, 12)
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def diamond(self, cx: float, cy: float, text: str, w: float | None = None,
                h: float | None = None) -> Node:
        w = w or _est(text) + 80
        h = h or 94
        n = Node("diamond", cx, cy, w, h)
        pts = f"{cx},{n.top} {n.right},{cy} {cx},{n.bottom} {n.left},{cy}"
        self.parts.append(
            f'<polygon points="{pts}" fill="#ffffff" stroke="url(#g)" stroke-width="2.4"/>'
        )
        self.text(cx, cy, text, 13)
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def start(self, cx: float, cy: float) -> Node:
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="13" fill="{INK}"/>')
        self._b(cx + 13, cy + 13)
        self._min(cx - 13, cy - 13)
        return Node("start", cx, cy, 26, 26)

    def end(self, cx: float, cy: float) -> Node:
        self.parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="16" fill="#fff" stroke="{INK}" stroke-width="2"/>'
            f'<circle cx="{cx}" cy="{cy}" r="9" fill="{INK}"/>'
        )
        self._b(cx + 16, cy + 16)
        self._min(cx - 16, cy - 16)
        return Node("end", cx, cy, 32, 32)

    def state(self, cx: float, cy: float, name: str, actions: list[str] | None = None,
              w: float = 330) -> Node:
        """Rounded UML state with optional entry/do/exit text compartment."""
        actions = actions or []
        head = 38
        h = head + len(actions) * 19 + 14
        n = Node("state", cx, cy, w, h)
        self.parts.append(
            f'<rect x="{n.left:.1f}" y="{n.top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="12" '
            f'fill="#fff" stroke="url(#g)" stroke-width="2.4"/>'
            f'<line x1="{n.left:.1f}" y1="{n.top + head:.1f}" x2="{n.right:.1f}" '
            f'y2="{n.top + head:.1f}" stroke="#8a8fd8" stroke-width="1.5"/>'
        )
        self.text(cx, n.top + head / 2, name, 15, weight="bold")
        for i, line in enumerate(actions):
            self.text(n.left + 14, n.top + head + 16 + i * 19, line, 12, anchor="start")
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def klass(
        self, cx: float, top: float, name: str, attrs: list[str] | None = None,
        methods: list[str] | None = None, w: float = 270, abstract: bool = False,
        stereotype: str | None = None,
    ) -> Node:
        """UML class with name, attributes and operations compartments."""
        attrs = attrs or []
        methods = methods or []
        head = 56 if abstract or stereotype else 40
        attr_h = max(24, len(attrs) * 19 + 16)
        method_h = max(24, len(methods) * 19 + 16)
        h = head + attr_h + method_h
        n = Node("class", cx, top + h / 2, w, h)
        self.parts.append(
            f'<rect x="{n.left:.1f}" y="{top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="4" '
            f'fill="#fff" stroke="url(#g)" stroke-width="2.4"/>'
            f'<line x1="{n.left:.1f}" y1="{top + head:.1f}" x2="{n.right:.1f}" '
            f'y2="{top + head:.1f}" stroke="#8a8fd8" stroke-width="1.5"/>'
            f'<line x1="{n.left:.1f}" y1="{top + head + attr_h:.1f}" x2="{n.right:.1f}" '
            f'y2="{top + head + attr_h:.1f}" stroke="#8a8fd8" stroke-width="1.5"/>'
        )
        if stereotype:
            self.text(cx, top + 14, f"«{stereotype}»", 11, style="italic")
            self.text(cx, top + 38, name, 15, weight="bold", style="italic" if abstract else "normal")
        elif abstract:
            self.text(cx, top + 16, "«abstract»", 11, style="italic")
            self.text(cx, top + 38, name, 15, weight="bold", style="italic")
        else:
            self.text(cx, top + 21, name, 15, weight="bold")
        if attrs:
            for i, line in enumerate(attrs):
                self.text(n.left + 14, top + head + 16 + i * 19, line, 12, anchor="start")
        else:
            self.text(n.left + 14, top + head + 14, "—", 11, anchor="start", fill="#777777")
        if methods:
            for i, line in enumerate(methods):
                self.text(n.left + 14, top + head + attr_h + 16 + i * 19, line, 12, anchor="start")
        else:
            self.text(n.left + 14, top + head + attr_h + 14, "—", 11, anchor="start", fill="#777777")
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def package(self, x: float, y: float, w: float, h: float, name: str) -> Node:
        """UML package: dashed container plus the small folder tab."""
        tab_w = max(150.0, _est(name, 12) + 28)
        self.parts.append(
            f'<rect x="{x}" y="{y + 24}" width="{w}" height="{h - 24}" fill="none" '
            f'stroke="#7a7fb8" stroke-width="1.6" stroke-dasharray="9 6"/>'
            f'<rect x="{x}" y="{y}" width="{tab_w}" height="24" fill="#eceefb" '
            f'stroke="#7a7fb8" stroke-width="1.6"/>'
        )
        self.text(x + 12, y + 12, name, 12, anchor="start", weight="bold")
        n = Node("package", x + w / 2, y + h / 2, w, h)
        self._b(x + w, y + h)
        self._min(x, y)
        return n

    def actor(self, cx: float, top: float, label: str, scale: float = 1.0) -> Node:
        """UML actor (stick figure) for a use-case diagram."""
        r = 12 * scale
        head_y = top + r
        body_top = head_y + r
        body_bottom = body_top + 42 * scale
        arm_y = body_top + 12 * scale
        leg_y = body_bottom + 25 * scale
        self.parts.append(
            f'<circle cx="{cx}" cy="{head_y}" r="{r}" fill="#fff" stroke="{INK}" stroke-width="2"/>'
            f'<line x1="{cx}" y1="{body_top}" x2="{cx}" y2="{body_bottom}" stroke="{INK}" stroke-width="2"/>'
            f'<line x1="{cx - 22*scale}" y1="{arm_y}" x2="{cx + 22*scale}" y2="{arm_y}" stroke="{INK}" stroke-width="2"/>'
            f'<line x1="{cx}" y1="{body_bottom}" x2="{cx - 18*scale}" y2="{leg_y}" stroke="{INK}" stroke-width="2"/>'
            f'<line x1="{cx}" y1="{body_bottom}" x2="{cx + 18*scale}" y2="{leg_y}" stroke="{INK}" stroke-width="2"/>'
        )
        self.text(cx, leg_y + 20 * scale, label, 13, weight="bold")
        h = leg_y + 24 * scale - top
        n = Node("actor", cx, top + h / 2, 58 * scale, h)
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def use_case(self, cx: float, cy: float, label: str, w: float = 300, h: float = 62) -> Node:
        """UML use-case ellipse."""
        n = Node("use_case", cx, cy, w, h)
        self.parts.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{w/2:.1f}" ry="{h/2:.1f}" '
            f'fill="#fff" stroke="url(#g)" stroke-width="2.2"/>'
        )
        self.text(cx, cy, label, 12)
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def boundary(self, x: float, y: float, w: float, h: float, title: str) -> Node:
        """System boundary for use-case diagrams."""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" '
            f'fill-opacity="0.28" stroke="#7a7fb8" stroke-width="2"/>'
            f'<line x1="{x}" y1="{y+45}" x2="{x+w}" y2="{y+45}" stroke="#7a7fb8" stroke-width="1.4"/>'
        )
        self.text(x + 16, y + 23, title, 15, anchor="start", weight="bold")
        n = Node("boundary", x + w / 2, y + h / 2, w, h)
        self._b(x + w, y + h)
        self._min(x, y)
        return n

    def entity(self, cx: float, top: float, name: str, attrs: Sequence[str], w: float = 300) -> Node:
        """ER entity block with a name compartment and attribute compartment."""
        header_h = 38
        row_h = 22
        attr_h = max(row_h + 8, len(attrs) * row_h + 12)
        h = header_h + attr_h
        n = Node("entity", cx, top + h / 2, w, h)
        self.parts.append(
            f'<rect x="{n.left}" y="{top}" width="{w}" height="{h}" rx="2" '
            f'fill="#fff" stroke="url(#g)" stroke-width="2.2"/>'
            f'<rect x="{n.left}" y="{top}" width="{w}" height="{header_h}" '
            f'fill="#f5f5ff" stroke="url(#g)" stroke-width="1.5"/>'
            f'<line x1="{n.left}" y1="{top+header_h}" x2="{n.right}" y2="{top+header_h}" '
            f'stroke="#8a8fd8" stroke-width="1.4"/>'
        )
        self.text(cx, top + 22, name, 14, weight="bold")
        for i, line in enumerate(attrs):
            self.text(n.left + 12, top + header_h + 16 + i * row_h, line, 11.5, anchor="start")
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def component(self, cx: float, cy: float, label: str, w: float = 250, h: float = 100) -> Node:
        """UML component block with the small component tabs."""
        n = Node("component", cx, cy, w, h)
        self.parts.append(
            f'<rect x="{n.left}" y="{n.top}" width="{w}" height="{h}" rx="3" '
            f'fill="#fff" stroke="url(#g)" stroke-width="2.2"/>'
            f'<rect x="{n.left-10}" y="{cy-18}" width="18" height="26" fill="#fff" stroke="url(#g)" stroke-width="1.8"/>'
            f'<rect x="{n.left-10}" y="{cy+14}" width="18" height="26" fill="#fff" stroke="url(#g)" stroke-width="1.8"/>'
        )
        self.text(cx + 8, cy, label, 13)
        self._b(n.right, n.bottom)
        self._min(n.left - 10, n.top)
        return n

    def device(self, cx: float, cy: float, label: str, w: float = 260, h: float = 130) -> Node:
        """UML deployment node shown as a three-dimensional device box."""
        dx, dy = 26, 18
        left, top = cx - w/2, cy - h/2 + dy
        front = [(left, top), (left+w-dx, top), (left+w-dx, top+h-dy), (left, top+h-dy), (left, top)]
        top_face = [(left, top), (left+dx, top-dy), (left+w, top-dy), (left+w-dx, top)]
        side = [(left+w-dx, top), (left+w, top-dy), (left+w, top+h-2*dy), (left+w-dx, top+h-dy)]
        self._polygon(front, fill="#fff", stroke="url(#g)", width=2.1)
        self._polygon(top_face, fill="#f5f5ff", stroke="url(#g)", width=2.1)
        self._polygon(side, fill="#fff", stroke="url(#g)", width=2.1)
        self.text(cx, cy + 6, label, 13, weight="bold")
        n = Node("device", cx, cy, w, h)
        self._b(n.right, n.bottom)
        self._min(n.left, n.top)
        return n

    def fork_bar(self, cx: float, cy: float, w: float = 260, h: float = 12) -> Node:
        """Fork/join bar for parallel activity flows."""
        return self.box(cx, cy, "", w=w, h=h, fill=INK, stroke=INK, sw=1, radius=1)

    def _polygon(self, points: Sequence[tuple[float, float]], *, fill: str, stroke: str, width: float = 2) -> None:
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    # ---------- стрілки ----------
    @staticmethod
    def _unit(p: tuple[float, float], q: tuple[float, float]) -> tuple[float, float]:
        dx, dy = q[0] - p[0], q[1] - p[1]
        length = math.hypot(dx, dy) or 1.0
        return dx / length, dy / length

    def _head(self, tip: tuple[float, float], direction: tuple[float, float], kind: str) -> None:
        nx, ny = -direction[1], direction[0]
        x, y = tip
        if kind == "arrow":
            length, wing = 13, 6
            points = [(x, y), (x-direction[0]*length+nx*wing, y-direction[1]*length+ny*wing),
                      (x-direction[0]*length-nx*wing, y-direction[1]*length-ny*wing)]
            fill = INK
        elif kind == "tri":
            length, wing = 18, 9
            points = [(x, y), (x-direction[0]*length+nx*wing, y-direction[1]*length+ny*wing),
                      (x-direction[0]*length-nx*wing, y-direction[1]*length-ny*wing)]
            fill = "#ffffff"
        elif kind in ("dia_fill", "dia_open"):
            length, wing = 24, 8
            points = [(x, y), (x-direction[0]*length/2+nx*wing, y-direction[1]*length/2+ny*wing),
                      (x-direction[0]*length, y-direction[1]*length),
                      (x-direction[0]*length/2-nx*wing, y-direction[1]*length/2-ny*wing)]
            fill = INK if kind == "dia_fill" else "#ffffff"
        elif kind == "open_arrow":
            length, wing = 13, 6
            self.parts.append(
                f'<polyline points="{x-direction[0]*length+nx*wing:.1f},{y-direction[1]*length+ny*wing:.1f} '
                f'{x:.1f},{y:.1f} {x-direction[0]*length-nx*wing:.1f},{y-direction[1]*length-ny*wing:.1f}" '
                f'fill="none" stroke="{INK}" stroke-width="1.8"/>'
            )
            return
        else:
            raise ValueError(f"Невідомий тип наконечника: {kind}")
        self._polygon(points, fill=fill, stroke=INK, width=1.8)

    _HEAD_LEN = {"arrow": 12, "tri": 18, "dia_fill": 24, "dia_open": 24, "open_arrow": 12, None: 0}

    def edge(
        self, a: Node, b: Node, label: str | None = None,
        a_side: str = "bottom", b_side: str = "top", a_off: float = 0, b_off: float = 0,
        via: list[tuple[float, float]] | None = None, bend: float | None = None,
        straight: bool = False, dashed: bool = False, end: str | None = "arrow",
        start: str | None = None, label_at: float = 0.5, label_seg: int | None = None,
        multiplicity_a: str = "", multiplicity_b: str = "",
    ) -> None:
        """Connect two nodes. `tri`, `dia_fill`, `dia_open` follow UML notation."""
        p0, p1 = a.anchor(a_side, a_off), b.anchor(b_side, b_off)
        vertical_side = lambda side: side in ("top", "bottom")
        if straight:
            middle: list[tuple[float, float]] = []
        elif via is not None:
            middle = list(via)
        elif vertical_side(a_side) and vertical_side(b_side):
            if abs(p0[0] - p1[0]) < 1:
                middle = []
            else:
                mid_y = bend if bend is not None else (p0[1] + p1[1]) / 2
                middle = [(p0[0], mid_y), (p1[0], mid_y)]
        elif not vertical_side(a_side) and not vertical_side(b_side):
            if abs(p0[1] - p1[1]) < 1:
                middle = []
            else:
                mid_x = bend if bend is not None else (p0[0] + p1[0]) / 2
                middle = [(mid_x, p0[1]), (mid_x, p1[1])]
        elif vertical_side(a_side):
            middle = [(p0[0], p1[1])]
        else:
            middle = [(p1[0], p0[1])]
        points = [p0] + middle + [p1]
        direction_end = self._unit(points[-2], points[-1])
        direction_start = self._unit(points[1], points[0])
        line_points = list(points)
        end_len, start_len = self._HEAD_LEN[end], self._HEAD_LEN[start]
        if end_len:
            line_points[-1] = (points[-1][0] - direction_end[0]*(end_len-1), points[-1][1] - direction_end[1]*(end_len-1))
        if start_len:
            line_points[0] = (points[0][0] - direction_start[0]*(start_len-1), points[0][1] - direction_start[1]*(start_len-1))
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in line_points)
        self.parts.append(f'<polyline points="{coords}" fill="none" stroke="{INK}" stroke-width="2" stroke-linejoin="round"{dash}/>')
        if end:
            self._head(points[-1], direction_end, end)
        if start:
            self._head(points[0], direction_start, start)
        for x, y in points:
            self._b(x, y)
            self._min(x, y)
        if label:
            segments = list(zip(points[:-1], points[1:]))
            if label_seg is None:
                x0, y0, x1, y1 = max(
                    ((p[0], p[1], q[0], q[1]) for p, q in segments),
                    key=lambda s: math.hypot(s[2]-s[0], s[3]-s[1]),
                )
            else:
                p, q = segments[label_seg]
                x0, y0, x1, y1 = p[0], p[1], q[0], q[1]
            self.pill(x0 + (x1-x0)*label_at, y0 + (y1-y0)*label_at, label)
        if multiplicity_a:
            self.text(p0[0] + (12 if a_side == "right" else -12 if a_side == "left" else 8), p0[1] - 10,
                      multiplicity_a, 11, weight="bold", halo=True)
        if multiplicity_b:
            self.text(p1[0] + (12 if b_side == "right" else -12 if b_side == "left" else 8), p1[1] - 10,
                      multiplicity_b, 11, weight="bold", halo=True)

    def pill(self, x: float, y: float, label: str, size: float = 12) -> None:
        width = _est(label, size) * 0.82 + 14
        self.parts.append(
            f'<rect x="{x-width/2:.1f}" y="{y-11:.1f}" width="{width:.1f}" height="22" rx="2" fill="{PILL}"/>'
        )
        self.text(x, y, label, size)

    def line(self, x1: float, y1: float, x2: float, y2: float, *, dashed: bool = False,
             end: str | None = None, start: str | None = None, width: float = 2) -> None:
        """Add a direct line (useful for lifelines and light associations)."""
        points = [(x1, y1), (x2, y2)]
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        self.parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="{width}"{dash}/>'
        )
        direction = self._unit(points[0], points[1])
        if end:
            self._head(points[-1], direction, end)
        if start:
            self._head(points[0], (-direction[0], -direction[1]), start)
        self._b(max(x1, x2), max(y1, y2))
        self._min(min(x1, x2), min(y1, y2))

    def message(self, x1: float, x2: float, y: float, label: str, *, dashed: bool = False,
                return_message: bool = False, activation: bool = False) -> None:
        """Sequence message: solid call arrow or dashed open return arrow."""
        self.line(x1, y, x2, y, dashed=dashed, end="open_arrow" if return_message else "arrow", width=1.8)
        self.text((x1 + x2) / 2, y - 12, label, 11, halo=True)
        if activation:
            self.parts.append(
                f'<rect x="{x2-5}" y="{y+2}" width="10" height="28" fill="#fff" stroke="{INK}" stroke-width="1.2"/>'
            )

    # ---------- вивід ----------
    def svg(self) -> str:
        width = max(800, math.ceil(self.maxx + self.margin - min(0, self.minx)))
        height = max(500, math.ceil(self.maxy + self.margin - min(0, self.miny)))
        shift_x = self.margin - min(0, self.minx)
        shift_y = self.margin - min(0, self.miny)
        # The builder coordinates are normally positive. Negative bounds are
        # translated using a wrapper group so no element is clipped.
        grid = ""
        if self.grid:
            ticks = "".join(
                f"M{x} {y-4}v8M{x-4} {y}h8" for x in range(20, width, 40) for y in range(20, height, 40)
            )
            grid = f'<path d="{ticks}" stroke="#cfe6ea" stroke-width="1.4" fill="none"/>'
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            f'<title>{escape(self.title)}</title>'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{RED}"/>'
            f'</linearGradient></defs><rect width="100%" height="100%" fill="#ffffff"/>{grid}'
            f'<g transform="translate({shift_x},{shift_y})">' + "".join(self.parts) + "</g></svg>"
        )

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.svg(), encoding="utf-8")
        return target


def sequence_diagram(
    participants: Sequence[str],
    messages: Sequence[tuple[str, str, str, bool]],
    col_w: float = 250,
    row_h: float = 58,
    title: str = "Діаграма послідовності",
) -> Diagram:
    """Create an explicit sequence diagram.

    `messages` are (source, target, text, is_return). Return messages use a
    dashed line and an open arrowhead, as shown in the Umbrello notation.
    """
    d = Diagram(title=title)
    xs = {name: 110 + i * col_w for i, name in enumerate(participants)}
    top, header_h = 90, 58
    bottom = top + header_h + 50 + len(messages) * row_h + 25
    for name, x in xs.items():
        d.box(x, top + header_h/2, name, w=min(col_w-40, 210), h=header_h, fill="#ffffff", size=12)
        d.line(x, top + header_h, x, bottom, dashed=True, width=1.2)
    for index, (source, target, label, is_return) in enumerate(messages):
        if source not in xs or target not in xs:
            raise ValueError(f"Невідомий учасник послідовності: {source} -> {target}")
        y = top + header_h + 46 + index * row_h
        d.message(xs[source], xs[target], y, label, dashed=is_return, return_message=is_return)
    return d
