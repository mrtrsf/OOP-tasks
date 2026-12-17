"""Generate UML/SVG diagrams for the АВПЗ programming-learning system.

Run from the project root with: python build_diagrams.py
Only the Python standard library is required. Output: diagrams/*.svg and index.md.
"""
from __future__ import annotations

from pathlib import Path

from diagram_builder import Diagram, sequence_diagram

OUT = Path(__file__).with_name("diagrams")
CAPTIONS: list[str] = []


def save(diagram: Diagram, filename: str, caption: str, status: str = "Проєктна модель") -> None:
    path = diagram.save(OUT / filename)
    CAPTIONS.append(f"- **{filename}** — {caption} ({status}).")
    print(f"Створено: {path}")


def use_case_diagram() -> None:
    d = Diagram(1780, 1200, "Варіанти використання інформаційної системи")
    d.rect(350, 88, 1330, 1030, fill="#fbfefb", stroke="#17864b", width=2, radius=18)
    d.text(1015, 120, "Інформаційна система для вивчення програмування", size=19, weight="bold", fill="#133b2b")

    student = d.actor(140, 300, "Студент", scale=1.05)
    teacher = d.actor(1650, 290, "Викладач", scale=1.0)
    admin = d.actor(1650, 850, "Адміністратор", scale=1.0)

    student_cases = [
        ("UC01  Створення облікового запису", 190),
        ("UC02  Вхід до системи", 285),
        ("UC03  Перегляд курсів і тем", 380),
        ("UC04  Перегляд навчального матеріалу", 475),
        ("UC05  Перегляд практичного завдання", 570),
        ("UC06  Введення та надсилання коду", 665),
        ("UC07  Перегляд результату перевірки", 760),
        ("UC08  Перегляд історії спроб", 855),
        ("UC09  Перегляд власного прогресу", 950),
    ]
    for label, y in student_cases:
        node = d.use_case(720, y, label, w=520, h=58)
        d.connect(student, node, a_side="right", b_side="left", marker=None)

    teacher_cases = [
        ("UC10  Створення та редагування курсу", 220),
        ("UC11  Керування матеріалами", 345),
        ("UC12  Створення завдань і тестів", 470),
        ("UC13  Перегляд успішності груп", 595),
        ("UC14  Призначення студентів до курсів і груп", 720),
    ]
    for label, y in teacher_cases:
        node = d.use_case(1300, y, label, w=500, h=58)
        d.connect(node, teacher, a_side="right", b_side="left", marker=None)

    admin_case = d.use_case(1300, 950, "UC15  Керування обліковими записами та ролями", w=560, h=62)
    d.connect(admin_case, admin, a_side="right", b_side="left", marker=None)

    note = d.note(385, 1015, "Усі ролі проходять авторизацію (UC02).\nРеєстрація доступна до створення облікового запису.", w=510, h=72)
    d.connect(note, student, a_side="top", b_side="bottom", marker=None, dashed=True)
    save(d, "01_use_cases.svg", "15 варіантів використання для трьох основних ролей; перелік адаптовано з наявної UML-моделі АВПЗ.")


def class_domain_diagram() -> None:
    d = Diagram(1680, 1000, "Діаграма класів навчального контенту")
    d.text(840, 82, "Класи та асоціації, що формують структуру навчального курсу", size=13, fill="#587a66", italic=True)
    course = d.class_box(110, 190, "Course", ["- course_id: int", "- title: str", "- language: str", "- level: str", "- published: bool"], ["+ list_topics()", "+ publish()"], w=340)
    topic = d.class_box(670, 190, "Topic", ["- topic_id: int", "- course_id: int", "- title: str", "- summary: str", "- position: int"], ["+ list_materials()", "+ list_tasks()"], w=340)
    material = d.class_box(1230, 190, "Material", ["- material_id: int", "- topic_id: int", "- title: str", "- body: text", "- sample_code: text"], ["+ display()"], w=340)
    task = d.class_box(670, 620, "Task", ["- task_id: int", "- topic_id: int", "- title: str", "- statement: text", "- starter_code: text", "- language: str"], ["+ submit()", "+ check()"], w=340)
    testcase = d.class_box(1230, 620, "TestCase", ["- test_case_id: int", "- task_id: int", "- input_data: text", "- expected_output: text", "- is_active: bool"], ["+ compare()"], w=340)
    d.connect(course, topic, label="1 : 1..*", a_side="right", b_side="left", marker=None)
    d.connect(topic, material, label="1 : 0..*", a_side="right", b_side="left", marker=None)
    d.connect(topic, task, label="1 : 0..*", a_side="bottom", b_side="top", marker=None)
    d.connect(task, testcase, label="1 : 1..*", a_side="right", b_side="left", marker=None)
    d.note(110, 900, "Один курс містить теми; тема може містити навчальні матеріали й завдання.\nКожне завдання має набір тестових випадків для автоматичної перевірки.", w=1460, h=64)
    save(d, "02_learning_content_classes.svg", "Структура курсів, тем, матеріалів, завдань і тестових випадків.", "Модель реалізованого прототипу")


