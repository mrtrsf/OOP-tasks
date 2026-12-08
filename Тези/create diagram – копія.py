"""
build_system_diagrams.py - будує діаграми інформаційної системи вивчення програмування
(у стилі ваших зразків) і зберігає їх у папку diagrams_out/ поруч зі скриптом.

Запуск:  python build_system_diagrams.py
Потрібно: Python 3.13 (тільки стандартна бібліотека) і файл uml_kit.py поруч.
"""
from __future__ import annotations

from pathlib import Path

from uml_kit import Diagram, sequence_diagram

OUT = Path(__file__).with_name("diagrams_out")
CAPTIONS: list[str] = []


def finish(d: Diagram, filename: str, caption: str) -> None:
    d.save(OUT / filename)
    CAPTIONS.append(f"{filename}\n  Рис. {len(CAPTIONS) + 1}. {caption}\n  Джерело: опрацьовано власне\n")
    print("Створено:", OUT / filename)


# 1. Діаграма використання (варіанти використання UC01-UC15 і три ролі)
def use_case() -> None:
    d = Diagram()
    W = 350
    student = d.box(110, 400, "Студент", w=130)
    teacher = d.box(850, 260, "Викладач", w=130)
    admin = d.box(850, 700, "Адміністратор", w=170)

    col_a = [
        "UC01 Створення облікового запису", "UC02 Вхід до системи", "UC03 Пошук курсу",
        "UC04 Запис на курс", "UC05 Вивчення теми", "UC06 Подання розв’язку та перевірка",
        "UC07 Перегляд історії спроб", "UC08 Перегляд власного прогресу",
        "UC09 Читання коментаря викладача",
    ]
    for i, text in enumerate(col_a):
        n = d.box(470, 80 + i * 80, text, w=W)
        d.edge(student, n, a_side="right", b_side="left", straight=True)

    col_b = [
        "UC10 Створення та зміна курсу", "UC11 Додавання або зміна матеріалу",
        "UC12 Створення завдання і тестів", "UC13 Перегляд результатів групи",
        "UC14 Коментування роботи студента",
    ]
    for i, text in enumerate(col_b):
        n = d.box(1190, 100 + i * 80, text, w=W)
        d.edge(teacher, n, a_side="right", b_side="left", straight=True)

    n = d.box(1190, 700, "UC15 Облікові записи та ролі", w=W)
    d.edge(admin, n, a_side="right", b_side="left")
    d.note(1190, 560, "Усі ролі входять до системи\nчерез UC02 «Вхід до системи»", w=W, h=74)
    finish(d, "01_use_case.svg", "Діаграма використання інформаційної системи вивчення програмування")


# 2. Діаграма класів (успадкування, абстрактні класи, композиція, асоціації)
def class_diagram() -> None:
    d = Diagram()
    account = d.klass(
        520, 40, "Account",
        ["-integer user_id", "-string username", "-string email",
         "-string password_hash", "-string role", "-timestamp created_at"],
        ["+register()", "+login()", "+openWorkspace()"], w=300, abstract=True)
    course = d.klass(
        1300, 40, "Course",
        ["-integer course_id", "-string title", "-string language", "-string level",
         "-boolean published"],
        ["+publish()", "+archive()"])

    student = d.klass(170, 470, "Student", ["-string group_name"],
                      ["+submitSolution()", "+viewProgress()", "+openWorkspace()"])
    admin = d.klass(520, 470, "Administrator", ["-string access_level"],
                    ["+manageAccounts()", "+assignRole()", "+openWorkspace()"])
    teacher = d.klass(870, 470, "Teacher", ["-list groups"],
                      ["+createCourse()", "+commentWork()", "+openWorkspace()"])
    lesson = d.klass(
        1300, 470, "Lesson",
        ["-integer lesson_id", "-integer course_id", "-string title", "-string content",
         "-string code_example"],
        ["+displayContent()", "+executeCode()"])

    progress = d.klass(
        520, 800, "UserProgress",
        ["-integer progress_id", "-integer user_id", "-integer lesson_id",
         "-boolean completed", "-timestamp completed_at"],
        ["+markCompleted()", "+getProgress()"])
    feedback = d.klass(
        170, 800, "Feedback",
        ["-integer feedback_id", "-integer user_id", "-string name", "-string email",
         "-string message", "-timestamp created_at"],
        ["+sendFeedback()"])
    task = d.klass(1300, 800, "Task",
                   ["-integer task_id", "-integer lesson_id", "-string statement"],
                   ["+check(code)"], abstract=True)
    code_task = d.klass(1650, 800, "CodeTask", ["-list tests", "-float time_limit"],
                        ["+check(code)"])

    # успадкування (порожній трикутник біля базового класу)
    d.edge(student, account, a_side="top", b_side="bottom", b_off=-100, end="tri")
    d.edge(admin, account, a_side="top", b_side="bottom", end="tri")
    d.edge(teacher, account, a_side="top", b_side="bottom", b_off=100, end="tri")
    d.edge(code_task, task, a_side="left", b_side="right", a_off=task.cy - code_task.cy, end="tri")

    # композиція та асоціації
    d.edge(course, lesson, "містить", start="dia_fill", end=None)
    d.edge(lesson, task, "має завдання")
    d.edge(teacher, course, "створює", a_side="right", b_side="left", bend=1050)
    d.edge(student, feedback, "надсилає", a_off=-60, b_off=-60)
    d.edge(student, progress, "має", a_off=60, bend=720)
    d.edge(progress, lesson, "стосується", a_side="right", b_side="left", b_off=40, bend=1110)
    finish(d, "02_class_diagram.svg", "Діаграма класів інформаційної системи вивчення програмування")


