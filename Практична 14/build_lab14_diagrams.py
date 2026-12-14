"""
build_lab14_diagrams.py - діаграми до звіту з практичної роботи №14 (у стилі ваших діаграм).

Рисунок 1 - діаграма класів усієї системи (нотація Umbrello: видимість + # -, кратність,
            композиція, агрегація, узагальнення, пакунки, нотатки);
Рисунок 2 - діаграма активності відкриття набору даних (фільтр, сортування, курсор).

Запуск:  python build_lab14_diagrams.py
Потрібно: uml_kit.py поруч. Результат: папка diagrams_lab14/ (SVG + captions.txt).
"""
from __future__ import annotations

from pathlib import Path

from uml_kit import Diagram

OUT = Path(__file__).with_name("diagrams_lab14")
CAPTIONS: list[str] = []


def finish(d: Diagram, filename: str, caption: str) -> None:
    d.save(OUT / filename)
    CAPTIONS.append(f"{filename}\n  {caption}\n  Джерело: опрацьовано власне\n")
    print("Створено:", OUT / filename)


def package(d: Diagram, x: float, y: float, w: float, h: float, name: str) -> None:
    """Пакунок: рамка з «вушком»; малюється першим, щоб бути під класами."""
    tab_w = max(150.0, len(name) * 8.0 + 28)
    d.parts.append(
        f'<rect x="{x}" y="{y + 22}" width="{w}" height="{h - 22}" fill="none" stroke="#7a7fb8" '
        f'stroke-width="1.6" stroke-dasharray="9 6"/>'
        f'<rect x="{x}" y="{y}" width="{tab_w}" height="22" fill="#eceefb" stroke="#7a7fb8" stroke-width="1.6"/>'
    )
    d.text(x + 12, y + 11, name, 12, anchor="start", weight="bold")
    d._b(x + w, y + h)


def tag(d: Diagram, x: float, y: float, text: str) -> None:
    """Кратність біля кінця зв'язку."""
    d.text(x, y, text, 12, weight="bold", fill="#1f2a8a", halo=True)


