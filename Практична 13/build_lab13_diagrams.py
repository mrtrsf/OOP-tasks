"""
build_lab13_diagrams.py - діаграми до звіту з практичної роботи №13 (у стилі ваших діаграм).

Рисунок 1 - діаграма класів (нотація Umbrello: видимість + # -, кратність, композиція,
            агрегація, залежності, пакунки, нотатки з якорями);
Рисунок 2 - схема даних (діаграма «сутність - зв'язок»);
Рисунок 3 - діаграма станів набору даних Dataset;
Рисунок 4 - діаграма активності «Завантаження й збереження фотографії».

Запуск:  python build_lab13_diagrams.py
Потрібно: uml_kit.py поруч. Результат: папка diagrams_lab13/ (SVG + captions.txt).
"""
from __future__ import annotations

from pathlib import Path

from uml_kit import Diagram, Node

OUT = Path(__file__).with_name("diagrams_lab13")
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


def stereo_class(d: Diagram, cx: float, top: float, stereotype: str, name: str,
                 items: list[str], w: float = 260) -> Node:
    """Клас зі стереотипом («exception», «table»): ім'я, стереотип і один відсік рядків."""
    head = 56
    h = head + len(items) * 19 + 16
    n = Node("class", cx, top + h / 2, w, h)
    d.parts.append(
        f'<rect x="{n.left:.1f}" y="{top:.1f}" width="{w}" height="{h}" rx="4" fill="#fff" '
        f'stroke="url(#g)" stroke-width="2.4"/>'
        f'<line x1="{n.left}" y1="{top + head}" x2="{n.right}" y2="{top + head}" stroke="#8a8fd8" stroke-width="1.5"/>'
    )
    d.text(cx, top + 16, f"«{stereotype}»", 12, style="italic")
    d.text(cx, top + 38, name, 15, weight="bold")
    for i, line in enumerate(items):
        d.text(n.left + 14, top + head + 16 + i * 19, line, 13, anchor="start")
    d._b(n.right, n.bottom)
    return n


def tag(d: Diagram, x: float, y: float, text: str) -> None:
    """Кратність або роль біля кінця зв'язку."""
    d.text(x, y, text, 12, weight="bold", fill="#1f2a8a", halo=True)


