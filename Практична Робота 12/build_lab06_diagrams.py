"""
build_lab06_diagrams.py - діаграми до звіту з практичної роботи №6 (у стилі ваших діаграм).

Запуск:  python build_lab06_diagrams.py
Потрібно: uml_kit.py поруч. Результат: папка diagrams_lab06/ (SVG + captions.txt).
"""
from __future__ import annotations

from pathlib import Path

from uml_kit import Diagram

OUT = Path(__file__).with_name("diagrams_lab06")
CAPTIONS: list[str] = []


def finish(d: Diagram, filename: str, caption: str) -> None:
    d.save(OUT / filename)
    CAPTIONS.append(f"{filename}\n  {caption}\n  Джерело: опрацьовано власне\n")
    print("Створено:", OUT / filename)


def classes() -> None:
    d = Diagram()
    app = d.klass(200, 40, "App", ["+notebook: Notebook", "+pages: list[GraphicsPage]"],
                  ["+_tab_changed()", "+close()"], w=300)
    base = d.klass(800, 40, "GraphicsPage", ["+title: str", "+description: str"],
                   ["+build()", "+on_hide()"], w=360, abstract=True)
    d.edge(app, base, "містить 7 сторінок", a_side="right", b_side="left", b_off=app.cy - base.cy,
           start="dia_fill", end=None)

    pages = [
        ("PixelPenPage", ["+draw_pixels()", "+draw_pen()", "+on_click()"]),
        ("ShapesPage", ["+show()"]),
        ("LineStylesPage", ["+show()"]),
        ("SinePage", ["+draw()"]),
        ("AnimationPage", ["+draw()", "+tick_once()", "+toggle()", "+on_hide()"]),
        ("BrushPenPage", ["+on_click()"]),
        ("FunctionPage", ["+draw()", "+draw_axes()"]),
    ]
    nodes = {}
    for i, (name, methods) in enumerate(pages):
        node = d.klass(130 + i * 215, 330, name, [], methods, w=200)
        nodes[name] = node
        d.edge(node, base, a_side="top", b_side="bottom", b_off=-150 + i * 50, end="tri")

    view = d.klass(600, 640, "RasterView", ["+raster: Raster", "+canvas: Canvas", "+photo: PhotoImage"],
                   ["+refresh()", "+clear()"], w=300)
    raster = d.klass(1100, 640, "Raster", ["+w: int", "+h: int", "+rows: list[bytearray]"],
                     ["+set() / get()", "+fill_rect() / fill_ellipse()", "+outline_rect() / outline_ellipse()",
                      "+flood_fill()", "+ppm()"], w=360)
    d.edge(view, raster, "містить", a_side="right", b_side="left", b_off=view.cy - raster.cy,
           start="dia_fill", end=None)
    for name, off in (("PixelPenPage", -100), ("SinePage", 0), ("BrushPenPage", 100)):
        d.edge(nodes[name], view, a_side="bottom", b_side="top", b_off=off, bend=570, dashed=True)
    finish(d, "lab06_01_classes.svg", "Рисунок 1 - Діаграма класів вікна практичної роботи №6")


def animation_states() -> None:
    d = Diagram()
    stopped = d.box(200, 300, "Зупинено", w=200)
    pose0 = d.box(650, 150, "Поза_0\n(ноги розставлені)", w=240)
    pose1 = d.box(650, 450, "Поза_1\n(постать стоїть)", w=240)
    d.edge(stopped, pose0, "Пуск", a_side="right", b_side="left", b_off=20)
    d.edge(pose0, stopped, "Стоп", a_side="left", b_side="top", a_off=-20)
    d.edge(pose1, stopped, "Стоп", a_side="left", b_side="bottom")
    d.edge(pose0, pose1, "Тік таймера", a_off=-60, b_off=-60)
    d.edge(pose1, pose0, "Тік таймера", a_side="top", b_side="bottom", a_off=60, b_off=60)
    finish(d, "lab06_02_animation_states.svg", "Рисунок 2 - Діаграма станів мультиплікації")


def tick_activity() -> None:
    d = Diagram()
    s = d.start(500, 40)
    a1 = d.box(500, 130, "Таймер спрацював (Interval)", w=320)
    a2 = d.box(500, 220, "Стерти попередній кадр", w=320)
    q = d.diamond(500, 350, "Постать на краю поля?", w=320)
    yes = d.box(920, 350, "Змінити напрям\nrevers = -revers", w=260)
    move = d.box(500, 500, "Змістити постать на крок", w=320)
    flip = d.box(500, 590, "Змінити позу: num = 1 - num", w=320)
    draw = d.box(500, 680, "Намалювати кадр", w=320)
    e = d.end(500, 780)
    d.edge(s, a1)
    d.edge(a1, a2)
    d.edge(a2, q)
    d.edge(q, yes, "Так", a_side="right", b_side="left")
    d.edge(q, move, "Ні")
    d.edge(yes, move, a_side="bottom", b_side="right")
    d.edge(move, flip)
    d.edge(flip, draw)
    d.edge(draw, e)
    finish(d, "lab06_03_tick_activity.svg", "Рисунок 3 - Діаграма активності одного кроку мультиплікації")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    classes()
    animation_states()
    tick_activity()
    (OUT / "captions.txt").write_text("\n".join(CAPTIONS), encoding="utf-8")
    print("Підписи до рисунків:", OUT / "captions.txt")


if __name__ == "__main__":
    main()