def execution_classes_diagram() -> None:
    d = Diagram(1680, 920, "Діаграма класів перевірки програмного коду")
    user = d.class_box(90, 170, "User", ["- user_id: int", "- full_name: str", "- email: str", "- role: Role", "- group_id: int?"], ["+ authenticate()", "+ role_label"], w=330)
    task = d.class_box(670, 170, "Task", ["- task_id: int", "- title: str", "- statement: text", "- language: str"], ["+ check(code)"], w=330)
    testcase = d.class_box(1250, 170, "TestCase", ["- test_case_id: int", "- task_id: int", "- input_data: text", "- expected_output: text"], ["+ compare()"], w=330)
    attempt = d.class_box(380, 570, "Attempt", ["- attempt_id: int", "- student_id: int", "- task_id: int", "- source_code: text", "- status: str", "- submitted_at: datetime"], ["+ persist()"], w=360)
    result = d.class_box(950, 570, "TestResult", ["- result_id: int", "- attempt_id: int", "- test_case_id: int?", "- status: str", "- actual_output: text", "- diagnostics: text"], ["+ is_passed()"], w=360)
    d.connect(user, attempt, label="1 : 0..*", a_side="right", b_side="left", marker=None)
    d.connect(task, attempt, label="1 : 0..*", a_side="bottom", b_side="top", marker=None)
    d.connect(attempt, result, label="1 : 0..*", a_side="right", b_side="left", marker=None)
    d.connect(testcase, result, label="0..1 : 0..*", a_side="bottom", b_side="top", marker=None)
    d.note(90, 850, "Одна спроба належить одному студенту й одному завданню.\nДля кожного тестового випадку зберігається окремий результат перевірки.", w=1510, h=54)
    save(d, "03_submission_classes.svg", "Класи користувача, завдання, тестового випадку, спроби та результату перевірки.", "Модель реалізованого прототипу")


def user_support_classes_diagram() -> None:
    d = Diagram(1680, 980, "Діаграма класів користувачів і навчального прогресу")
    group = d.class_box(90, 160, "StudyGroup", ["- group_id: int", "- name: str", "- description: str"], ["+ list_members()"], w=330)
    user = d.class_box(670, 160, "User", ["- user_id: int", "- full_name: str", "- email: str", "- role: Role", "- group_id: int?", "- is_active: bool"], ["+ authenticate()"], w=330)
    course = d.class_box(1250, 160, "Course", ["- course_id: int", "- title: str", "- teacher_id: int?", "- published: bool"], ["+ list_topics()"], w=330)
    progress = d.class_box(90, 590, "Progress", ["- progress_id: int", "- user_id: int", "- task_id: int", "- completed: bool", "- completed_at: datetime?"], ["+ update()"], w=330)
    feedback = d.class_box(670, 590, "Feedback", ["- feedback_id: int", "- user_id: int", "- message: text", "- created_at: datetime"], ["+ submit()"], w=330)
    enrollment = d.class_box(1250, 590, "Enrollment", ["- enrollment_id: int", "- user_id: int", "- course_id: int", "- group_id: int?", "- enrolled_at: datetime"], ["+ assign()"], w=330)
    d.connect(group, user, label="1 : 0..*", a_side="right", b_side="left", marker=None)
    d.connect(user, progress, label="1 : 0..*", a_side="bottom", b_side="top", marker=None)
    d.connect(user, feedback, label="1 : 0..*", a_side="bottom", b_side="top", marker=None)
    d.connect(user, enrollment, label="1 : 0..*", a_side="bottom", b_side="top", marker=None)
    d.connect(course, enrollment, label="1 : 0..*", a_side="bottom", b_side="top", marker=None)
    d.note(90, 900, "Роль зберігається в полі User.role: student / teacher / admin. У прототипі це одне облікове ядро,\nа робочий простір визначається після авторизації відповідно до ролі.", w=1490, h=60)
    save(d, "04_user_progress_classes.svg", "Користувачі, групи, призначення курсів, прогрес і відгуки.", "Модель реалізованого прототипу")

