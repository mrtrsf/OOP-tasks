"""build_system_diagrams.py — UML/ER diagrams for the АВПЗ learning system.

The script intentionally uses the same explicit block-by-block style as
build_lab14_diagrams.py: create `Diagram`, place elements by coordinates,
connect them with `edge()`, and save SVGs.  It is not an auto-layout tool.

Diagrams are aligned with the local Tkinter + SQLite prototype and its SRS.
The target web architecture is marked as planned; it is not the running app.

Run:      python build_system_diagrams.py
Requires: uml_kit.py (standard library only)
Output:   diagrams_umbrello/ (SVG files + captions.txt)
"""
from __future__ import annotations

from pathlib import Path

from uml_kit import Diagram, Node, sequence_diagram

OUT = Path(__file__).with_name("diagrams_umbrello")
CAPTIONS: list[str] = []


def finish(d: Diagram, filename: str, caption: str, source: str = "Опрацьовано за матеріалами АВПЗ та моделлю застосунку") -> None:
    d.save(OUT / filename)
    CAPTIONS.append(f"{filename}\n  {caption}\n  Джерело: {source}\n")
    print("Створено:", OUT / filename)


def package(d: Diagram, x: float, y: float, w: float, h: float, name: str) -> None:
    """Пакунок: штрихова рамка з «вушком»; малюється перед класами."""
    tab_w = max(150.0, len(name) * 7.2 + 28)
    d.parts.append(
        f'<rect x="{x}" y="{y + 22}" width="{w}" height="{h - 22}" fill="none" '
        f'stroke="#7a7fb8" stroke-width="1.6" stroke-dasharray="9 6"/>'
        f'<rect x="{x}" y="{y}" width="{tab_w}" height="22" fill="#eceefb" '
        f'stroke="#7a7fb8" stroke-width="1.6"/>'
    )
    d.text(x + 12, y + 11, name, 12, anchor="start", weight="bold")
    d._b(x + w, y + h)


def tag(d: Diagram, x: float, y: float, text: str) -> None:
    """Кратність або роль зв'язку, розміщена біля його кінця."""
    d.text(x, y, text, 11, weight="bold", fill="#1f2a8a", halo=True)


def note_anchor(d: Diagram, note: Node, target: Node,
                note_side: str = "left", target_side: str = "right") -> None:
    """Пунктирний якір показує, до якого UML-елемента належить примітка."""
    d.edge(note, target, a_side=note_side, b_side=target_side, dashed=True, end=None)


def use_cases() -> None:
    """Рисунок 1 — Use Case: 15 сценаріїв та три актори системи."""
    d = Diagram(title="Діаграма варіантів використання інформаційної системи")
    d.boundary(300, 90, 1320, 1160, "Інформаційна система для вивчення програмування")

    student = d.actor(125, 460, "Студент", scale=1.05)
    teacher = d.actor(1780, 370, "Викладач", scale=1.05)
    admin = d.actor(1780, 1050, "Адміністратор", scale=1.05)

    # Студентські сценарії. UC02 також використовується іншими ролями.
    student_nodes = [
        d.use_case(650, 190, "UC01  Реєстрація облікового запису", w=470, h=62),
        d.use_case(650, 305, "UC02  Вхід до системи", w=470, h=62),
        d.use_case(650, 420, "UC03  Пошук навчального курсу", w=470, h=62),
        d.use_case(650, 535, "UC04  Запис на курс", w=470, h=62),
        d.use_case(650, 650, "UC05  Вивчення навчальної теми", w=470, h=62),
        d.use_case(650, 765, "UC06  Подання розв'язку та перевірка", w=470, h=62),
        d.use_case(650, 880, "UC07  Перегляд історії спроб", w=470, h=62),
        d.use_case(650, 995, "UC08  Перегляд власного прогресу", w=470, h=62),
        d.use_case(650, 1110, "UC09  Перегляд коментаря викладача", w=470, h=62),
    ]
    for i, node in enumerate(student_nodes):
        if i == 1:
            continue
        d.edge(student, node, a_side="right", b_side="left", straight=True, end=None)
    d.edge(student, student_nodes[1], a_side="right", b_side="left", straight=True, end=None)

    teacher_nodes = [
        d.use_case(1280, 250, "UC10  Створення та редагування курсу", w=500, h=62),
        d.use_case(1280, 430, "UC11  Керування навчальними матеріалами", w=500, h=62),
        d.use_case(1280, 610, "UC12  Створення завдань і тестів", w=500, h=62),
        d.use_case(1280, 790, "UC13  Перегляд результатів групи", w=500, h=62),
        d.use_case(1280, 970, "UC14  Коментування роботи студента", w=500, h=62),
    ]
    for node in teacher_nodes:
        d.edge(node, teacher, a_side="right", b_side="left", straight=True, end=None)
    d.edge(teacher, student_nodes[1], a_side="left", b_side="right", straight=True, end=None)

    admin_node = d.use_case(1280, 1130, "UC15  Керування обліковими записами та ролями", w=520, h=66)
    d.edge(admin_node, admin, a_side="right", b_side="left", straight=True, end=None)
    d.edge(admin, student_nodes[1], a_side="left", b_side="right", straight=True, end=None)

    d.note(980, 1190,
           "Усі три ролі використовують UC02 — вхід до системи.\n"
           "Актори — зовнішні учасники; еліпси — видимі функції системи.", w=510, h=78)
    finish(d, "01_use_case.svg", "Варіанти використання для студента, викладача та адміністратора.",
           "АВПЗ, ЛР №2; перелік UC01–UC15 з архіву")