# ================================================================ 1. діаграма класів
def classes() -> None:
    d = Diagram()
    package(d, 20, 20, 2130, 800, "пакунок lab13_core.py - дані (ADO: з'єднання, набори даних, Data Module)")
    package(d, 20, 870, 2130, 960, "пакунок lab13.py - інтерфейс (візуальні компоненти даних)")

    # ---------------- пакунок lab13_core.py
    field = d.klass(
        640, 90, "Field",
        ["+name: str", "+caption: str", "+kind: str", "+width: int", "+visible: bool", "+form: bool",
         "+required: bool", "+max_len: int", "+key: bool", "+lookup: Lookup | None"],
        ["+is_column(): bool"], w=420)
    lookup = d.klass(200, 250, "Lookup", ["+key_field: str", "+table: str", "+key: str", "+result: str"], [], w=300)
    error = stereo_class(d, 200, 520, "exception", "DatasetError", ["+message: str"], w=300)

    dataset = d.klass(
        1250, 90, "Dataset",
        ["+table: str", "+fields: tuple[Field, ...]", "+key: str", "+rows: list[dict]", "+index: int",
         "+state: str {closed | browse | insert | edit}", "-buffer: dict", "-listeners: list[Callable]",
         "-lookups: dict"],
        ["+open(locate): None", "+refresh(): None", "+close(): None", "+move_to(i: int): None",
         "+first(): None", "+prior(): None", "+next(): None", "+last(): None", "+append(): None",
         "+edit(): None", "+set_value(name: str, raw): None", "+post(): None", "+cancel(): None",
         "+delete(): None", "+value(name: str): Any", "+edit_text(name: str): str",
         "+display(f: Field, row: dict): str", "+subscribe(cb: Callable): None",
         "+unsubscribe(cb: Callable): None"], w=600)
    database = d.klass(1900, 90, "Database", ["+conn: Connection"],
                       ["+query(sql, params): list[Row]", "+lookup_pairs(lookup: Lookup): list",
                        "+close(): None", "-seed(): None"], w=400)
    module = d.klass(
        1900, 420, "DataModule",
        ["+db: Database", "+students: Dataset", "+cassettes: Dataset", "+clients: Dataset", "+rentals: Dataset"],
        ["+open_all(): None", "+close(): None"], w=400)

    # Dataset ◆— Field (композиція): набір даних складається з описів полів
    d.edge(dataset, field, "fields", a_side="left", b_side="right", a_off=field.cy - dataset.cy,
           start="dia_fill", end=None)
    ax, ay = dataset.anchor("left", field.cy - dataset.cy)
    bx, by = field.anchor("right")
    tag(d, ax - 14, ay - 14, "1")
    tag(d, bx + 22, by - 14, "1..*")
    # Field —> Lookup (асоціація, необов'язкова)
    d.edge(field, lookup, "lookup", a_side="left", b_side="right", a_off=lookup.cy - field.cy, dashed=False)
    fx, fy = field.anchor("left", lookup.cy - field.cy)
    lx, ly = lookup.anchor("right")
    tag(d, fx - 24, fy - 14, "0..1")
    tag(d, lx + 12, ly - 14, "1")
    # Dataset —> Database (асоціація: набір даних читає й пише через з'єднання)
    d.edge(dataset, database, "db", a_side="right", b_side="left", a_off=-200, b_off=-200 + dataset.cy - database.cy,
           end="arrow")
    # DataModule ◆— Database (1) і ◆— Dataset (4)
    d.edge(module, database, "db", a_side="top", b_side="bottom", start="dia_fill", end=None)
    mx, my = module.anchor("top")
    tag(d, mx + 14, my - 14, "1")
    tag(d, mx + 14, database.bottom + 20, "1")
    d.edge(module, dataset, "datasets", a_side="left", b_side="right", b_off=module.cy - dataset.cy,
           start="dia_fill", end=None)
    tag(d, module.left - 14, module.cy - 14, "1")
    tag(d, dataset.right + 14, module.cy - 14, "4")
    # залежність від винятку
    d.edge(dataset, error, "«throws»", a_side="left", b_side="right", a_off=error.cy - dataset.cy,
           dashed=True)
    note = d.note(700, dataset.cy + 258,
                  "Dataset = ADOTable + DataSource: поточний запис,\nрежими перегляду / вставки / редагування\n"
                  "і підписники (шаблон «Спостерігач»)", w=420, h=84)
    d.edge(note, dataset, a_side="right", b_side="left", b_off=258, dashed=True, end=None)

    # ---------------- пакунок lab13.py
    app = d.klass(1000, 930, "Lab13App", ["-module: DataModule", "-owns_module: bool"],
                  ["+close(): None"], w=380)
    students = d.klass(420, 1160, "StudentsPage",
                       ["-ds: Dataset", "-pending: bytes | None", "-image: DBImage"],
                       ["+load_photo(): None", "+save_photo(): None", "+show_current(): None"], w=300)
    rentals = d.klass(1100, 1160, "RentalPage", ["+title: str"], ["+block(parent, title, dataset, height)"], w=300)
    schema = d.klass(1760, 1160, "SchemaPage", ["+canvas: Canvas"], ["+table(x, y, name, rows): dict",
                                                                    "+draw(): None"], w=300)
    grid = d.klass(250, 1480, "DBGrid", ["-ds: Dataset", "-fields: list[Field]", "-tree: Treeview"],
                   ["+refresh(kind: str): None", "-selected(event: Event): None"], w=300)
    nav = d.klass(640, 1480, "DBNavigator", ["-ds: Dataset", "-buttons: dict[str, Button]"],
                  ["+update_state(kind: str): None", "-open_dialog(start: Callable): None"], w=300)
    memo = d.klass(1000, 1480, "DBMemo", ["-ds: Dataset", "-field_name: str"], ["+refresh(kind: str): None"], w=280)
    image = d.klass(1330, 1480, "DBImage", ["+photo: PhotoImage | None"], ["+show(data: bytes | None): None"], w=280)
    dialog = d.klass(640, 1720, "RecordDialog", ["-ds: Dataset", "-getters: dict", "-choices: dict"],
                     ["+save(): None", "+cancel(): None"], w=340)

    # Lab13App ◆— сторінки (композиція 1 до 3)
    for page, off in ((students, -120), (rentals, 0), (schema, 120)):
        d.edge(app, page, a_side="bottom", b_side="top", a_off=off, bend=1090, start="dia_fill", end=None)
    tag(d, app.cx - 100, app.bottom + 16, "1")
    tag(d, students.cx + 14, students.top - 14, "1")
    # Lab13App о— DataModule (агрегація: модуль може бути переданий ззовні)
    d.edge(app, module, "module", a_side="right", b_side="bottom", start="dia_open", end=None)
    # сторінки ◆— компоненти
    d.edge(students, grid, a_side="bottom", b_side="top", a_off=-100, b_off=-60, bend=1420, start="dia_fill", end=None)
    d.edge(students, nav, a_side="bottom", b_side="top", a_off=0, b_off=0, bend=1420, start="dia_fill", end=None)
    d.edge(students, image, a_side="bottom", b_side="top", a_off=100, b_off=0, bend=1440, start="dia_fill", end=None)
    d.edge(rentals, memo, a_side="bottom", b_side="top", a_off=0, b_off=60, bend=1420, start="dia_fill", end=None)
    tag(d, rentals.cx + 14, rentals.bottom + 16, "1..*")
    # компоненти --> Dataset (асоціація «підписка на зміни»): коридори між сторінками
    for comp, a_off, b_off in ((grid, -80, -240), (nav, 0, -80), (memo, -120, 80)):
        d.edge(comp, dataset, a_side="top", b_side="bottom", a_off=a_off, b_off=b_off, bend=850)
    d.edge(dialog, dataset, "«use»", a_side="right", b_side="bottom", b_off=240, dashed=True)
    d.edge(nav, dialog, "«create»", a_side="bottom", b_side="top", dashed=True)
    d.note(1740, 1560, "Візуальні класи успадковують tk.Frame\n(RecordDialog - tk.Toplevel).\n"
           "RentalPage містить три пари DBGrid + DBNavigator;\nDBGrid, DBNavigator, DBMemo і StudentsPage\n"
           "підписуються на Dataset: subscribe()", w=470, h=130)
    d.note(405, 1000, "Умовні позначення (за Umbrello):\n+ public,  # protected,  - private\nпорожній ромб - агрегація,\n"
           "заповнений - композиція\nпунктир зі стрілкою - залежність\n1, 4, 1..* - кратність", w=420, h=150)
    finish(d, "lab13_01_classes.svg", "Рисунок 1 - Діаграма класів додатка управління БД")