def submission_sequence() -> None:
    participants = ["Студент", "Tkinter UI", "LearningService", "CodeRunner", "SQLite"]
    messages = [
        (0, 1, "Обрати завдання та надіслати код"),
        (1, 2, "submit_solution(user, task, code)"),
        (2, 4, "Перевірити доступ до курсу"),
        (4, 2, "Завдання та тестові випадки"),
        (2, 3, "check(code, test_cases)"),
        (3, 3, "Запуск окремого процесу для кожного тесту"),
        (3, 2, "Статус, вивід і діагностика"),
        (2, 4, "Зберегти Attempt і TestResult"),
        (4, 2, "ID спроби та записаний результат"),
        (2, 1, "Показати статус, деталі тестів і прогрес"),
    ]
    d = sequence_diagram(participants, messages, title="Послідовність перевірки програмного коду", width=1620, height=920)
    d.note(70, 790, "Локальна реалізація прототипу: Tkinter → сервіс → локальний CodeRunner → SQLite.\nІзольований виконавець має обмеження та не є промисловою sandbox-системою.", w=1480, h=74)
    save(d, "05_code_submission_sequence.svg", "Обмін повідомленнями під час перевірки коду й збереження спроби.", "Поведінка реалізованого прототипу")


def activity_check() -> None:
    d = Diagram(1200, 1360, "Діаграма діяльності перевірки практичного завдання")
    start = d.initial(600, 92)
    a1 = d.action(600, 180, "Відкрити завдання та редактор", w=390)
    a2 = d.action(600, 285, "Ввести Python 3 код", w=330)
    a3 = d.action(600, 390, "Надіслати розв’язок", w=330)
    q1 = d.diamond_box(600, 510, 280, 120, "Код і завдання\nдоступні?", size=13)
    denied = d.action(975, 510, "Показати повідомлення\nпро відмову", w=300, h=72)
    a4 = d.action(600, 650, "Виконати код для кожного тесту", w=410)
    q2 = d.diamond_box(600, 785, 300, 120, "Усі тести\nпройдено?", size=13)
    passed = d.action(275, 950, "Статус: зараховано", w=270)
    failed = d.action(925, 950, "Статус: не зараховано / помилка", w=390)
    a5 = d.action(600, 1110, "Зберегти спробу та результати", w=400)
    a6 = d.action(600, 1220, "Оновити прогрес і показати результат", w=440)
    end = d.final(600, 1320)

    d.connect(start, a1, a_side="bottom", b_side="top")
    d.connect(a1, a2, a_side="bottom", b_side="top")
    d.connect(a2, a3, a_side="bottom", b_side="top")
    d.connect(a3, q1, a_side="bottom", b_side="top")
    d.connect(q1, denied, a_side="right", b_side="left", label="Ні")
    denied_end = d.final(1125, 660)
    d.path([(denied.cx, denied.y + denied.h), (denied.cx, 610),
            (denied_end.cx, 610), (denied_end.cx, denied_end.cy - 13)], marker_end="arrow")
    d.connect(q1, a4, a_side="bottom", b_side="top", label="Так")
    d.connect(a4, q2, a_side="bottom", b_side="top")
    d.connect(q2, passed, a_side="left", b_side="top", label="Так")
    d.connect(q2, failed, a_side="right", b_side="top", label="Ні")
    d.path([(passed.cx, passed.y + passed.h), (passed.cx, 1060), (a5.x, 1060), (a5.x, a5.y)], marker_end="arrow")
    d.path([(failed.cx, failed.y + failed.h), (failed.cx, 1060), (a5.x + a5.w, 1060), (a5.x + a5.w, a5.y)], marker_end="arrow")
    d.connect(a5, a6, a_side="bottom", b_side="top")
    d.connect(a6, end, a_side="bottom", b_side="top")
    save(d, "06_activity_checking.svg", "Послідовність дій, перевірка доступності, тестування та збереження результату.", "Поведінка реалізованого прототипу")