def application_classes() -> None:
    """Рисунок 2 — UML class diagram фактичних класів Python-застосунку."""
    d = Diagram(title="Діаграма класів програмної реалізації АВПЗ")
    package(d, 30, 70, 520, 770, "пакунок avpz_app.ui — інтерфейс")
    package(d, 620, 70, 540, 770, "пакунок avpz_app.services — логіка")
    package(d, 1230, 70, 1140, 770, "пакунок avpz_app — БД та перевірка")
    package(d, 30, 930, 2340, 510, "пакунок avpz_app.models — моделі предметної області")

    # ---------------- avpz_app/ui.py
    login = d.klass(
        290, 145, "LoginWindow",
        ["+root: Tk", "+db: Database", "+on_success: Callable", "+auth: AuthService",
         "+email / password / status: Entry"],
        ["+login(): None", "-_register(): None", "-_build(): None"], w=450,
    )
    main = d.klass(
        290, 485, "MainWindow",
        ["+root: Tk", "+db: Database", "+user: User", "+on_logout: Callable",
         "+learning: LearningService", "+course_rows: list", "+task_labels: dict"],
        ["-_build_shell(): None", "-_build_student_tabs(): None", "-_build_teacher_tabs(): None",
         "-_build_admin_tabs(): None", "+refresh_progress(): None", "+close(): None"], w=470,
    )

    # ---------------- avpz_app/services.py
    auth = d.klass(
        890, 180, "AuthService", ["+db: Database"],
        ["+login(email, password): User"], w=420,
    )
    learning = d.klass(
        890, 465, "LearningService", ["+db: Database", "+runner: CodeRunner"],
        ["+require_role(user, roles): None", "+submit_solution(user, task_id, code): dict",
         "+create_task(...): int", "+add_feedback(user, message): None"], w=470,
    )

    # ---------------- avpz_app/database.py та code_runner.py
    db = d.klass(
        1510, 160, "Database", ["+conn: sqlite3.Connection", "+path: Path"],
        ["+rows(sql, params): list[Row]", "+row(sql, params): Row | None",
         "+register_student(...): int", "+save_attempt(...): int", "+course_progress(user_id): tuple"], w=500,
    )
    runner = d.klass(
        1510, 490, "CodeRunner", ["+timeout_seconds: float"],
        ["+run_one(source, input): dict", "+check(source, cases): dict", "-_normalize(text): str"], w=500,
    )
    runner_error = d.klass(2110, 495, "CodeRunnerError", [], [], w=280, stereotype="exception")
    runtime_error = d.klass(2110, 690, "RuntimeError", [], [], w=280, stereotype="external")

    # ---------------- avpz_app/models.py
    user = d.klass(
        300, 1030, "User",
        ["+user_id: int", "+full_name: str", "+email: str", "+role: Role",
         "+group_name: str | None", "+is_active: bool"],
        ["+role_label: str"], w=390,
    )
    course = d.klass(
        880, 1030, "Course",
        ["+course_id: int", "+title: str", "+description: str", "+language: str", "+level: str", "+published: bool"],
        [], w=400,
    )
    task = d.klass(
        1460, 1030, "Task",
        ["+task_id: int", "+topic_id: int", "+title: str", "+statement: str", "+difficulty: str",
         "+starter_code: str", "+language: str", "+is_published: bool"],
        [], w=430,
    )
    result = d.klass(
        2070, 1030, "CheckResult",
        ["+status: str", "+summary: str", "+passed_count: int", "+total_count: int", "+duration_ms: int"],
        [], w=390,
    )
    role = d.klass(300, 1280, "Role", ["Literal['student', 'teacher', 'admin']"], [], w=360,
                   stereotype="type")

    # ---------------- Associations, dependencies and multiplicities
    # LoginWindow creates and owns its AuthService; MainWindow owns LearningService.
    d.edge(login, auth, "auth", a_side="right", b_side="left", start="dia_fill", end=None,
           multiplicity_a="1", multiplicity_b="1")
    d.edge(main, learning, "learning", a_side="right", b_side="left", start="dia_fill", end=None,
           multiplicity_a="1", multiplicity_b="1")

    # Services receive the shared Database connection and use CodeRunner.
    d.edge(auth, db, "uses", a_side="right", b_side="left", dashed=True, end="arrow")
    d.edge(learning, db, "reads / writes", a_side="right", b_side="left", dashed=True, end="arrow")
    d.edge(learning, runner, "checks code", a_side="right", b_side="left", start="dia_open", end=None,
           multiplicity_a="1", multiplicity_b="1")
    d.edge(runner, runner_error, "raises", a_side="right", b_side="left", dashed=True, end="arrow")
    d.edge(runner_error, runtime_error, a_side="bottom", b_side="top", end="tri")

    # Current session and typed domain-model dependencies.
    d.edge(main, user, "current user", a_side="bottom", b_side="top", bend=875,
           multiplicity_a="1", multiplicity_b="1")
    d.edge(db, user, "maps user rows", a_side="bottom", b_side="top", dashed=True, end="arrow", bend=890)
    d.edge(user, role, "role", a_side="bottom", b_side="top", dashed=True, end="arrow",
           multiplicity_a="1", multiplicity_b="1")

    class_note = d.note(
        1350, 1380,
        "Видимість: + public, # protected, - private. CodeRunnerError успадковує RuntimeError.\n"
        "Role — Literal-тип, не Python Enum. Course, Task і CheckResult визначені як dataclass-моделі;\n"
        "частина методів БД повертає sqlite3.Row.",
        w=1120, h=96,
    )
    note_anchor(d, class_note, role, note_side="left", target_side="right")
    finish(d, "02_application_classes.svg", "Класи Python-застосунку, пакунки, атрибути, операції та зв'язки.",
           "Фактичні класи avpz_app/ui.py, services.py, database.py, code_runner.py та models.py")


