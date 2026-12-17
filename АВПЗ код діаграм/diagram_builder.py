"""Reusable SVG diagram toolkit for the АВПЗ learning-system project.
Standard-library only. The API deliberately mirrors the original uml_kit.py
style (Diagram, class compartments, notes, activity/sequence primitives)
"""
from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Iterable, Sequence

FONT = "Segoe UI, Arial, sans-serif"
INK = "#16352a"
GREEN = "#17864b"
GREEN_DARK = "#133b2b"
GREEN_PALE = "#e3f1e7"
GREEN_LIGHT = "#f1f8f3"
BORDER = "#86b99a"
MUTED = "#587a66"
PINK = "#fde7ed"
PINK_BORDER = "#d77a95"


@dataclass(frozen=True)
class Node:
    """Bounding box returned by diagram elements and used for connectors."""
    x: float
    y: float
    w: float
    h: float
    label: str = ""

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    def anchor(self, side: str) -> tuple[float, float]:
        return {
            "top": (self.cx, self.y),
            "bottom": (self.cx, self.y + self.h),
            "left": (self.x, self.cy),
            "right": (self.x + self.w, self.cy),
        }[side]


class Diagram:
    """SVG canvas with UML-oriented drawing primitives."""

    def __init__(self, width: int = 1600, height: int = 1000, title: str = "") -> None:
        self.width = width
        self.height = height
        self.title = title
        self.parts: list[str] = []
        self._defs = '''
        <defs>
          <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto" markerUnits="strokeWidth">
            <path d="M0,0 L10,5 L0,10 z" fill="#17864b"/>
          </marker>
          <marker id="open-arrow" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto" markerUnits="strokeWidth">
            <path d="M1,1 L10,6 L1,11" fill="none" stroke="#17864b" stroke-width="1.5"/>
          </marker>
          <marker id="inheritance" markerWidth="14" markerHeight="14" refX="12" refY="7" orient="auto" markerUnits="strokeWidth">
            <path d="M1,1 L12,7 L1,13 z" fill="#ffffff" stroke="#17864b" stroke-width="1.2"/>
          </marker>
          <marker id="diamond" markerWidth="14" markerHeight="14" refX="2" refY="7" orient="auto" markerUnits="strokeWidth">
            <path d="M2,7 L7,2 L12,7 L7,12 z" fill="#17864b" stroke="#17864b" stroke-width="1"/>
          </marker>
          <marker id="aggregation" markerWidth="14" markerHeight="14" refX="2" refY="7" orient="auto" markerUnits="strokeWidth">
            <path d="M2,7 L7,2 L12,7 L7,12 z" fill="#ffffff" stroke="#17864b" stroke-width="1.2"/>
          </marker>
        </defs>'''
        self.rect(0, 0, width, height, fill="#ffffff", stroke="none", radius=0)
        if title:
            self.text(width / 2, 34, title, size=22, weight="bold", fill=GREEN_DARK, anchor="middle")
            self.line(40, 54, width - 40, 54, stroke=BORDER, width=1.5)

    def _b(self, _x: float, _y: float) -> None:
        """Compatibility hook retained from the original toolkit."""

    def rect(self, x: float, y: float, w: float, h: float, *, fill: str = "none",
             stroke: str = BORDER, width: float = 1.5, radius: float = 8,
             dash: str | None = None) -> Node:
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"{dash_attr}/>'
        )
        return Node(x, y, w, h)

    def line(self, x1: float, y1: float, x2: float, y2: float, *, stroke: str = GREEN,
             width: float = 1.7, dash: str | None = None, marker_end: str | None = None,
             marker_start: str | None = None) -> None:
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        end_attr = f' marker-end="url(#{marker_end})"' if marker_end else ""
        start_attr = f' marker-start="url(#{marker_start})"' if marker_start else ""
        self.parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" '
            f'stroke-width="{width}"{dash_attr}{end_attr}{start_attr}/>'
        )

    def path(self, points: Sequence[tuple[float, float]], *, stroke: str = GREEN,
             width: float = 1.7, fill: str = "none", dash: str | None = None,
             marker_end: str | None = None) -> None:
        if not points:
            return
        d = "M " + " L ".join(f"{x},{y}" for x, y in points)
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        end_attr = f' marker-end="url(#{marker_end})"' if marker_end else ""
        self.parts.append(
            f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-linecap="round"{dash_attr}{end_attr}/>'
        )

    def text(self, x: float, y: float, value: str, size: float = 14, *, fill: str = INK,
             anchor: str = "middle", weight: str = "normal", italic: bool = False,
             line_height: float | None = None) -> None:
        rows = str(value).split("\n")
        lh = line_height or size * 1.28
        style = ' font-style="italic"' if italic else ""
        if len(rows) == 1:
            self.parts.append(
                f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
                f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{style}>{escape(rows[0])}</text>'
            )
            return
        first_y = y - (len(rows) - 1) * lh / 2
        spans = "".join(
            f'<tspan x="{x}" y="{first_y + i * lh}">{escape(row)}</tspan>' for i, row in enumerate(rows)
        )
        self.parts.append(
            f'<text font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{style}>{spans}</text>'
        )

    def rounded_box(self, x: float, y: float, w: float, h: float, label: str, *,
                    fill: str = GREEN_LIGHT, stroke: str = BORDER, size: float = 14,
                    weight: str = "normal", radius: float = 9) -> Node:
        node = self.rect(x, y, w, h, fill=fill, stroke=stroke, radius=radius)
        self.text(node.cx, node.cy + size * 0.34, label, size=size, weight=weight)
        return Node(x, y, w, h, label)

    def diamond_box(self, cx: float, cy: float, w: float, h: float, label: str,
                    *, fill: str = "#fffdf5", stroke: str = "#caa84a", size: float = 13) -> Node:
        points = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
        self.path(points + [points[0]], stroke=stroke, width=1.6, fill=fill)
        self.text(cx, cy + size * 0.33, label, size=size, weight="bold")
        return Node(cx - w / 2, cy - h / 2, w, h, label)

    def action(self, cx: float, cy: float, label: str, *, w: float = 280, h: float = 62) -> Node:
        return self.rounded_box(cx - w / 2, cy - h / 2, w, h, label, size=13)

    def initial(self, cx: float, cy: float) -> Node:
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="11" fill="{GREEN_DARK}"/>')
        return Node(cx - 11, cy - 11, 22, 22, "start")

    def final(self, cx: float, cy: float) -> Node:
        self.parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="13" fill="white" stroke="{GREEN_DARK}" stroke-width="2.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="7" fill="{GREEN_DARK}"/>'
        )
        return Node(cx - 13, cy - 13, 26, 26, "end")

    def actor(self, cx: float, cy: float, label: str, *, scale: float = 1.0) -> Node:
        r = 13 * scale
        self.parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="white" stroke="{GREEN_DARK}" stroke-width="2"/>'
            f'<line x1="{cx}" y1="{cy+r}" x2="{cx}" y2="{cy+55*scale}" stroke="{GREEN_DARK}" stroke-width="2"/>'
            f'<line x1="{cx-25*scale}" y1="{cy+25*scale}" x2="{cx+25*scale}" y2="{cy+25*scale}" stroke="{GREEN_DARK}" stroke-width="2"/>'
            f'<line x1="{cx}" y1="{cy+55*scale}" x2="{cx-22*scale}" y2="{cy+88*scale}" stroke="{GREEN_DARK}" stroke-width="2"/>'
            f'<line x1="{cx}" y1="{cy+55*scale}" x2="{cx+22*scale}" y2="{cy+88*scale}" stroke="{GREEN_DARK}" stroke-width="2"/>'
        )
        self.text(cx, cy + 112 * scale, label, size=13, weight="bold")
        return Node(cx - 30 * scale, cy, 60 * scale, 112 * scale, label)

    def use_case(self, cx: float, cy: float, label: str, *, w: float = 260, h: float = 58) -> Node:
        self.parts.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{w/2}" ry="{h/2}" fill="#f8fcf9" '
            f'stroke="{GREEN}" stroke-width="1.6"/>'
        )
        self.text(cx, cy + 4, label, size=12.5)
        return Node(cx - w / 2, cy - h / 2, w, h, label)

    def note(self, x: float, y: float, text: str, *, w: float = 280, h: float = 90) -> Node:
        node = self.rect(x, y, w, h, fill=PINK, stroke=PINK_BORDER, radius=3, width=1.3)
        self.text(x + 12, y + 18, text, size=11, fill="#5a2635", anchor="start", line_height=15)
        return Node(x, y, w, h, text)

    def package(self, x: float, y: float, w: float, h: float, name: str) -> Node:
        tab = max(150, len(name) * 8 + 26)
        self.rect(x, y + 24, w, h - 24, fill="none", stroke=BORDER, dash="8 5", radius=0)
        self.rect(x, y, tab, 25, fill=GREEN_PALE, stroke=BORDER, radius=0)
        self.text(x + 12, y + 18, name, size=12, anchor="start", weight="bold")
        return Node(x, y, w, h, name)

    def class_box(self, x: float, y: float, name: str, attributes: Sequence[str] = (),
                  methods: Sequence[str] = (), *, w: float = 260, abstract: bool = False,
                  stereotype: str | None = None) -> Node:
        header_h = 42
        row_h = 23
        attr_h = max(row_h, len(attributes) * row_h + 12)
        method_h = max(row_h, len(methods) * row_h + 12)
        h = header_h + attr_h + method_h
        self.rect(x, y, w, h, fill="white", stroke=GREEN, radius=2, width=1.6)
        self.rect(x, y, w, header_h, fill=GREEN_PALE, stroke=GREEN, radius=2, width=1.2)
        if stereotype:
            self.text(x + w / 2, y + 13, f"«{stereotype}»", size=9.5, fill=MUTED, italic=True)
            self.text(x + w / 2, y + 31, name, size=14, weight="bold", italic=abstract)
        else:
            self.text(x + w / 2, y + 26, name, size=14, weight="bold", italic=abstract)
        self.line(x, y + header_h + attr_h, x + w, y + header_h + attr_h, stroke=GREEN, width=1)
        self.text(x + 10, y + header_h + 20, "\n".join(attributes) if attributes else "—",
                  size=10.5, anchor="start", line_height=15, fill=INK)
        self.text(x + 10, y + header_h + attr_h + 20, "\n".join(methods) if methods else "—",
                  size=10.5, anchor="start", line_height=15, fill=INK)
        return Node(x, y, w, h, name)

    def connect(self, a: Node, b: Node, *, a_side: str = "right", b_side: str = "left",
                label: str = "", marker: str | None = "arrow", dashed: bool = False,
                multiplicity_a: str = "", multiplicity_b: str = "",
                start_marker: str | None = None, bend: float | None = None) -> None:
        x1, y1 = a.anchor(a_side)
        x2, y2 = b.anchor(b_side)
        if bend is None:
            points = [(x1, y1), (x2, y2)]
        else:
            if a_side in ("left", "right"):
                points = [(x1, y1), (bend, y1), (bend, y2), (x2, y2)]
            else:
                points = [(x1, y1), (x1, bend), (x2, bend), (x2, y2)]
        self.path(points, dash="7 5" if dashed else None, marker_end=marker)
        if start_marker:
            # Small source markers are drawn as standalone symbols for consistent SVG rendering.
            sx, sy = points[0]
            if start_marker in ("diamond", "aggregation"):
                self.parts.append(
                    f'<path d="M {sx},{sy} l 7,-7 l 7,7 l -7,7 z" fill="{GREEN if start_marker == "diamond" else "white"}" '
                    f'stroke="{GREEN}" stroke-width="1.2"/>'
                )
        if label:
            mx = sum(p[0] for p in points) / len(points)
            my = sum(p[1] for p in points) / len(points) - 9
            self.text(mx, my, label, size=10.5, fill=MUTED, weight="bold")
        if multiplicity_a:
            self.text(x1 + (12 if a_side == "right" else -12), y1 - 8, multiplicity_a, size=10, fill=GREEN_DARK, weight="bold")
        if multiplicity_b:
            self.text(x2 + (12 if b_side == "right" else -12), y2 - 8, multiplicity_b, size=10, fill=GREEN_DARK, weight="bold")

    def message(self, x1: float, x2: float, y: float, label: str, *, dashed: bool = False,
                return_message: bool = False) -> None:
        self.line(x1, y, x2, y, stroke=GREEN, width=1.5,
                  dash="6 4" if dashed else None, marker_end="open-arrow" if return_message else "arrow")
        self.text((x1 + x2) / 2, y - 8, label, size=10.5, fill=INK)

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        title = f"<title>{escape(self.title)}</title>" if self.title else ""
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}">{title}{self._defs}'
            + "".join(self.parts) + "</svg>"
        )
        target.write_text(svg, encoding="utf-8")
        return target


def sequence_diagram(
    participants: Sequence[str], messages: Sequence[tuple[int, int, str]], *,
    title: str = "Діаграма послідовності", width: int = 1500, height: int = 900,
) -> Diagram:
    """Create a simple sequence diagram from participant and message tuples."""
    d = Diagram(width, height, title)
    left, right = 150, width - 150
    gap = (right - left) / max(1, len(participants) - 1)
    xs = [left + i * gap for i in range(len(participants))]
    for x, name in zip(xs, participants):
        d.rounded_box(x - 95, 90, 190, 54, name, fill=GREEN_PALE, size=12, weight="bold")
        d.line(x, 144, x, height - 70, stroke="#9abda5", width=1.2, dash="6 5")
    y = 205
    for source, target, label in messages:
        if source < 0 or target < 0 or source >= len(xs) or target >= len(xs):
            raise ValueError("Повідомлення містить некоректний індекс учасника.")
        d.message(xs[source], xs[target], y, label)
        y += 56
    return d