def er_content_diagram() -> None:
    d = Diagram(1500, 900, "ER-модель навчального контенту")

    def entity(x: int, y: int, name: str, fields: list[str], w: int = 340) -> object:
        h = 46 + len(fields) * 29
        box = d.rect(x, y, w, h, fill="white", stroke="#17864b", width=1.7, radius=3)
        d.rect(x, y, w, 46, fill="#e3f1e7", stroke="#17864b", width=1.2, radius=3)
        d.text(x + w / 2, y + 29, name, size=15, weight="bold", fill="#133b2b")
        d.line(x, y + 46, x + w, y + 46, stroke="#17864b", width=1)
        d.text(x + 12, y + 61, "\n".join(fields), size=12, anchor="start", line_height=21)
        return box

    course = entity(570, 100, "courses", ["PK course_id", "title, description, language", "level, published, teacher_id FK"], 360)
    topic = entity(570, 405, "topics", ["PK topic_id", "FK course_id → courses", "title, summary, position"], 360)
    material = entity(70, 700, "materials", ["PK material_id", "FK topic_id → topics", "title, body, sample_code", "material_type, position"], 360)
    task = entity(570, 700, "tasks", ["PK task_id", "FK topic_id → topics", "title, statement, difficulty", "starter_code, language, time_limit_ms"], 360)
    tests = entity(1070, 700, "test_cases", ["PK test_case_id", "FK task_id → tasks", "input_data, expected_output", "position, is_active"], 360)
    d.connect(course, topic, label="1 : N", a_side="bottom", b_side="top", marker=None)
    d.connect(topic, material, label="1 : N", a_side="bottom", b_side="top", marker=None)
    d.connect(topic, task, label="1 : N", a_side="bottom", b_side="top", marker=None)
    d.connect(task, tests, label="1 : N", a_side="right", b_side="left", marker=None)
    save(d, "07_er_learning_content.svg", "Основні таблиці навчального контенту та їхні зв’язки.", "Реалізована модель SQLite")


def er_enrollment_diagram() -> None:
    d = Diagram(1500, 900, "ER-модель користувачів і призначення курсів")

    def entity(x: int, y: int, name: str, fields: list[str], w: int = 360) -> object:
        h = 46 + len(fields) * 28
        box = d.rect(x, y, w, h, fill="white", stroke="#17864b", width=1.7, radius=3)
        d.rect(x, y, w, 46, fill="#e3f1e7", stroke="#17864b", width=1.2, radius=3)
        d.text(x + w / 2, y + 29, name, size=15, weight="bold", fill="#133b2b")
        d.line(x, y + 46, x + w, y + 46, stroke="#17864b", width=1)
        d.text(x + 12, y + 60, "\n".join(fields), size=12, anchor="start", line_height=21)
        return box

    groups = entity(70, 240, "study_groups", ["PK group_id", "name UNIQUE", "description"])
    users = entity(520, 240, "users", ["PK user_id", "full_name, email UNIQUE", "password_salt, password_hash", "role, group_id FK, is_active"])
    courses = entity(970, 240, "courses", ["PK course_id", "title, language, level", "published, teacher_id FK"])
    enroll = entity(570, 640, "enrollments", ["PK enrollment_id", "FK user_id → users", "FK course_id → courses", "FK group_id → study_groups", "UNIQUE(user_id, course_id)"], 400)
    d.connect(groups, users, label="1 : N", a_side="right", b_side="left", marker=None)
    d.connect(users, enroll, label="1 : N", a_side="bottom", b_side="top", marker=None)
    d.connect(courses, enroll, label="1 : N", a_side="bottom", b_side="right", marker=None)
    d.note(70, 830, "Призначення пов’язує студента з курсом і навчальною групою. Унікальність пари (user_id, course_id)\nне дозволяє створити дубльоване призначення.", w=1400, h=58)
    save(d, "08_er_enrollments.svg", "Зв’язки між навчальними групами, користувачами, курсами та призначеннями.", "Реалізована модель SQLite")