def sequence_submission() -> None:
    """Рисунок 3 — sequence: оброблення подання коду студентом."""
    participants = ["Студент", "MainWindow", "LearningService", "Database", "CodeRunner", "runner_worker"]
    messages = [
        ("Студент", "MainWindow", "Надіслати код", False),
        ("MainWindow", "LearningService", "submit_solution(user, task_id, code)", False),
        ("LearningService", "Database", "get_task(task_id)", False),
        ("Database", "LearningService", "Опубліковане завдання", True),
        ("LearningService", "Database", "Перевірити enrollment", False),
        ("Database", "LearningService", "Курс призначено студенту", True),
        ("LearningService", "Database", "get_test_cases(task_id)", False),
        ("Database", "LearningService", "Набір тестових випадків", True),
        ("LearningService", "CodeRunner", "check(source_code, cases)", False),
        ("CodeRunner", "runner_worker", "Окремий процес Python", False),
        ("runner_worker", "CodeRunner", "Вивід / діагностика / статус", True),
        ("CodeRunner", "LearningService", "Загальний результат тестування", True),
        ("LearningService", "Database", "save_attempt(...)", False),
        ("Database", "LearningService", "attempt_id", True),
        ("LearningService", "MainWindow", "Статус і результати спроби", True),
        ("MainWindow", "Студент", "Показати результат і історію", True),
    ]
    d = sequence_diagram(participants, messages, col_w=300, row_h=54,
                         title="Діаграма послідовності перевірки коду студента")
    d.note(1510, 1110, "Локальна реалізація: кожен тест запускається\nв короткоживучому процесі runner_worker.py.\nЦе навчальний механізм, не production sandbox.", w=470, h=110)
    finish(d, "03_sequence_submission.svg", "Повідомлення між UI, сервісом, базою даних та локальним виконавцем коду.",
           "Вихідний код LearningService.submit_solution() та CodeRunner.check()")