# 3. Діаграма послідовностей (виконання коду студентом)
def sequence() -> None:
    d = sequence_diagram(
        ["Студент", "Interface", "CodeEditor", "CodeExecutor", "UserProgress"],
        [
            ("Студент", "Interface", "Обрати мову програмування", False),
            ("Interface", "CodeEditor", "Оновити редактор", False),
            ("CodeEditor", "Interface", "Підтвердження оновлення", True),
            ("Студент", "CodeEditor", "Ввести код", False),
            ("CodeEditor", "Студент", "Збережено код", True),
            ("Студент", "Interface", "Натиснути «Запустити код»", False),
            ("Interface", "CodeEditor", "Виконати код", False),
            ("CodeEditor", "CodeExecutor", "Обробити код", False),
            ("CodeExecutor", "CodeEditor", "Результат або помилка", True),
            ("CodeEditor", "Interface", "Передати результат", True),
            ("Interface", "Студент", "Показати результат", True),
            ("Interface", "UserProgress", "Зафіксувати зарахування, якщо тести пройдено", False),
            ("UserProgress", "Interface", "Прогрес оновлено", True),
        ],
    )
    finish(d, "03_sequence_diagram.svg", "Діаграма послідовностей виконання коду студентом")


# 4. Діаграма станів уроку (робоча область студента)
def lesson_states() -> None:
    d = Diagram()
    s = d.start(700, 40)
    s1 = d.state(700, 165, "Відображений",
                 ["вхід / показати матеріал уроку",
                  "дія / показати шаблон прикладу коду"])
    s2 = d.state(700, 335, "Редагування коду",
                 ["вхід / відкрити редактор коду",
                  "дія / приймати введення, зберігати код",
                  "вихід / зберегти поточну версію коду"])
    s3 = d.state(700, 510, "Виконання коду",
                 ["вхід / передати код у CodeExecutor",
                  "дія / виконати код ізольовано"])
    s4 = d.state(700, 670, "Код виконаний",
                 ["вхід / отримати результат виконання",
                  "дія / запустити тести завдання"])
    d1 = d.diamond(700, 830, "Виконано без збою?", w=280)
    d2 = d.diamond(700, 1000, "Усі тести пройдено?", w=300)
    f1 = d.state(200, 830, "Збій або ліміт",
                 ["вхід / показати помилку або ліміт",
                  "дія / вказати тип і місце збою"], w=300)
    f2 = d.state(1200, 1000, "Тести не пройдено",
                 ["вхід / показати невдалі тести",
                  "дія / порівняти очікуване й фактичне"], w=300)
    s5 = d.state(700, 1170, "Урок зараховано",
                 ["вхід / позначити урок зарахованим",
                  "дія / оновити прогрес (UserProgress)"])
    e = d.end(700, 1300)
    e2 = d.end(1250, 165)

    d.edge(s, s1, "Вибір уроку")
    d.edge(s1, s2, "Початок редагування коду")
    d.edge(s2, s1, "Скинути код до шаблону", a_side="left", b_side="left", a_off=-25, bend=480)
    d.edge(s2, s3, "Запуск коду")
    d.edge(s3, s4, "Виконання завершено")
    d.edge(s4, d1)
    d.edge(d1, f1, "Ні", a_side="left", b_side="right")
    d.edge(f1, s2, "Виправлення коду", a_side="top", b_side="left", b_off=25)
    d.edge(d1, d2, "Так")
    d.edge(d2, f2, "Ні", a_side="right", b_side="left")
    d.edge(f2, s2, "Редагування за результатами тестів", a_side="top", b_side="right")
    d.edge(d2, s5, "Так")
    d.edge(s5, e, "Закриття уроку")
    d.edge(s1, e2, "Закриття уроку без запуску", a_side="right", b_side="left")
    finish(d, "04_state_lesson.svg", "Діаграма станів уроку в робочій області студента")
    
