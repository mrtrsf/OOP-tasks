"""
build_tema_diagrams.py - діаграми до звітів з тем 15 і 16 (у стилі ваших діаграм).

Запуск:  python build_tema_diagrams.py
Потрібно: uml_kit.py поруч (тільки стандартна бібліотека, Python 3.13).
Результат: папка diagrams_tema/ з файлами SVG і captions.txt (підписи до рисунків).
"""
from __future__ import annotations

from pathlib import Path

from uml_kit import Diagram

OUT = Path(__file__).with_name("diagrams_tema")
CAPTIONS: list[str] = []


def finish(d: Diagram, filename: str, caption: str) -> None:
    d.save(OUT / filename)
    CAPTIONS.append(f"{filename}\n  {caption}\n  Джерело: опрацьовано власне\n")
    print("Створено:", OUT / filename)


# ======================================================================= ТЕМА 15
def hierarchy(filename: str, no: int, base_name: str, base_attrs: list[str], base_methods: list[str],
              der_name: str, der_attrs: list[str], der_methods: list[str], list_name: str,
              caption: str) -> None:
    d = Diagram()
    base = d.klass(330, 40, base_name, base_attrs, base_methods, w=300)
    derived = d.klass(330, 380, der_name, der_attrs, der_methods, w=300)
    note = d.note(820, base.cy, f"{list_name}\nмістить об’єкти обох класів", w=300, h=74)
    d.edge(derived, base, "успадкування", a_side="top", b_side="bottom", end="tri")
    d.edge(note, base, a_side="left", b_side="right", dashed=True)
    finish(d, filename, f"Рисунок {no} - {caption}")


def t15_buildings() -> None:
    hierarchy("tema15_01_buildings.svg", 1, "Building",
              ["+kind: str", "+address: str", "+floors: int", "+area: float", "+year: int"],
              ["+info(): str"],
              "EducationalBuilding",
              ["+name: str", "+faculty: str", "+classrooms: int", "+students: int"],
              ["+info(): str", "+seats_per_classroom(): float"],
              "objects: list[Building]",
              "Діаграма класів «Будинок» - «Навчальний корпус»")


def t15_devices() -> None:
    hierarchy("tema15_02_devices.svg", 2, "DigitalDevice",
              ["+kind: str", "+brand: str", "+model: str", "+year: int", "+memory_gb: int", "+power_w: float"],
              ["+info(): str"],
              "MobilePhone",
              ["+phone_number: str", "+sim_count: int", "+screen_inches: float", "+os_name: str"],
              ["+info(): str", "+call(number): str"],
              "objects: list[DigitalDevice]",
              "Діаграма класів «Цифровий пристрій» - «Мобільний телефон»")


def t15_range() -> None:
    d = Diagram()
    s = d.start(500, 40)
    a1 = d.box(500, 130, "Отримати items, low, high")
    q1 = d.diamond(500, 260, "high < low?", w=220)
    err = d.box(160, 400, "Виняток ValueError")
    e2 = d.end(160, 520)
    loop = d.box(840, 400, "Для кожного елемента item", w=300)
    q2 = d.diamond(840, 540, "item < low\nабо high < item?", w=300, h=110)
    skip = d.box(560, 700, "Пропустити елемент")
    add = d.box(1120, 700, "Додати item до результату")
    ret = d.box(840, 860, "Повернути список результату", w=300)
    e = d.end(840, 960)
    d.edge(s, a1)
    d.edge(a1, q1)
    d.edge(q1, err, "Так", a_side="left", b_side="top")
    d.edge(q1, loop, "Ні", a_side="right", b_side="top")
    d.edge(err, e2)
    d.edge(loop, q2)
    d.edge(q2, skip, "Так", a_side="left", b_side="top")
    d.edge(q2, add, "Ні", a_side="right", b_side="top")
    d.edge(skip, ret, a_side="bottom", b_side="left")
    d.edge(add, ret, a_side="bottom", b_side="right")
    d.edge(ret, e)
    finish(d, "tema15_03_find_in_range.svg", "Рисунок 3 - Діаграма активності шаблонної функції find_in_range[T]")