def activity_checking() -> None:
    """Рисунок 4 — activity flow із рішеннями та альтернативними результатами."""
    d = Diagram(title="Діаграма діяльності перевірки програмного коду")
    start = d.start(700, 105)
    a1 = d.box(700, 205, "Отримати код і ідентифікатор завдання", w=470, h=64)
    a2 = d.box(700, 315, "Перевірити роль, доступ до курсу та публікацію завдання", w=560, h=74)
    q1 = d.diamond(700, 450, "Доступ дозволено?", w=310, h=110)
    denied = d.box(250, 450, "Повернути відмову в доступі", w=350, h=64)
    a3 = d.box(700, 605, "Завантажити тестові випадки", w=420, h=62)
    q2 = d.diamond(700, 735, "Тестові випадки наявні?", w=360, h=110)
    no_tests = d.box(250, 735, "Показати повідомлення\nпро відсутність тестів", w=350, h=74)
    a4 = d.box(700, 895, "Запустити код у локальному процесі\nз AST allow-list та timeout", w=460, h=82)
    q3 = d.diamond(700, 1045, "Усі тести пройдено?", w=330, h=110)
    passed = d.box(1150, 1045, "Статус: accepted", w=300, h=64)
    failed = d.box(250, 1045, "Статус: wrong_answer /\ncompile_error / time_limit / security_error", w=410, h=78)
    a5 = d.box(700, 1200, "Зберегти спробу та результати тестів", w=490, h=70)
    a6 = d.box(700, 1320, "Показати підсумок і оновити прогрес", w=460, h=70)
    end = d.end(700, 1440)
    denied_end = d.end(250, 570)
    tests_end = d.end(250, 850)

    d.edge(start, a1)
    d.edge(a1, a2)
    d.edge(a2, q1)
    d.edge(q1, denied, "Ні", a_side="left", b_side="right")
    d.edge(denied, denied_end, a_side="bottom", b_side="top")
    d.edge(q1, a3, "Так", a_side="bottom", b_side="top")
    d.edge(a3, q2)
    d.edge(q2, no_tests, "Ні", a_side="left", b_side="right")
    d.edge(no_tests, tests_end, a_side="bottom", b_side="top")
    d.edge(q2, a4, "Так", a_side="bottom", b_side="top")
    d.edge(a4, q3)
    d.edge(q3, passed, "Так", a_side="right", b_side="left")
    d.edge(q3, failed, "Ні", a_side="left", b_side="right")
    d.edge(passed, a5, a_side="bottom", b_side="right", bend=980)
    d.edge(failed, a5, a_side="bottom", b_side="left", bend=1150)
    d.edge(a5, a6)
    d.edge(a6, end)
    d.note(1290, 1300, "Результати зберігаються в історії спроб.\nСтатуси: accepted, wrong_answer, compile_error,\nruntime_error, time_limit, security_error.", w=420, h=100)
    finish(d, "04_activity_checking.svg", "Послідовність дій, рішення та альтернативні результати локальної перевірки.",
           "Вихідний код LearningService та CodeRunner; обмеження локального runner описані в README")