# ================================================================ 2. схема даних
def schema() -> None:
    d = Diagram()
    cass = stereo_class(d, 260, 60, "table", "Касети",
                        ["PK  Код_касети: int", "      Назва_касети: text(25)", "      Тип_касети: text(35)",
                         "      Ціна: real", "      Інф_касета: memo"], w=320)
    rent = stereo_class(d, 760, 60, "table", "Прокат",
                        ["PK  Код_операції: auto", "FK  Код_касети: int", "      Дата_видачі: date",
                         "      Дата_прийому: date", "FK  Код_клієнта: int", "      Кількість_копій: int",
                         "      Дата_повернення: date", "      Відмітка_повернення: bool"], w=320)
    cli = stereo_class(d, 1260, 60, "table", "Клієнти",
                       ["PK  Код_клієнта: int", "      ПІБ: text(30)", "      Інф_клієнт: memo"], w=320)
    stud = stereo_class(d, 1760, 60, "table", "Студенти",
                        ["PK  Код: auto", "      Прізвище: text(50)", "      Ім’я: text(50)", "      По батькові: text(50)",
                         "      Дата_народження: date", "      Група: text(20)", "      Фотографія: blob"], w=330)
    # зв'язки «один до багатьох» між полями ключів (рядки полів: заголовок 56 + 16 + 19·i)
    y_cass = cass.top + 56 + 16 + 4
    y_cass_fk = rent.top + 56 + 16 + 19 + 4
    d.edge(cass, rent, a_side="right", b_side="left", a_off=y_cass - cass.cy, b_off=y_cass_fk - rent.cy, end=None)
    d.edge(cli, rent, a_side="left", b_side="right", a_off=(cli.top + 56 + 16 + 4) - cli.cy,
           b_off=(rent.top + 56 + 16 + 19 * 4 + 4) - rent.cy, end=None)
    tag(d, cass.right + 14, y_cass - 12, "1")
    tag(d, rent.left - 14, y_cass_fk - 12, "*")
    tag(d, cli.left - 14, cli.top + 56 + 16 + 4 - 12, "1")
    tag(d, rent.right + 14, rent.top + 56 + 16 + 19 * 4 + 4 - 12, "*")
    d.note(760, 470, "Цілісність даних: у «Прокаті» не можна вказати код касети\nабо клієнта, яких немає в головних таблицях\n"
           "(PRAGMA foreign_keys = ON); використану касету видалити не можна.", w=620, h=90)
    finish(d, "lab13_02_schema.svg", "Рисунок 2 - Схема даних (діаграма «сутність - зв'язок»)")