def t15_pair() -> None:
    d = Diagram()
    pair = d.klass(330, 40, "Pair[A, B]", ["+first: A", "+second: B"],
                   ["+swap(): Pair[B, A]", "+total(): число", "+larger(): число", "+__str__(): str"], w=320)
    d.note(840, pair.cy, "A і B - числа різних типів:\nint, float, Fraction", w=300, h=74)
    i1 = d.box(190, 400, "Pair[int, float](3, 2.5)", w=300)
    i2 = d.box(560, 400, "Pair[Fraction, int](1/3, 7)", w=300)
    d.edge(i1, pair, "«bind»", a_side="top", b_side="bottom", b_off=-80, dashed=True)
    d.edge(i2, pair, "«bind»", a_side="top", b_side="bottom", b_off=80, dashed=True)
    finish(d, "tema15_04_pair.svg", "Рисунок 4 - Діаграма шаблону класу Pair[A, B] та його екземплярів")


# ======================================================================= ТЕМА 16
def t16_methods() -> None:
    d = Diagram()
    root = d.box(860, 60, "Методи проектування ІС", w=280)
    groups = [
        (260, "За ступенем використання\nзасобів автоматизації",
         [(140, "ручного\nпроектування"), (380, "комп’ютерного\nпроектування")]),
        (820, "За ступенем використання\nтипових проектних рішень",
         [(700, "оригінального\n(індивідуального)"), (940, "типового\nпроектування")]),
        (1490, "За ступенем адаптивності\nпроектних рішень",
         [(1250, "реконструкції"), (1490, "параметризації"), (1730, "реструктуризації\nмоделі")]),
    ]
    for gx, title, leaves in groups:
        g = d.box(gx, 210, title, w=290)
        d.edge(root, g)
        for lx, text in leaves:
            d.edge(g, d.box(lx, 390, text, w=220))
    finish(d, "tema16_01_design_methods.svg", "Рисунок 1 - Класифікація методів проектування інформаційних систем")


def t16_tools() -> None:
    d = Diagram()
    root = d.box(600, 60, "Засоби проектування ІС", w=280)
    no_pc = d.box(200, 210, "Без використання ЕОМ", w=260)
    auto = d.box(795, 210, "Автоматизовані (із ЕОМ)", w=280)
    d.edge(root, no_pc)
    d.edge(root, auto)
    subclasses = [
        (330, "1. Операційні\n(мови, бібліотеки, утиліти)"),
        (640, "2. Для окремих компонентів\n(СУБД, ППП, редактори)"),
        (950, "3. Функціональні\n(типові рішення і проекти)"),
        (1260, "4. Підтримка стадій\n(CASE-засоби)"),
    ]
    boxes = {}
    for x, text in subclasses:
        boxes[x] = d.box(x, 390, text, w=290, h=64)
        d.edge(auto, boxes[x])
    for x, text in ((980, "окремі локальні\nзасоби (tools)"), (1260, "набір неінтегрованих\nзасобів (toolkit)"),
                    (1540, "повністю інтегровані\n(репозиторій)")):
        d.edge(boxes[1260], d.box(x, 570, text, w=250, h=64))
    finish(d, "tema16_02_design_tools.svg", "Рисунок 2 - Класифікація засобів проектування інформаційних систем")


def t16_rad() -> None:
    d = Diagram()
    s = d.start(500, 40)
    steps = [
        "1. Моделювання інформаційних потоків\nміж бізнес-функціями",
        "2. Моделювання даних",
        "3. Перетворення об’єктів даних,\nщо реалізують бізнес-функції",
        "4. Генерація застосунків",
        "5. Тестування та об’єднання",
    ]
    boxes = [d.box(500, 140 + i * 120, text, w=420) for i, text in enumerate(steps)]
    d.edge(s, boxes[0])
    for a, b in zip(boxes, boxes[1:]):
        d.edge(a, b)
    d.edge(boxes[-1], boxes[0], "Наступна ітерація",
           a_side="left", b_side="left", bend=60)
    e = d.end(500, 140 + 5 * 120)
    d.edge(boxes[-1], e, "Готовий застосунок")
    finish(d, "tema16_03_rad_stages.svg", "Рисунок 3 - Стадії методології швидкої розробки застосунків RAD")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    t15_buildings()
    t15_devices()
    t15_range()
    t15_pair()
    t16_methods()
    t16_tools()
    t16_rad()
    (OUT / "captions.txt").write_text("\n".join(CAPTIONS), encoding="utf-8")
    print("Підписи до рисунків:", OUT / "captions.txt")


if __name__ == "__main__":
    main()