def er_submission_diagram() -> None:
    d = Diagram(1500, 1050, "ER-модель спроб і результатів автоматичної перевірки")

    def entity(x: int, y: int, name: str, fields: list[str], w: int = 360) -> object:
        h = 46 + len(fields) * 28
        box = d.rect(x, y, w, h, fill="white", stroke="#17864b", width=1.7, radius=3)
        d.rect(x, y, w, 46, fill="#e3f1e7", stroke="#17864b", width=1.2, radius=3)
        d.text(x + w / 2, y + 29, name, size=15, weight="bold", fill="#133b2b")
        d.line(x, y + 46, x + w, y + 46, stroke="#17864b", width=1)
        d.text(x + 12, y + 60, "\n".join(fields), size=12, anchor="start", line_height=21)
        return box

    users = entity(60, 160, "users", ["PK user_id", "student account", "role, group_id FK"])
    tasks = entity(1080, 160, "tasks", ["PK task_id", "FK topic_id → topics", "title, statement, starter_code"])
    attempts = entity(570, 510, "attempts", ["PK attempt_id", "FK student_id → users", "FK task_id → tasks", "source_code, status", "submitted_at, duration_ms"], 380)
    tests = entity(1080, 510, "test_cases", ["PK test_case_id", "FK task_id → tasks", "input_data, expected_output"])
    results = entity(570, 830, "test_results", ["PK result_id", "FK attempt_id → attempts", "FK test_case_id → test_cases", "status, actual_output, diagnostics"], 380)
    d.connect(users, attempts, label="1 : N", a_side="right", b_side="left", marker=None)
    d.connect(tasks, attempts, label="1 : N", a_side="left", b_side="right", marker=None)
    d.connect(tasks, tests, label="1 : N", a_side="bottom", b_side="top", marker=None)
    d.connect(attempts, results, label="1 : N", a_side="bottom", b_side="top", marker=None)
    d.connect(tests, results, label="0..1 : N", a_side="bottom", b_side="right", marker=None)
    d.note(60, 1000, "Для кожної спроби зберігається код і загальний статус; окремі записи test_results фіксують результат\nкожного тестового випадку.", w=1380, h=48)
    save(d, "09_er_submissions.svg", "Зв’язки завдань і тестових випадків зі спробами студентів та результатами перевірки.", "Реалізована модель SQLite")


def er_progress_feedback_diagram() -> None:
    d = Diagram(1500, 850, "ER-модель навчального прогресу та відгуків")

    def entity(x: int, y: int, name: str, fields: list[str], w: int = 360) -> object:
        h = 46 + len(fields) * 28
        box = d.rect(x, y, w, h, fill="white", stroke="#17864b", width=1.7, radius=3)
        d.rect(x, y, w, 46, fill="#e3f1e7", stroke="#17864b", width=1.2, radius=3)
        d.text(x + w / 2, y + 29, name, size=15, weight="bold", fill="#133b2b")
        d.line(x, y + 46, x + w, y + 46, stroke="#17864b", width=1)
        d.text(x + 12, y + 60, "\n".join(fields), size=12, anchor="start", line_height=21)
        return box

    users = entity(110, 140, "users", ["PK user_id", "full_name, email", "role, group_id FK"])
    tasks = entity(1030, 140, "tasks", ["PK task_id", "FK topic_id → topics", "title, statement"])
    progress = entity(570, 540, "progress", ["PK progress_id", "FK user_id → users", "FK task_id → tasks", "completed, completed_at", "UNIQUE(user_id, task_id)"], 400)
    feedback = entity(110, 540, "feedback", ["PK feedback_id", "FK user_id → users", "message, created_at"])
    d.connect(users, progress, label="1 : N", a_side="bottom", b_side="left", marker=None)
    d.connect(tasks, progress, label="1 : N", a_side="bottom", b_side="right", marker=None)
    d.connect(users, feedback, label="1 : N", a_side="bottom", b_side="top", marker=None)
    save(d, "10_er_progress_feedback.svg", "Структура збереження завершених завдань і повідомлень користувачів.", "Реалізована модель SQLite")