# ================================================================ 3. стани набору даних
def dataset_states() -> None:
    d = Diagram()
    closed = d.box(200, 330, "closed\n(Active = false)", w=220)
    browse = d.box(700, 330, "browse\n(перегляд)", w=220)
    insert = d.box(1250, 150, "insert\n(новий запис)", w=240)
    edit = d.box(1250, 520, "edit\n(редагування)", w=240)
    d.edge(closed, browse, "open()", a_side="right", b_side="left", a_off=-20, b_off=-20)
    d.edge(browse, closed, "close()", a_side="left", b_side="right", a_off=20, b_off=20)
    d.edge(browse, insert, "append()", a_side="top", b_side="left")
    d.edge(insert, browse, "post() / cancel()", a_side="bottom", b_side="right", b_off=-20)
    d.edge(browse, edit, "edit()", a_side="bottom", b_side="left")
    d.edge(edit, browse, "post() / cancel()", a_side="top", b_side="right", b_off=25)
    d.note(1000, 730, "У режимах insert і edit переміщення по записах заборонено.\n"
           "Якщо post() не вдався (некоректні дані, порушена цілісність),\nнабір даних лишається в тому самому режимі.",
           w=640, h=90)
    finish(d, "lab13_03_dataset_states.svg", "Рисунок 3 - Діаграма станів набору даних Dataset")


# ================================================================ 4. активність «фото»
def photo_activity() -> None:
    d = Diagram()
    s = d.start(500, 40)
    a1 = d.box(500, 130, "Натиснути «Завантажити фото»", w=340)
    a2 = d.box(500, 220, "Діалог вибору файлу (OpenPictureDialog)", w=380)
    q1 = d.diamond(500, 350, "Файл обрано?", w=240)
    a3 = d.box(500, 490, "Прочитати байти файлу, показати в DBImage", w=420)
    a4 = d.box(500, 580, "Натиснути «Зберегти фото»", w=340)
    q2 = d.diamond(500, 710, "Фото завантажено\nі є поточний запис?", w=320, h=110)
    a5 = d.box(500, 860, "Edit - записати байти в Blob-поле - Post", w=400)
    q3 = d.diamond(500, 990, "Post успішний?", w=240)
    ok = d.box(500, 1130, "Оновити записи, показати фото", w=340)
    e = d.end(500, 1230)
    stop1 = d.end(160, 350)
    warn = d.box(160, 710, "Повідомити: спочатку\nзавантажте фото", w=250)
    stop2 = d.end(160, 800)
    err = d.box(900, 990, "Cancel і повідомлення\nпро помилку", w=260)
    stop3 = d.end(900, 1090)
    d.edge(s, a1)
    d.edge(a1, a2)
    d.edge(a2, q1)
    d.edge(q1, stop1, "Ні", a_side="left", b_side="right")
    d.edge(q1, a3, "Так")
    d.edge(a3, a4)
    d.edge(a4, q2)
    d.edge(q2, warn, "Ні", a_side="left", b_side="right")
    d.edge(warn, stop2)
    d.edge(q2, a5, "Так")
    d.edge(a5, q3)
    d.edge(q3, err, "Ні", a_side="right", b_side="left")
    d.edge(err, stop3)
    d.edge(q3, ok, "Так")
    d.edge(ok, e)
    finish(d, "lab13_04_photo_activity.svg", "Рисунок 4 - Діаграма активності збереження фотографії в БД")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    classes()
    schema()
    dataset_states()
    photo_activity()
    (OUT / "captions.txt").write_text("\n".join(CAPTIONS), encoding="utf-8")
    print("Підписи до рисунків:", OUT / "captions.txt")


if __name__ == "__main__":
    main()