def attempt_states() -> None:
    """Рисунок 5 — life cycle of an Attempt with terminal outcomes."""
    d = Diagram(title="Діаграма станів спроби виконання завдання")
    start = d.start(700, 90)
    received = d.state(700, 220, "Прийнята", ["entry / зберегти код і автора"], w=390)
    running = d.state(700, 420, "Перевіряється", ["do / виконувати тестові випадки"], w=390)
    accepted = d.state(1350, 700, "Зараховано", ["entry / завершити спробу", "entry / оновити прогрес"], w=390)
    wrong = d.state(700, 700, "Неправильна відповідь", ["entry / зберегти діагностику"], w=390)
    error = d.state(100, 700, "Помилка / заборонена конструкція", ["entry / зберегти діагностику"], w=420)
    timeout = d.state(700, 970, "Перевищено ліміт часу", ["entry / завершити локальний процес"], w=390)
    final_ok = d.end(1350, 930)
    final_wrong = d.end(700, 930)
    final_error = d.end(100, 930)
    final_timeout = d.end(700, 1170)

    d.edge(start, received)
    d.edge(received, running, "запуск перевірки")
    d.edge(running, accepted, "усі тести пройдено", a_side="right", b_side="top", bend=1060)
    d.edge(running, wrong, "є тест, що не пройшов", a_side="bottom", b_side="top")
    d.edge(running, error, "compile / runtime / security / runner error", a_side="left", b_side="top", bend=400)
    d.edge(running, timeout, "timeout", a_side="bottom", b_side="top", bend=560)
    d.edge(accepted, final_ok, a_side="bottom", b_side="top")
    d.edge(wrong, final_wrong, a_side="bottom", b_side="top")
    d.edge(error, final_error, a_side="bottom", b_side="top")
    d.edge(timeout, final_timeout, a_side="bottom", b_side="top")
    d.note(1510, 1120, "Термінальні статуси локального CodeRunner: accepted,\nwrong_answer, compile_error, runtime_error, time_limit,\nsecurity_error. runner_error зводиться до runtime_error.", w=440, h=130)
    finish(d, "05_attempt_states.svg", "Стани спроби та події, що переводять її до відповідного результату.",
           "Вихідний код CodeRunner.check() та таблиця attempts")


def entity(d: Diagram, x: float, y: float, name: str, attrs: list[str], w: float = 330) -> Node:
    """Helper for explicit ER blocks. PK/FK/UK marks are kept in the field text."""
    return d.entity(x + w / 2, y, name, attrs, w=w)