def classes() -> None:
    d = Diagram()
    package(d, 20, 20, 1800, 480, "пакунок app.py - головна програма")
    package(d, 20, 540, 1800, 800, "пакунки lab14_core.py і lab13_core.py - дані")
    package(d, 20, 1380, 1800, 730, "пакунок lab14.py - вікно практичної №14")

    # ---------------- app.py
    main = d.klass(400, 70, "MainApp",
                   ["-modules: list[AppModule]", "-data: DataModule14", "-rates: RateBook | None"],
                   ["+open_module(key: str): bool", "+refresh_progress(): None", "+quit_app(): None"], w=420)
    base = d.klass(1100, 70, "AppModule",
                   ["+key: str", "+title: str", "+description: str", "+window_class: type | None"],
                   ["+available(): bool", "+create_window(): Toplevel {abstract}", "+show(): bool"],
                   w=460, abstract=True)
    d.edge(main, base, "modules", a_side="right", b_side="left", b_off=main.cy - base.cy, start="dia_fill", end=None)
    ax, ay = main.anchor("right")
    bx, by = base.anchor("left", main.cy - base.cy)
    tag(d, ax + 14, ay - 14, "1")
    tag(d, bx - 14, by - 14, "8")
    names = ["CourseModule", "Lab08Module", "Lab09Module", "Lab10Module", "Lab06Module", "Lab13Module",
             "Lab14Module", "CurrencyModule"]
    for i, name in enumerate(names):
        node = d.klass(110 + i * 215, 340, name, [], ["+create_window(): Toplevel"], w=200)
        d.edge(node, base, a_side="top", b_side="bottom", b_off=-210 + i * 60, end="tri")

    # ---------------- lab14_core.py і lab13_core.py
    module = d.klass(
        250, 600, "DataModule14",
        ["+db: Database", "+user_id: int", "+students: Dataset14", "+cassettes: Dataset14", "+clients: Dataset14",
         "+rentals: Dataset14", "+lessons: Dataset14", "+query: QueryRunner"],
        ["+open_all(): None", "+mark(lesson_id: int, completed: bool): None", "+progress(): tuple[int, int]",
         "+add_feedback(message: str): None"], w=420)
    runner = d.klass(250, 960, "QueryRunner", ["-db: Database"],
                     ["+run(sql: str, params): QueryResult", "+search_clients(text: str): QueryResult",
                      "+EXAMPLES: tuple {static}"], w=420)
    result = d.klass(250, 1180, "QueryResult", ["+columns: list[str]", "+rows: list[tuple]", "+truncated: bool"], [], w=330)
    ds14 = d.klass(
        800, 600, "Dataset14",
        ["+defaults: dict", "+cache: dict", "+sort_field: str | None", "+sort_desc: bool",
         "+conditions: list[Condition]", "+filtered: bool", "+total: int"],
        ["+sort_by(name: str, descending: bool): None", "+set_filter(conditions, match_all: bool): None",
         "+clear_filter(): None", "+locate(names, values, partial, ci): bool",
         "+lookup(names, values, results): list | None", "+append_record(values: dict): None",
         "+move_by(n: int): None", "+iterate(): Iterator", "+eof / bof / is_empty: bool"], w=420)
    dataset = d.klass(800, 1080, "Dataset", ["+rows: list[dict]", "+index: int", "+state: str"],
                      ["+open(locate): None", "+post(): None", "+delete(): None"], w=360)
    calc = d.klass(1250, 600, "CalcField", ["+func: Callable", "+fmt: Callable | None"], ["+is_column(): bool"], w=360)
    cond = d.klass(1250, 800, "Condition", ["+field: str", "+op: str", "+value: str"], [], w=300)
    field = d.klass(1650, 600, "Field", ["+name: str", "+kind: str", "+caption: str", "+lookup: Lookup | None"],
                    ["+is_column(): bool"], w=300)

    d.edge(main, module, a_side="bottom", b_side="top", a_off=-183, b_off=-33)           # MainApp -> DataModule14
    d.edge(module, ds14, "datasets", a_side="right", b_side="left", a_off=ds14.cy - module.cy - 38 + 38 - (ds14.cy - module.cy) + (ds14.cy - 38 - ds14.cy) + 0,
           b_off=-38, start="dia_fill", end=None)
    d.edge(module, runner, "query", a_side="bottom", b_side="top", start="dia_fill", end=None)
    d.edge(runner, result, "«create»", a_side="bottom", b_side="top", dashed=True)
    d.edge(ds14, dataset, a_side="bottom", b_side="top", end="tri")                       # Dataset14 -> Dataset
    d.edge(calc, field, a_side="right", b_side="left", a_off=field.cy - calc.cy, end="tri")  # CalcField -> Field
    d.edge(ds14, cond, "conditions", a_side="right", b_side="left", a_off=cond.cy - ds14.cy)
    d.edge(dataset, field, "fields", a_side="right", b_side="bottom", start="dia_fill", end=None)

    # ---------------- lab14.py
    app = d.klass(900, 1440, "Lab14App", ["-module: DataModule14", "-owns_module: bool", "-pages: list[Frame]"],
                  ["+show_page(key: str): None", "+close(): None"], w=420)
    pages = [
        ("FormPage", 230, ["-ds: Dataset14", "-panel: FormPanel"],
         ["+select(name: str): None", "+save(): None", "+delete(): None", "+walk(): None"]),
        ("SortFilterPage", 610, ["-ds: Dataset14"],
         ["+sort(): None", "+apply_filter(): None", "+locate(): None", "+lookup(): None"]),
        ("QueryPage", 990, ["-runner: QueryRunner"], ["+execute(): None", "+live_search(): None"]),
        ("CoursePage", 1370, ["-module: DataModule14", "-opener: Callable | None"],
         ["+toggle(): None", "+open_module(): None", "+send(): None"]),
    ]
    nodes = {}
    for i, (name, cx, attrs, methods) in enumerate(pages):
        node = d.klass(cx, 1700, name, attrs, methods, w=300)
        nodes[name] = node
        d.edge(app, node, a_side="bottom", b_side="top", a_off=-150 + i * 100, bend=1650, start="dia_fill", end=None)
    panel = d.klass(230, 1930, "FormPanel", ["-ds: Dataset14", "-widgets: dict"],
                    ["+bind(ds: Dataset14): None", "+refresh(): None", "+collect(): None"], w=300)
    grid = d.klass(990, 1930, "ResultGrid", ["-tree: Treeview"], ["+show(result: QueryResult): None"], w=300)
    d.edge(nodes["FormPage"], panel, a_side="bottom", b_side="top", start="dia_fill", end=None)
    d.edge(nodes["QueryPage"], grid, a_side="bottom", b_side="top", start="dia_fill", end=None)
    d.note(1560, 1560, "Умовні позначення:\n+ public,  # protected,  - private\n"
           "порожній трикутник - узагальнення;\nзаповнений ромб - композиція\n"
           "Lab14App і MainApp отримують спільний DataModule14\n(поля module і data).", w=520, h=150)
    finish(d, "lab14_01_classes.svg", "Рисунок 1 - Діаграма класів інформаційної системи вивчення програмування")


def open_activity() -> None:
    d = Diagram()
    s = d.start(500, 40)
    a1 = d.box(500, 130, "Прочитати записи таблиці (SELECT)", w=380)
    a2 = d.box(500, 220, "Завантажити кеш обчислюваних полів (loader)", w=440)
    q1 = d.diamond(500, 350, "Фільтр увімкнено?", w=300)
    yes1 = d.box(920, 350, "Залишити записи, що задовольняють\nумови (І / АБО)", w=360)
    q2 = d.diamond(500, 520, "Задано сортування?", w=300)
    yes2 = d.box(920, 520, "Відсортувати (порожні значення - в кінець)", w=400)
    a3 = d.box(500, 690, "Стати на запис за ключем (locate)", w=380)
    a4 = d.box(500, 780, "Повідомити підписників: notify(\"data\")", w=400)
    e = d.end(500, 880)
    d.edge(s, a1)
    d.edge(a1, a2)
    d.edge(a2, q1)
    d.edge(q1, yes1, "Так", a_side="right", b_side="left")
    d.edge(q1, q2, "Ні")
    d.edge(yes1, q2, a_side="bottom", b_side="top")
    d.edge(q2, yes2, "Так", a_side="right", b_side="left")
    d.edge(q2, a3, "Ні")
    d.edge(yes2, a3, a_side="bottom", b_side="right")
    d.edge(a3, a4)
    d.edge(a4, e)
    finish(d, "lab14_02_open_activity.svg", "Рисунок 2 - Діаграма активності відкриття набору даних Dataset14")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    classes()
    open_activity()
    (OUT / "captions.txt").write_text("\n".join(CAPTIONS), encoding="utf-8")
    print("Підписи до рисунків:", OUT / "captions.txt")


if __name__ == "__main__":
    main()