# 5. Діаграма станів спроби (UC06)
def attempt_states() -> None:
    d = Diagram()
    s = d.start(700, 40)
    draft = d.box(700, 130, "Чернетка", w=200)
    queue = d.box(700, 270, "У_черзі", w=200)
    run = d.box(700, 410, "Виконується", w=200)
    ok = d.box(280, 590, "Зараховано", w=200)
    bad = d.box(700, 590, "Не_зараховано", w=200)
    limit = d.box(1120, 590, "Збій_або_ліміт", w=200)
    saved = d.box(700, 770, "Збережено_в_історії", w=240)
    e = d.end(700, 880)
    d.edge(s, draft)
    d.edge(draft, queue, "Подання розв’язку")
    d.edge(queue, run, "Початок перевірки")
    d.edge(run, ok, "Усі тести пройдено", bend=480, label_seg=2)
    d.edge(run, bad, "Тест не пройдено або помилка", label_at=0.8)
    d.edge(run, limit, "Перевищено ліміт часу чи пам’яті", bend=480, label_seg=2)
    d.edge(ok, saved, a_side="bottom", b_side="left")
    d.edge(bad, saved)
    d.edge(limit, saved, a_side="bottom", b_side="right")
    d.edge(saved, e, "Запис результату")
    finish(d, "05_state_attempt.svg", "Діаграма станів спроби розв’язання завдання")


# 6. Діаграма активності (запуск і перевірка коду)
def activity() -> None:
    d = Diagram()
    s = d.start(520, 40)
    a1 = d.box(520, 130, "Обрати урок")
    a2 = d.box(520, 220, "Ввести код")
    a3 = d.box(520, 310, "Запустити код")
    q1 = d.diamond(520, 440, "Код коректний?", w=230)
    err = d.box(200, 600, "Показати помилку")
    tests = d.box(840, 600, "Виконати тести")
    q2 = d.diamond(840, 740, "Усі тести пройдено?", w=260)
    fail = d.box(560, 890, "Показати невдалі тести")
    okb = d.box(1120, 890, "Зарахувати завдання\nта оновити прогрес", w=250)
    log = d.box(660, 1040, "Записати спробу в історію")
    e = d.end(660, 1140)
    d.edge(s, a1)
    d.edge(a1, a2)
    d.edge(a2, a3)
    d.edge(a3, q1)
    d.edge(q1, err, "Ні", a_side="left", b_side="top")
    d.edge(q1, tests, "Так", a_side="right", b_side="top")
    d.edge(tests, q2)
    d.edge(q2, fail, "Ні", a_side="left", b_side="top")
    d.edge(q2, okb, "Так", a_side="right", b_side="top")
    d.edge(err, log, a_side="bottom", b_side="left")
    d.edge(fail, log, bend=965)
    d.edge(okb, log, a_side="bottom", b_side="right")
    d.edge(log, e)
    finish(d, "06_activity_run_code.svg", "Діаграма активності запуску та перевірки коду")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    use_case()
    class_diagram()
    sequence()
    lesson_states()
    attempt_states()
    activity()
    (OUT / "captions.txt").write_text("\n".join(CAPTIONS), encoding="utf-8")
    print("Підписи до рисунків:", OUT / "captions.txt")


if __name__ == "__main__":
    main()