def er_learning_content() -> None:
    """Рисунок 6 — навчальний контент, користувачі, групи та призначення."""
    d = Diagram(title="ER-модель навчального контенту та призначень")
    groups = entity(d, 60, 160, "study_groups", ["PK  group_id", "UQ  name", "description"], 300)
    users = entity(d, 510, 160, "users", ["PK  user_id", "UQ  email", "full_name, role", "FK  group_id",
                                               "CK  role IN (student, teacher, admin)", "CK  is_active IN (0,1)"], 340)
    courses = entity(d, 1040, 160, "courses", ["PK  course_id", "title, language, level", "published", "FK  teacher_id"], 350)
    enrollments = entity(d, 570, 600, "enrollments", ["PK  enrollment_id", "FK  user_id", "FK  course_id", "FK  group_id", "UQ  user_id + course_id"], 370)
    topics = entity(d, 1040, 600, "topics", ["PK  topic_id", "FK  course_id", "title, summary", "position"], 350)
    materials = entity(d, 1510, 600, "materials", ["PK  material_id", "FK  topic_id", "title, body", "sample_code, type, position"], 350)
    tasks = entity(d, 1990, 600, "tasks", ["PK  task_id", "FK  topic_id", "title, statement", "starter_code, language", "time_limit_ms"], 360)
    tests = entity(d, 1990, 1050, "test_cases", ["PK  test_case_id", "FK  task_id", "input_data", "expected_output", "is_active"], 360)

    d.edge(groups, users, "members", a_side="right", b_side="left", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.edge(users, courses, "teacher_id", a_side="right", b_side="left", end=None,
           multiplicity_a="0..*", multiplicity_b="0..1", straight=True)
    d.edge(groups, enrollments, "group assignment", a_side="bottom", b_side="left", end=None,
           multiplicity_a="1", multiplicity_b="0..*", bend=470)
    d.edge(users, enrollments, "student course", a_side="bottom", b_side="top", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.edge(courses, enrollments, "enrolled users", a_side="bottom", b_side="right", end=None,
           multiplicity_a="1", multiplicity_b="0..*", bend=500)
    d.edge(courses, topics, "contains", a_side="bottom", b_side="top", end=None,
           multiplicity_a="1", multiplicity_b="1..*")
    d.edge(topics, materials, "contains", a_side="right", b_side="left", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.edge(topics, tasks, "has tasks", a_side="right", b_side="left", end=None,
           multiplicity_a="1", multiplicity_b="0..*", bend=1850)
    d.edge(tasks, tests, "test set", a_side="bottom", b_side="top", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.note(1600, 1330, "PK — первинний ключ; FK — зовнішній ключ; UQ — унікальність; CK — CHECK-обмеження.\nЗв'язки відповідають таблицям SQLite у Database.SCHEMA.", w=1000, h=76)
    finish(d, "06_er_learning_content.svg", "Сутності курсів, тем, матеріалів, завдань і навчальних призначень.",
           "Фактична схема SQLite: avpz_app/database.py")


def er_attempts() -> None:
    """Рисунок 7 — спроби та результати тестування."""
    d = Diagram(title="ER-модель спроб і результатів автоматичної перевірки")
    users = entity(d, 70, 180, "users", ["PK  user_id", "full_name, email", "role"], 330)
    tasks = entity(d, 1110, 180, "tasks", ["PK  task_id", "FK  topic_id", "title, statement", "language, time_limit_ms"], 360)
    attempts = entity(d, 590, 590, "attempts", ["PK  attempt_id", "FK  student_id", "FK  task_id", "source_code", "status, summary", "submitted_at, duration_ms"], 410)
    tests = entity(d, 1600, 590, "test_cases", ["PK  test_case_id", "FK  task_id", "input_data", "expected_output", "position, is_active"], 360)
    results = entity(d, 990, 1040, "test_results", ["PK  result_id", "FK  attempt_id", "FK  test_case_id (nullable)", "status, expected_output", "actual_output, diagnostics", "duration_ms"], 420)

    d.edge(users, attempts, "submits", a_side="right", b_side="left", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.edge(tasks, attempts, "receives", a_side="bottom", b_side="right", end=None,
           multiplicity_a="1", multiplicity_b="0..*", bend=920)
    d.edge(tasks, tests, "defines", a_side="bottom", b_side="top", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.edge(attempts, results, "produces", a_side="bottom", b_side="left", end=None,
           multiplicity_a="1", multiplicity_b="0..*", bend=950)
    d.edge(tests, results, "checked by", a_side="bottom", b_side="right", end=None,
           multiplicity_a="0..1", multiplicity_b="0..*", bend=1040)
    d.note(760, 1370, "Кожна спроба зберігає надісланий код і загальний статус.\ntest_results містить результат окремого тестового випадку.", w=900, h=78)
    finish(d, "07_er_attempts_results.svg", "Спроби студентів і деталізація результатів кожного тестового випадку.",
           "Фактична схема SQLite: таблиці attempts, test_cases, test_results")


def er_progress_feedback() -> None:
    """Рисунок 8 — progress та feedback."""
    d = Diagram(title="ER-модель прогресу та відгуків")
    users = entity(d, 100, 180, "users", ["PK  user_id", "full_name, email", "role"], 340)
    tasks = entity(d, 1160, 180, "tasks", ["PK  task_id", "FK  topic_id", "title"], 340)
    progress = entity(d, 620, 650, "progress", ["PK  progress_id", "FK  user_id", "FK  task_id", "completed, completed_at",
                                                   "UQ  user_id + task_id", "CK  completed IN (0,1)"], 390)
    feedback = entity(d, 100, 650, "feedback", ["PK  feedback_id", "FK  user_id", "message, created_at"], 340)

    d.edge(users, feedback, "sends", a_side="bottom", b_side="top", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.edge(users, progress, "has progress", a_side="right", b_side="left", end=None,
           multiplicity_a="1", multiplicity_b="0..*")
    d.edge(tasks, progress, "tracked for", a_side="bottom", b_side="right", end=None,
           multiplicity_a="1", multiplicity_b="0..*", bend=940)
    d.note(1110, 1050, "Прогрес зберігається окремо для пари\nкористувач + завдання. Відгук належить користувачу.", w=700, h=78)
    finish(d, "08_er_progress_feedback.svg", "Збереження виконання завдань і повідомлень студентів.",
           "Фактична схема SQLite: таблиці progress та feedback")


def component_architecture() -> None:
    """Рисунок 9 — component view of the implemented local desktop prototype."""
    d = Diagram(title="Компонентна архітектура локального прототипу")
    ui = d.component(330, 330, "«component»\nTkinter UI\nLoginWindow / MainWindow", 360, 160)
    services = d.component(900, 330, "«component»\nAuthService\nLearningService", 360, 160)
    database = d.component(1490, 190, "«component»\nDatabase\nSQLite persistence", 360, 160)
    runner = d.component(1490, 510, "«component»\nCodeRunner\nlocal worker process", 360, 160)
    worker = d.box(2050, 510, "«artifact»\nrunner_worker.py", w=300, h=110)
    dbfile = d.box(2050, 190, "«artifact»\navpz_learning.db", w=300, h=110)

    d.edge(ui, services, "service calls", a_side="right", b_side="left", end="arrow")
    d.edge(services, database, "SQL read / write", a_side="right", b_side="left", end="arrow", bend=1200)
    d.edge(services, runner, "source + test cases", a_side="right", b_side="left", end="arrow", bend=1200)
    d.edge(runner, worker, "subprocess", a_side="right", b_side="left", end="arrow")
    d.edge(database, dbfile, "persist", a_side="right", b_side="left", end="arrow")
    d.note(1020, 800, "Фактично реалізований варіант: локальний застосунок\nTkinter + SQLite; ізольований процес — навчальний обмежений runner,\nне повноцінна production sandbox-інфраструктура.", w=1120, h=110)
    finish(d, "09_component_architecture.svg", "Компоненти фактичної локальної реалізації та їхні інтерфейси.",
           "Реалізовані модулі avpz_app/ui.py, services.py, database.py та code_runner.py")


def deployment_local() -> None:
    """Рисунок 10 — deployed runtime for the actual desktop application."""
    d = Diagram(title="Діаграма впровадження локального прототипу")
    pc = d.device(900, 380, "«device»\nПерсональний комп'ютер\nWindows / Linux", 1280, 500)
    app = d.component(550, 330, "Python 3\nTkinter application\nmain.py", 360, 150)
    db = d.box(1110, 250, "SQLite database\navpz_learning.db", w=310, h=110)
    worker = d.component(1120, 480, "Python subprocess\nrunner_worker.py", 350, 140)
    d.edge(app, db, "sqlite3", a_side="right", b_side="left", end="arrow")
    d.edge(app, worker, "subprocess.run()", a_side="right", b_side="left", end="arrow", dashed=True)
    d.note(900, 760, "Розгортання локальне: веббраузер, віддалений API\nта окремий сервер у поточній реалізації відсутні.", w=760, h=78)
    finish(d, "10_deployment_local.svg", "Фізичне розміщення локальної програми, бази SQLite та процесу перевірки.",
           "Фактична конфігурація main.py / avpz_app")


def target_web_architecture() -> None:
    """Рисунок 11 — SRS target web architecture, explicitly marked as planned."""
    d = Diagram(title="Цільова вебархітектура за SRS — запроєктовано")
    browser = d.device(240, 330, "«device»\nПристрій користувача\nБраузер", 340, 210)
    api = d.component(800, 330, "«component»\nWeb UI + API\nавтентифікація / бізнес-логіка", 400, 170)
    database = d.component(1430, 190, "«component»\nРеляційна БД\nнавчальні дані та результати", 390, 160)
    sandbox = d.component(1430, 560, "«component»\nІзольований виконавець\nPython 3 + ліміти ресурсів", 430, 170)
    d.edge(browser, api, "HTTPS", a_side="right", b_side="left", end="arrow")
    d.edge(api, database, "SQL", a_side="right", b_side="left", end="arrow", bend=1160)
    d.edge(api, sandbox, "код + тести", a_side="right", b_side="left", end="arrow", bend=1160)
    d.note(2070, 340, "ЗАПРОЄКТОВАНО\nЦе цільова клієнт-серверна\nмодель з SRS, а не склад\nпоточного Tkinter-застосунку.", w=430, h=150)
    finish(d, "11_target_web_architecture.svg", "Цільова клієнт-серверна модель майбутньої вебверсії. Запроєктовано, не реалізовано у поточному прототипі.",
           "SRS v1.0; не реалізовано у локальному прототипі")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    use_cases()
    application_classes()
    sequence_submission()
    activity_checking()
    attempt_states()
    er_learning_content()
    er_attempts()
    er_progress_feedback()
    component_architecture()
    deployment_local()
    target_web_architecture()
    (OUT / "captions.txt").write_text("\n".join(CAPTIONS) + "\n", encoding="utf-8")
    print(f"Готово: {len(CAPTIONS)} SVG-діаграм у {OUT}")


if __name__ == "__main__":
    main()