def local_architecture() -> None:
    d = Diagram(1600, 900, "Архітектура локального прототипу АВПЗ")
    user = d.actor(150, 330, "Користувач")
    ui = d.rounded_box(360, 220, 300, 190, "Tkinter UI\nробочі простори\nстудент / викладач / адміністратор", fill="#e3f1e7", size=14, weight="bold")
    service = d.rounded_box(790, 220, 300, 190, "Сервісний рівень\nAuthService\nLearningService", fill="#f1f8f3", size=14, weight="bold")
    db = d.rounded_box(1220, 120, 300, 150, "SQLite\nкористувачі · курси · контент\nспроби · результати · прогрес", fill="#e3f1e7", size=13, weight="bold")
    runner = d.rounded_box(1220, 440, 300, 170, "CodeRunner\nокремий процес для тесту\nAST allow-list + timeout", fill="#fff8e8", stroke="#caa84a", size=13, weight="bold")
    d.connect(user, ui, marker="arrow")
    d.connect(ui, service, label="виклики сервісів", marker="arrow")
    d.connect(service, db, label="читання / запис", marker="arrow", bend=1160)
    d.connect(service, runner, label="код + тестові дані", marker="arrow")
    d.connect(runner, service, label="статус + вивід", marker="open-arrow", dashed=True, bend=1140)
    d.note(350, 700, "Реалізована конфігурація: локальна desktop-програма на Tkinter + SQLite.\nCodeRunner — навчальний локальний механізм, а не production sandbox.", w=1120, h=92)
    save(d, "11_local_prototype_architecture.svg", "Компоненти фактично реалізованого локального застосунку та напрями обміну даними.", "Реалізовано")


def target_web_architecture() -> None:
    d = Diagram(1600, 820, "Цільова вебархітектура за специфікацією SRS")
    browser = d.rounded_box(80, 260, 270, 170, "Браузер\nкористувацький інтерфейс", fill="#f1f8f3", size=15, weight="bold")
    api = d.rounded_box(460, 260, 300, 170, "Сервер / API\nавтентифікація\nбізнес-логіка", fill="#e3f1e7", size=15, weight="bold")
    db = d.rounded_box(900, 100, 260, 150, "База даних\nкурси · завдання\nкористувачі · результати", fill="#e3f1e7", size=13, weight="bold")
    executor = d.rounded_box(900, 470, 330, 170, "Ізольований виконавець\nPython 3\nресурсні обмеження", fill="#fff8e8", stroke="#caa84a", size=14, weight="bold")
    d.connect(browser, api, label="HTTPS-запити", marker="arrow")
    d.connect(api, db, label="SQL", marker="arrow", bend=830)
    d.connect(api, executor, label="код + тестові випадки", marker="arrow")
    d.connect(executor, api, label="статус / результат", marker="open-arrow", dashed=True, bend=800)
    d.note(1260, 250, "Цільова архітектура\nз SRS. Не є реалізованою\nконфігурацією цього\nлокального прототипу.", w=280, h=150)
    save(d, "12_target_web_architecture.svg", "Цільова клієнт-серверна модель, описана у SRS; відокремлена від фактичної Tkinter-реалізації.", "Запроєктовано, не реалізовано")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    use_case_diagram()
    class_domain_diagram()
    execution_classes_diagram()
    user_support_classes_diagram()
    submission_sequence()
    activity_check()
    er_content_diagram()
    er_enrollment_diagram()
    er_submission_diagram()
    er_progress_feedback_diagram()
    local_architecture()
    target_web_architecture()
    index = "# Діаграми інформаційної системи для вивчення програмування\n\n" + "\n".join(CAPTIONS) + "\n"
    (OUT / "index.md").write_text(index, encoding="utf-8")
    print(f"Готово: {len(CAPTIONS)} SVG-діаграм у {OUT}")


if __name__ == "__main__":
    main()
