"""Tkinter user interface for the programming-learning system.

The layout borrows the green, card-based visual language while
replacing its unrelated cassette-rental screens with the learning domain.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Any, Callable

from .database import Database
from .models import User
from .services import AuthService, LearningService

HEADER = "#133b2b"
BG = "#f1f8f3"
DARK = "#133b2b"
GREEN = "#17864b"
PANEL = "#e3f1e7"
CARD = "#f7fbf8"
BORDER = "#a9cdb5"
MUTED = "#587a66"
WHITE = "#ffffff"
FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)


def make_button(
    parent: tk.Misc, text: str, command: Callable[[], None], *, primary: bool = False,
    small: bool = False, state: str = "normal",
) -> tk.Button:
    """Consistent flat button used throughout the interface."""
    if primary:
        return tk.Button(
            parent, text=text, command=command, state=state, bg=GREEN, fg=WHITE,
            activebackground=DARK, activeforeground=WHITE, disabledforeground="#c4d8cb",
            relief="flat", font=FONT_BOLD, cursor="hand2", padx=10, pady=4 if small else 8,
        )
    return tk.Button(
        parent, text=text, command=command, state=state, bg=PANEL, fg=DARK,
        activebackground="#cfe6d6", disabledforeground="#9bb3a5", relief="flat",
        font=FONT, highlightbackground=BORDER, highlightthickness=1, cursor="hand2",
        padx=8, pady=3 if small else 7,
    )


def make_card(parent: tk.Misc) -> tk.Frame:
    return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)


def section_label(parent: tk.Misc, title: str) -> tk.Label:
    return tk.Label(parent, text=title, bg=BG, fg=DARK, font=("Segoe UI", 11, "bold"), anchor="w")


def configure_style(root: tk.Tk) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 8), font=FONT_BOLD, background=PANEL)
    style.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", DARK)])
    style.configure("Treeview", font=FONT, rowheight=27, background=WHITE, fieldbackground=WHITE)
    style.configure("Treeview.Heading", font=FONT_BOLD, background=PANEL, foreground=DARK)
    style.configure("TCombobox", padding=5, font=FONT)
    style.configure("TProgressbar", troughcolor=PANEL, background=GREEN, thickness=12)


class LoginWindow:
    """Login form; successful authentication hands the root window to MainWindow."""

    def __init__(self, root: tk.Tk, db: Database, on_success: Callable[[User], None]) -> None:
        self.root, self.db, self.on_success = root, db, on_success
        self.auth = AuthService(db)
        root.title("Вхід — Інформаційна система для вивчення програмування")
        root.geometry("720x560")
        root.minsize(650, 500)
        root.configure(bg=BG)
        configure_style(root)
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self.root, bg=HEADER, height=130)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="Інформаційна система для вивчення програмування",
            bg=HEADER, fg=WHITE, font=("Segoe UI", 20, "bold"), wraplength=650,
        ).pack(anchor="w", padx=34, pady=(25, 5))
        tk.Label(
            header, text="Python 3 · навчальні матеріали · практичні завдання · автоматична перевірка",
            bg=HEADER, fg="#b9dec5", font=FONT_SMALL,
        ).pack(anchor="w", padx=36)

        card = make_card(self.root)
        card.pack(padx=70, pady=28, fill="both", expand=True)
        tk.Label(card, text="Вхід до системи", bg=CARD, fg=DARK,
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=28, pady=(22, 6))
        tk.Label(card, text="Введіть облікові дані для відкриття робочого простору.",
                 bg=CARD, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=28, pady=(0, 14))

        form = tk.Frame(card, bg=CARD)
        form.pack(fill="x", padx=28)
        tk.Label(form, text="Електронна пошта", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w")
        self.email = tk.Entry(form, font=FONT, relief="solid", bd=1)
        self.email.pack(fill="x", ipady=6, pady=(4, 12))
        self.email.insert(0, "student@demo.local")
        tk.Label(form, text="Пароль", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w")
        self.password = tk.Entry(form, font=FONT, relief="solid", bd=1, show="•")
        self.password.pack(fill="x", ipady=6, pady=(4, 14))
        self.password.insert(0, "student123")
        self.password.bind("<Return>", lambda _event: self.login())
        make_button(form, "Увійти", self.login, primary=True).pack(fill="x", pady=(0, 8))
        make_button(form, "Створити обліковий запис студента", self._register, small=True).pack(fill="x", pady=(0, 8))
        self.status = tk.Label(form, text="", bg=CARD, fg="#b42318", font=FONT_SMALL, anchor="w")
        self.status.pack(fill="x")

        demo = tk.Frame(card, bg=PANEL)
        demo.pack(fill="x", padx=28, pady=(10, 20))
        tk.Label(demo, text="Демонстраційні облікові записи", bg=PANEL, fg=DARK,
                 font=FONT_BOLD).pack(anchor="w", padx=12, pady=(8, 3))
        tk.Label(
            demo,
            text="Студент: student@demo.local / student123     Викладач: teacher@demo.local / teacher123\n"
                 "Адміністратор: admin@demo.local / admin123",
            bg=PANEL, fg=MUTED, font=FONT_SMALL, justify="left",
        ).pack(anchor="w", padx=12, pady=(0, 9))

    def login(self) -> None:
        try:
            user = self.auth.login(self.email.get(), self.password.get())
        except ValueError as exc:
            self.status.configure(text=str(exc))
            return
        self.on_success(user)

    def _register(self) -> None:
        """Register a learner and sign in using the new student account."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Реєстрація студента")
        dialog.geometry("440x330")
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.grab_set()
        card = make_card(dialog)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        fields: dict[str, tk.Entry] = {}
        for key, label, hidden in (
            ("name", "ПІБ", False),
            ("email", "Електронна пошта", False),
            ("password", "Пароль (не менше 8 символів)", True),
        ):
            tk.Label(card, text=label, bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=16, pady=(10, 2))
            entry = tk.Entry(card, font=FONT, show="•" if hidden else "")
            entry.pack(fill="x", padx=16, ipady=5)
            fields[key] = entry

        def submit() -> None:
            try:
                self.db.register_student(fields["name"].get(), fields["email"].get(), fields["password"].get())
                self.email.delete(0, "end")
                self.email.insert(0, fields["email"].get().strip())
                self.password.delete(0, "end")
                self.password.insert(0, fields["password"].get())
                dialog.destroy()
                self.login()
            except Exception as exc:
                messagebox.showerror("Реєстрація", str(exc), parent=dialog)

        make_button(card, "Створити обліковий запис", submit, primary=True).pack(anchor="e", padx=16, pady=16)


class MainWindow:
    """Role-aware application shell and user workflows."""

    def __init__(self, root: tk.Tk, db: Database, user: User, on_logout: Callable[[], None]) -> None:
        self.root, self.db, self.user, self.on_logout = root, db, user, on_logout
        self.learning = LearningService(db)
        self.course_rows = db.list_courses(user)
        self.task_labels: dict[str, int] = {}
        root.title(f"Інформаційна система для вивчення програмування — {user.role_label}")
        root.geometry("1180x800")
        root.minsize(980, 680)
        root.configure(bg=BG)
        configure_style(root)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._build_shell()

    def _build_shell(self) -> None:
        head = tk.Frame(self.root, bg=HEADER)
        head.pack(fill="x")
        top = tk.Frame(head, bg=HEADER)
        top.pack(fill="x", padx=24, pady=(13, 3))
        tk.Label(top, text="Інформаційна система для вивчення програмування", bg=HEADER,
                 fg=WHITE, font=("Segoe UI", 17, "bold")).pack(side="left")
        tk.Label(top, text=f"{self.user.full_name} · {self.user.role_label}", bg=HEADER,
                 fg="#cde8d5", font=FONT_BOLD).pack(side="right")
        bottom = tk.Frame(head, bg=HEADER)
        bottom.pack(fill="x", padx=25, pady=(0, 12))
        if self.user.role == "student":
            done, total = self.db.course_progress(self.user.user_id)
            self.progress_label = tk.Label(bottom, text=f"Прогрес: {done}/{total} завдань", bg=HEADER,
                                           fg=WHITE, font=FONT_BOLD)
            self.progress_label.pack(side="right", padx=(8, 0))
            self.progress = ttk.Progressbar(bottom, maximum=max(total, 1), value=done, length=180)
            self.progress.pack(side="right")
        make_button(bottom, "Вийти", self.on_logout, small=True).pack(side="right", padx=(0, 14))

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=16)
        if self.user.role == "student":
            self._build_student_tabs()
        elif self.user.role == "teacher":
            self._build_teacher_tabs()
        else:
            self._build_admin_tabs()

    # ----- student workspace --------------------------------------------
    def _build_student_tabs(self) -> None:
        self.learning_tab = tk.Frame(self.tabs, bg=BG)
        self.task_tab = tk.Frame(self.tabs, bg=BG)
        self.history_tab = tk.Frame(self.tabs, bg=BG)
        self.feedback_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.learning_tab, text="Навчання")
        self.tabs.add(self.task_tab, text="Практичні завдання")
        self.tabs.add(self.history_tab, text="Історія спроб")
        self.tabs.add(self.feedback_tab, text="Відгук")
        self._student_learning_page()
        self._student_task_page()
        self._student_history_page()
        self._student_feedback_page()
        self._reload_student_task_choices()

    def _student_learning_page(self) -> None:
        page = self.learning_tab
        section_label(page, "Навчальний курс").pack(anchor="w", padx=16, pady=(14, 2))
        course_title = self.course_rows[0]["title"] if self.course_rows else "Немає призначеного курсу"
        tk.Label(page, text=course_title, bg=BG, fg=GREEN, font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=16)
        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=12)
        left = make_card(body)
        left.pack(side="left", fill="y", padx=(0, 10))
        tk.Label(left, text="Теми курсу", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=12, pady=10)
        self.topic_tree = ttk.Treeview(left, columns=("summary",), show="tree", height=18)
        self.topic_tree.pack(fill="y", padx=8, pady=(0, 10))
        self.topic_tree.bind("<<TreeviewSelect>>", self._on_topic_selected)
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        material_card = make_card(right)
        material_card.pack(fill="both", expand=True)
        tk.Label(material_card, text="Навчальні матеріали", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(10, 4))
        self.material_text = tk.Text(material_card, wrap="word", height=12, font=FONT, bg=WHITE,
                                     relief="flat", padx=12, pady=10)
        self.material_text.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self.material_text.configure(state="disabled")
        task_card = make_card(right)
        task_card.pack(fill="x", pady=(10, 0))
        tk.Label(task_card, text="Практичні завдання з обраної теми", bg=CARD, fg=DARK,
                 font=FONT_BOLD).pack(anchor="w", padx=12, pady=(8, 3))
        self.topic_tasks = ttk.Treeview(task_card, columns=("difficulty", "status"), show="headings", height=4)
        self.topic_tasks.heading("difficulty", text="Складність")
        self.topic_tasks.heading("status", text="Стан")
        self.topic_tasks.column("difficulty", width=130, anchor="center")
        self.topic_tasks.column("status", width=130, anchor="center")
        self.topic_tasks.pack(fill="x", padx=10, pady=5)
        self.topic_tasks.bind("<Double-1>", lambda _event: self._open_selected_topic_task())
        make_button(task_card, "Відкрити обране завдання", self._open_selected_topic_task,
                    primary=True, small=True).pack(anchor="e", padx=10, pady=(0, 9))
        self._load_topics()

    def _load_topics(self) -> None:
        self.topic_tree.delete(*self.topic_tree.get_children())
        if not self.course_rows:
            return
        for row in self.db.list_topics(int(self.course_rows[0]["course_id"])):
            self.topic_tree.insert("", "end", iid=str(row["topic_id"]), text=row["title"])
        children = self.topic_tree.get_children()
        if children:
            self.topic_tree.selection_set(children[0])
            self._on_topic_selected()

    def _on_topic_selected(self, _event: object = None) -> None:
        selected = self.topic_tree.selection()
        if not selected:
            return
        topic_id = int(selected[0])
        topic = self.db.row("SELECT * FROM topics WHERE topic_id=?", (topic_id,))
        self.material_text.configure(state="normal")
        self.material_text.delete("1.0", "end")
        if topic:
            self.material_text.insert("end", f"{topic['title']}\n", "heading")
            self.material_text.insert("end", topic["summary"] + "\n\n")
        for material in self.db.list_materials(topic_id):
            self.material_text.insert("end", material["title"] + "\n", "subheading")
            self.material_text.insert("end", material["body"] + "\n\n")
            if material["sample_code"]:
                self.material_text.insert("end", material["sample_code"] + "\n\n", "code")
        self.material_text.tag_configure("heading", font=("Segoe UI", 14, "bold"), foreground=GREEN)
        self.material_text.tag_configure("subheading", font=FONT_BOLD, foreground=DARK)
        self.material_text.tag_configure("code", font=("Consolas", 10), background="#edf5ef", lmargin1=8, lmargin2=8)
        self.material_text.configure(state="disabled")
        self.topic_tasks.delete(*self.topic_tasks.get_children())
        self._topic_task_rows = self.db.list_tasks(topic_id)
        for task in self._topic_task_rows:
            done = self.db.task_progress(self.user.user_id, int(task["task_id"]))
            self.topic_tasks.insert("", "end", iid=str(task["task_id"]), values=(task["difficulty"], "Зараховано" if done else "Не виконано"), text=task["title"])
        # Restore the human-readable title in the first hidden/tree column by rebuilding with show=tree headings.
        self.topic_tasks.configure(show="tree headings")
        self.topic_tasks.heading("#0", text="Завдання")
        for item in self.topic_tasks.get_children():
            task = next((x for x in self._topic_task_rows if int(x["task_id"]) == int(item)), None)
            if task:
                self.topic_tasks.item(item, text=task["title"])

    def _student_task_page(self) -> None:
        page = self.task_tab
        section_label(page, "Виконання практичного завдання").pack(anchor="w", padx=16, pady=(14, 6))
        top = tk.Frame(page, bg=BG)
        top.pack(fill="x", padx=16)
        tk.Label(top, text="Завдання:", bg=BG, fg=DARK, font=FONT_BOLD).pack(side="left")
        self.task_combo = ttk.Combobox(top, state="readonly", width=65)
        self.task_combo.pack(side="left", padx=10)
        self.task_combo.bind("<<ComboboxSelected>>", self._load_task_in_editor)
        self.task_statement = tk.Text(page, height=4, wrap="word", font=FONT, bg=CARD, relief="flat", padx=10, pady=8)
        self.task_statement.pack(fill="x", padx=16, pady=10)
        self.task_statement.configure(state="disabled")
        editor_head = tk.Frame(page, bg=BG)
        editor_head.pack(fill="x", padx=16)
        tk.Label(editor_head, text="Редактор Python 3", bg=BG, fg=DARK, font=FONT_BOLD).pack(side="left")
        self.check_button = make_button(editor_head, "Перевірити розв’язок", self._check_solution, primary=True, small=True)
        self.check_button.pack(side="right")
        self.code_text = tk.Text(page, height=15, wrap="none", font=("Consolas", 10), bg="#fbfdfb",
                                 relief="solid", bd=1, padx=10, pady=8, undo=True)
        self.code_text.pack(fill="both", expand=True, padx=16, pady=8)
        result_head = tk.Frame(page, bg=BG)
        result_head.pack(fill="x", padx=16, pady=(5, 2))
        tk.Label(result_head, text="Результат перевірки", bg=BG, fg=DARK, font=FONT_BOLD).pack(side="left")
        self.result_label = tk.Label(result_head, text="Ще не перевірено", bg=BG, fg=MUTED, font=FONT_BOLD)
        self.result_label.pack(side="right")
        self.result_text = tk.Text(page, height=6, wrap="word", font=FONT_SMALL, bg=CARD, relief="flat", padx=10, pady=8)
        self.result_text.pack(fill="x", padx=16, pady=(0, 12))
        self.result_text.configure(state="disabled")

    def _reload_student_task_choices(self) -> None:
        self.task_labels.clear()
        values: list[str] = []
        for topic in self.db.list_topics(int(self.course_rows[0]["course_id"])) if self.course_rows else []:
            for task in self.db.list_tasks(int(topic["topic_id"])):
                label = f"{task['task_id']} · {task['title']}"
                self.task_labels[label] = int(task["task_id"])
                values.append(label)
        self.task_combo.configure(values=values)
        if values:
            self.task_combo.current(0)
            self._load_task_in_editor()

    def _current_task_id(self) -> int | None:
        return self.task_labels.get(self.task_combo.get())

    def _load_task_in_editor(self, _event: object = None) -> None:
        task_id = self._current_task_id()
        if task_id is None:
            return
        task = self.db.get_task(task_id)
        if not task:
            return
        self.task_statement.configure(state="normal")
        self.task_statement.delete("1.0", "end")
        self.task_statement.insert("end", f"{task['title']} · {task['difficulty']}\n{task['statement']}")
        self.task_statement.configure(state="disabled")
        self.code_text.delete("1.0", "end")
        self.code_text.insert("1.0", task["starter_code"])
        self.result_label.configure(text="Ще не перевірено", fg=MUTED)
        self._set_result_text("")

    def _open_selected_topic_task(self) -> None:
        selected = self.topic_tasks.selection()
        if not selected:
            messagebox.showinfo("Завдання", "Оберіть завдання зі списку.", parent=self.root)
            return
        task_id = int(selected[0])
        label = next((label for label, value in self.task_labels.items() if value == task_id), None)
        if label is None:
            self._reload_student_task_choices()
            label = next((label for label, value in self.task_labels.items() if value == task_id), None)
        if label:
            self.task_combo.set(label)
            self._load_task_in_editor()
            self.tabs.select(self.task_tab)

    def _check_solution(self) -> None:
        task_id = self._current_task_id()
        if task_id is None:
            messagebox.showwarning("Перевірка", "Оберіть практичне завдання.", parent=self.root)
            return
        source = self.code_text.get("1.0", "end-1c")
        self.check_button.configure(state="disabled", text="Перевірка...")
        self.root.update_idletasks()
        try:
            result = self.learning.submit_solution(self.user, task_id, source)
        except Exception as exc:  # show user-safe validation/service errors
            messagebox.showerror("Перевірка", str(exc), parent=self.root)
            return
        finally:
            self.check_button.configure(state="normal", text="Перевірити розв’язок")
        status_labels = {
            "accepted": ("Зараховано", GREEN),
            "wrong_answer": ("Не зараховано", "#b45309"),
            "compile_error": ("Синтаксична помилка", "#b42318"),
            "runtime_error": ("Помилка виконання", "#b42318"),
            "time_limit": ("Перевищено час", "#b42318"),
            "security_error": ("Недозволений код", "#b42318"),
        }
        label, color = status_labels.get(result["status"], ("Помилка перевірки", "#b42318"))
        self.result_label.configure(text=label, fg=color)
        lines = [result["summary"], f"Спроба №{result['attempt_id']} · час перевірки: {result['duration_ms']} мс", ""]
        for index, item in enumerate(result["results"], start=1):
            title = {"passed": "пройдено", "wrong_answer": "не пройдено", "compile_error": "синтаксична помилка",
                     "runtime_error": "помилка виконання", "time_limit": "ліміт часу", "security_error": "обмеження безпеки",
                     "runner_error": "помилка виконавця"}.get(item["status"], item["status"])
            lines.append(f"Тест {index}: {title} ({item['duration_ms']} мс)")
            if item.get("diagnostics"):
                lines.append("  " + item["diagnostics"])
            if item["status"] == "wrong_answer":
                lines.append(f"  Очікувалося: {item['expected']!r}")
                lines.append(f"  Отримано:   {item['actual']!r}")
        self._set_result_text("\n".join(lines))
        self.refresh_progress()
        self._refresh_history()

    def _set_result_text(self, text: str) -> None:
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", text)
        self.result_text.configure(state="disabled")

    def refresh_progress(self) -> None:
        if self.user.role != "student":
            return
        done, total = self.db.course_progress(self.user.user_id)
        self.progress.configure(maximum=max(total, 1), value=done)
        self.progress_label.configure(text=f"Прогрес: {done}/{total} завдань")

    def _student_history_page(self) -> None:
        page = self.history_tab
        section_label(page, "Історія виконання завдань").pack(anchor="w", padx=16, pady=(14, 8))
        self.history_tree = ttk.Treeview(
            page, columns=("date", "status", "duration", "summary"), show="headings", height=17,
        )
        for col, title, width in [
            ("date", "Дата", 180), ("status", "Статус", 130),
            ("duration", "Час, мс", 90), ("summary", "Підсумок", 560),
        ]:
            self.history_tree.heading(col, text=title)
            self.history_tree.column(col, width=width, anchor="w")
        self.history_tree.pack(fill="both", expand=True, padx=16, pady=10)
        self.history_tree.bind("<Double-1>", self._show_attempt_detail)
        make_button(page, "Оновити", self._refresh_history, small=True).pack(anchor="e", padx=16, pady=(0, 10))
        self._refresh_history()

    def _refresh_history(self) -> None:
        if not hasattr(self, "history_tree"):
            return
        self.history_tree.delete(*self.history_tree.get_children())
        for row in self.db.list_attempts(self.user.user_id):
            status = {"accepted": "Зараховано", "wrong_answer": "Не зараховано", "compile_error": "Синтаксична помилка",
                      "runtime_error": "Помилка",
                      "time_limit": "Ліміт часу", "security_error": "Обмеження"}.get(row["status"], row["status"])
            self.history_tree.insert("", "end", iid=str(row["attempt_id"]),
                                     values=(row["submitted_at"], status, row["duration_ms"], row["summary"]))

    def _show_attempt_detail(self, _event: object = None) -> None:
        selected = self.history_tree.selection()
        if not selected:
            return
        attempt_id = int(selected[0])
        rows = self.db.get_attempt_results(attempt_id, self.user.user_id)
        detail = tk.Toplevel(self.root)
        detail.title(f"Результати спроби №{attempt_id}")
        detail.geometry("720x450")
        text = tk.Text(detail, wrap="word", font=FONT, padx=12, pady=10)
        text.pack(fill="both", expand=True)
        for i, row in enumerate(rows, 1):
            text.insert("end", f"Тест {i}: {row['status']}\nОчікувалося: {row['expected_output']!r}\nОтримано: {row['actual_output']!r}\n")
            if row["diagnostics"]:
                text.insert("end", f"Діагностика: {row['diagnostics']}\n")
            text.insert("end", "\n")
        text.configure(state="disabled")

    def _student_feedback_page(self) -> None:
        page = self.feedback_tab
        section_label(page, "Зворотний зв’язок").pack(anchor="w", padx=16, pady=(14, 8))
        tk.Label(page, text="Залиште повідомлення щодо навчальних матеріалів або роботи системи.",
                 bg=BG, fg=MUTED, font=FONT).pack(anchor="w", padx=16)
        self.feedback_text = tk.Text(page, wrap="word", height=10, font=FONT, padx=10, pady=8)
        self.feedback_text.pack(fill="both", expand=True, padx=16, pady=10)
        make_button(page, "Надіслати відгук", self._send_feedback, primary=True).pack(anchor="e", padx=16, pady=(0, 14))

    def _send_feedback(self) -> None:
        try:
            self.learning.add_feedback(self.user, self.feedback_text.get("1.0", "end-1c"))
        except Exception as exc:
            messagebox.showerror("Відгук", str(exc), parent=self.root)
            return
        self.feedback_text.delete("1.0", "end")
        messagebox.showinfo("Відгук", "Повідомлення збережено.", parent=self.root)

    # ----- teacher workspace --------------------------------------------
    def _build_teacher_tabs(self) -> None:
        self.teacher_materials_tab = tk.Frame(self.tabs, bg=BG)
        self.teacher_tasks_tab = tk.Frame(self.tabs, bg=BG)
        self.teacher_results_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.teacher_materials_tab, text="Курси й матеріали")
        self.tabs.add(self.teacher_tasks_tab, text="Практичні завдання")
        self.tabs.add(self.teacher_results_tab, text="Успішність групи")
        self._teacher_materials_page()
        self._teacher_task_page()
        self._teacher_results_page()

    def _teacher_materials_page(self) -> None:
        page = self.teacher_materials_tab
        section_label(page, "Керування навчальним контентом").pack(anchor="w", padx=16, pady=(14, 8))
        card = make_card(page)
        card.pack(fill="both", expand=True, padx=16, pady=8)
        tk.Label(card, text="Курс", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(12, 2))
        self.teacher_course_map = {str(row["title"]): int(row["course_id"]) for row in self.course_rows}
        self.teacher_course_combo = ttk.Combobox(card, values=list(self.teacher_course_map), state="readonly")
        self.teacher_course_combo.pack(fill="x", padx=14)
        self.teacher_course_combo.bind("<<ComboboxSelected>>", self._load_teacher_course_fields)
        if self.teacher_course_map:
            self.teacher_course_combo.current(0)
        tk.Label(card, text="Назва та опис курсу", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(7, 2))
        course_row = tk.Frame(card, bg=CARD)
        course_row.pack(fill="x", padx=14)
        self.teacher_course_title = tk.Entry(course_row, font=FONT)
        self.teacher_course_title.pack(side="left", fill="x", expand=True, ipady=4)
        self.teacher_course_description = tk.Entry(course_row, font=FONT)
        self.teacher_course_description.pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=4)
        self.teacher_course_description.insert(0, "Короткий опис курсу")
        course_actions = tk.Frame(card, bg=CARD)
        course_actions.pack(fill="x", padx=14, pady=(4, 7))
        make_button(course_actions, "Новий курс", self._new_teacher_course, small=True).pack(side="left")
        make_button(course_actions, "Зберегти курс", self._save_teacher_course, primary=True, small=True).pack(side="right")
        self._load_teacher_course_fields()

        tk.Label(card, text="Теми обраного курсу", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(8, 2))
        self.teacher_topic_editor_map: dict[str, int] = {}
        self.teacher_topic_editor_combo = ttk.Combobox(card, state="readonly")
        self.teacher_topic_editor_combo.pack(fill="x", padx=14)
        self.teacher_topic_editor_combo.bind("<<ComboboxSelected>>", self._load_teacher_topic_fields)
        self.editing_topic_id: int | None = None
        self.new_topic_title = tk.Entry(card, font=FONT)
        self.new_topic_title.pack(fill="x", padx=14, pady=(4, 2), ipady=4)
        self.new_topic_summary = tk.Entry(card, font=FONT)
        self.new_topic_summary.pack(fill="x", padx=14, pady=(2, 4), ipady=4)
        topic_actions = tk.Frame(card, bg=CARD)
        topic_actions.pack(fill="x", padx=14, pady=(0, 7))
        make_button(topic_actions, "Нова тема", self._new_teacher_topic, small=True).pack(side="left")
        self.teacher_topic_save_button = make_button(topic_actions, "Створити тему", self._save_teacher_topic, primary=True, small=True)
        self.teacher_topic_save_button.pack(side="right")

        tk.Label(card, text="Матеріали вибраної теми", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(5, 2))
        self.teacher_material_topic_map: dict[str, int] = {}
        self.teacher_material_topic_combo = ttk.Combobox(card, state="readonly")
        self.teacher_material_topic_combo.pack(fill="x", padx=14)
        self.teacher_material_topic_combo.bind("<<ComboboxSelected>>", self._refresh_teacher_material_choices)
        self.teacher_material_choice_map: dict[str, int] = {}
        self.teacher_material_choice_combo = ttk.Combobox(card, state="readonly")
        self.teacher_material_choice_combo.pack(fill="x", padx=14, pady=(4, 2))
        self.teacher_material_choice_combo.bind("<<ComboboxSelected>>", self._load_teacher_material_fields)
        self.editing_material_id: int | None = None
        self._refresh_teacher_content_choices()
        tk.Label(card, text="Назва матеріалу", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(5, 2))
        self.teacher_material_title = tk.Entry(card, font=FONT)
        self.teacher_material_title.pack(fill="x", padx=14, ipady=4)
        tk.Label(card, text="Текст матеріалу", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(5, 2))
        self.teacher_material_body = tk.Text(card, height=4, font=FONT, wrap="word")
        self.teacher_material_body.pack(fill="x", padx=14, pady=(2, 4))
        tk.Label(card, text="Приклад коду (необов’язково)", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14)
        self.teacher_material_code = tk.Text(card, height=3, font=("Consolas", 10), wrap="none")
        self.teacher_material_code.pack(fill="x", padx=14, pady=(2, 4))
        material_actions = tk.Frame(card, bg=CARD)
        material_actions.pack(fill="x", padx=14, pady=(2, 9))
        make_button(material_actions, "Новий матеріал", self._new_teacher_material, small=True).pack(side="left")
        self.teacher_material_save_button = make_button(material_actions, "Зберегти матеріал", self._save_teacher_material, primary=True, small=True)
        self.teacher_material_save_button.pack(side="right")
        self._refresh_teacher_topic_editor()

    def _load_teacher_course_fields(self, _event: object = None) -> None:
        course_id = self.teacher_course_map.get(self.teacher_course_combo.get())
        if course_id is None:
            if hasattr(self, "teacher_topic_editor_combo"):
                self._refresh_teacher_topic_editor()
            return
        row = self.db.row("SELECT title,description FROM courses WHERE course_id=?", (course_id,))
        if row is None:
            return
        self.teacher_course_title.delete(0, "end")
        self.teacher_course_title.insert(0, row["title"])
        self.teacher_course_description.delete(0, "end")
        self.teacher_course_description.insert(0, row["description"] or "")
        if hasattr(self, "teacher_topic_editor_combo"):
            self._refresh_teacher_topic_editor()
            self._refresh_teacher_content_choices()

    def _new_teacher_course(self) -> None:
        self.teacher_course_combo.set("")
        self.teacher_course_title.delete(0, "end")
        self.teacher_course_description.delete(0, "end")
        self.teacher_course_title.focus_set()

    def _save_teacher_course(self) -> None:
        course_id = self.teacher_course_map.get(self.teacher_course_combo.get())
        try:
            saved_id = self.db.save_course(
                self.user, self.teacher_course_title.get(), self.teacher_course_description.get(), course_id,
            )
        except Exception as exc:
            messagebox.showerror("Курс", str(exc), parent=self.root)
            return
        self.course_rows = self.db.list_courses(self.user)
        self.teacher_course_map = {str(row["title"]): int(row["course_id"]) for row in self.course_rows}
        self.teacher_course_combo.configure(values=list(self.teacher_course_map))
        selected_title = next((title for title, value in self.teacher_course_map.items() if value == saved_id), None)
        if selected_title:
            self.teacher_course_combo.set(selected_title)
        self._load_teacher_course_fields()
        self._load_teacher_topics()
        self._refresh_teacher_task_choices()
        messagebox.showinfo("Курс", "Інформацію про курс збережено.", parent=self.root)

    def _refresh_teacher_topic_editor(self) -> None:
        self.teacher_topic_editor_map.clear()
        course_id = self.teacher_course_map.get(self.teacher_course_combo.get())
        labels: list[str] = []
        if course_id is not None:
            for row in self.db.list_topics(course_id):
                label = f"{row['topic_id']} · {row['title']}"
                labels.append(label)
                self.teacher_topic_editor_map[label] = int(row["topic_id"])
        self.teacher_topic_editor_combo.configure(values=labels)
        if labels:
            self.teacher_topic_editor_combo.current(0)
            self._load_teacher_topic_fields()
        else:
            self._new_teacher_topic()

    def _load_teacher_topic_fields(self, _event: object = None) -> None:
        topic_id = self.teacher_topic_editor_map.get(self.teacher_topic_editor_combo.get())
        if topic_id is None:
            return
        row = self.db.row("SELECT title,summary FROM topics WHERE topic_id=?", (topic_id,))
        if row is None:
            return
        self.editing_topic_id = topic_id
        self.new_topic_title.delete(0, "end")
        self.new_topic_title.insert(0, row["title"])
        self.new_topic_summary.delete(0, "end")
        self.new_topic_summary.insert(0, row["summary"] or "")
        self.teacher_topic_save_button.configure(text="Зберегти зміни")

    def _new_teacher_topic(self) -> None:
        self.editing_topic_id = None
        self.teacher_topic_editor_combo.set("")
        self.new_topic_title.delete(0, "end")
        self.new_topic_summary.delete(0, "end")
        self.teacher_topic_save_button.configure(text="Створити тему")

    def _save_teacher_topic(self) -> None:
        course_id = self.teacher_course_map.get(self.teacher_course_combo.get())
        try:
            if self.editing_topic_id is None:
                if course_id is None:
                    raise ValueError("Спочатку оберіть курс.")
                topic_id = self.db.create_topic(
                    self.user, course_id, self.new_topic_title.get(), self.new_topic_summary.get(),
                )
            else:
                topic_id = self.editing_topic_id
                self.db.update_topic(
                    self.user, topic_id, self.new_topic_title.get(), self.new_topic_summary.get(),
                )
        except Exception as exc:
            messagebox.showerror("Тема", str(exc), parent=self.root)
            return
        self._refresh_teacher_topic_editor()
        self._refresh_teacher_content_choices()
        self._load_teacher_topics()
        self._refresh_teacher_task_choices()
        label = next((key for key, value in self.teacher_topic_editor_map.items() if value == topic_id), None)
        if label:
            self.teacher_topic_editor_combo.set(label)
            self._load_teacher_topic_fields()
        messagebox.showinfo("Тема", "Тему збережено.", parent=self.root)

    def _refresh_teacher_content_choices(self) -> None:
        labels: list[str] = []
        self.teacher_material_topic_map.clear()
        if not hasattr(self, "teacher_course_map"):
            return
        for course in self.course_rows:
            for topic in self.db.list_topics(int(course["course_id"])):
                label = f"{course['title']} / {topic['title']}"
                labels.append(label)
                self.teacher_material_topic_map[label] = int(topic["topic_id"])
        self.teacher_material_topic_combo.configure(values=labels)
        if labels:
            current_topic = self.teacher_material_topic_map.get(self.teacher_material_topic_combo.get())
            if current_topic not in self.teacher_material_topic_map.values():
                self.teacher_material_topic_combo.current(0)
            self._refresh_teacher_material_choices()
        else:
            self.teacher_material_topic_combo.set("")
            self._refresh_teacher_material_choices()

    def _refresh_teacher_material_choices(self, _event: object = None) -> None:
        self.teacher_material_choice_map.clear()
        topic_id = self.teacher_material_topic_map.get(self.teacher_material_topic_combo.get())
        labels: list[str] = []
        if topic_id is not None:
            for row in self.db.list_materials(topic_id):
                label = f"{row['material_id']} · {row['title']}"
                labels.append(label)
                self.teacher_material_choice_map[label] = int(row["material_id"])
        self.teacher_material_choice_combo.configure(values=labels)
        self._new_teacher_material()

    def _load_teacher_material_fields(self, _event: object = None) -> None:
        material_id = self.teacher_material_choice_map.get(self.teacher_material_choice_combo.get())
        if material_id is None:
            return
        row = self.db.row("SELECT * FROM materials WHERE material_id=?", (material_id,))
        if row is None:
            return
        self.editing_material_id = material_id
        self.teacher_material_title.delete(0, "end")
        self.teacher_material_title.insert(0, row["title"])
        self.teacher_material_body.delete("1.0", "end")
        self.teacher_material_body.insert("1.0", row["body"])
        self.teacher_material_code.delete("1.0", "end")
        self.teacher_material_code.insert("1.0", row["sample_code"] or "")
        self.teacher_material_save_button.configure(text="Зберегти зміни")

    def _new_teacher_material(self) -> None:
        self.editing_material_id = None
        if hasattr(self, "teacher_material_choice_combo"):
            self.teacher_material_choice_combo.set("")
        if hasattr(self, "teacher_material_title"):
            self.teacher_material_title.delete(0, "end")
        if hasattr(self, "teacher_material_body"):
            self.teacher_material_body.delete("1.0", "end")
        if hasattr(self, "teacher_material_code"):
            self.teacher_material_code.delete("1.0", "end")
        if hasattr(self, "teacher_material_save_button"):
            self.teacher_material_save_button.configure(text="Зберегти матеріал")

    def _save_teacher_material(self) -> None:
        topic_id = self.teacher_material_topic_map.get(self.teacher_material_topic_combo.get())
        if topic_id is None:
            messagebox.showwarning("Матеріал", "Спочатку створіть або оберіть тему.", parent=self.root)
            return
        try:
            material_id = self.db.save_material(
                self.user, topic_id, self.teacher_material_title.get(),
                self.teacher_material_body.get("1.0", "end-1c"),
                self.teacher_material_code.get("1.0", "end-1c"), self.editing_material_id,
            )
        except Exception as exc:
            messagebox.showerror("Збереження матеріалу", str(exc), parent=self.root)
            return
        self._refresh_teacher_material_choices()
        label = next((key for key, value in self.teacher_material_choice_map.items() if value == material_id), None)
        if label:
            self.teacher_material_choice_combo.set(label)
            self._load_teacher_material_fields()
        messagebox.showinfo("Матеріал", f"Навчальний матеріал №{material_id} збережено.", parent=self.root)

    def _teacher_task_page(self) -> None:
        page = self.teacher_tasks_tab
        section_label(page, "Створення та редагування практичних завдань").pack(anchor="w", padx=16, pady=(14, 8))
        form = make_card(page)
        form.pack(fill="both", expand=True, padx=16, pady=8)
        tk.Label(form, text="Наявні завдання курсу (оберіть для редагування)", bg=CARD,
                 fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(10, 2))
        task_tools = tk.Frame(form, bg=CARD)
        task_tools.pack(fill="x", padx=14, pady=(0, 7))
        self.teacher_existing_task_map: dict[str, int] = {}
        self.teacher_existing_task_combo = ttk.Combobox(task_tools, state="readonly")
        self.teacher_existing_task_combo.pack(side="left", fill="x", expand=True)
        make_button(task_tools, "Завантажити для редагування", self._load_teacher_task_for_edit,
                    small=True).pack(side="left", padx=(8, 0))
        make_button(task_tools, "Нове завдання", self._reset_teacher_task_form, small=True).pack(side="left", padx=(6, 0))
        row = tk.Frame(form, bg=CARD)
        row.pack(fill="x", padx=14, pady=10)
        tk.Label(row, text="Курс / тема:", bg=CARD, fg=DARK, font=FONT_BOLD).pack(side="left")
        self.teacher_topic_map: dict[str, int] = {}
        self.teacher_topic_combo = ttk.Combobox(row, state="readonly", width=72)
        self.teacher_topic_combo.pack(side="left", padx=10)
        self._load_teacher_topics()
        tk.Label(form, text="Назва завдання", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14)
        self.teacher_task_title = tk.Entry(form, font=FONT)
        self.teacher_task_title.pack(fill="x", padx=14, pady=(3, 9), ipady=5)
        tk.Label(form, text="Умова", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14)
        self.teacher_task_statement = tk.Text(form, height=4, font=FONT, wrap="word")
        self.teacher_task_statement.pack(fill="x", padx=14, pady=(3, 9))
        tk.Label(form, text="Стартовий код (необов’язково)", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14)
        self.teacher_task_code = tk.Text(form, height=5, font=("Consolas", 10), wrap="none")
        self.teacher_task_code.pack(fill="x", padx=14, pady=(3, 9))
        tk.Label(form, text="Тестові випадки — один на рядок у форматі: вхід => очікуваний результат.\n"
                            "Для кількох рядків вхідні дані можна записати через \\n.",
                 bg=CARD, fg=MUTED, font=FONT_SMALL, justify="left").pack(anchor="w", padx=14)
        self.teacher_task_tests = tk.Text(form, height=5, font=("Consolas", 9), wrap="none")
        self.teacher_task_tests.pack(fill="x", padx=14, pady=(3, 10))
        self.teacher_task_tests.insert("1.0", "2\\n3 => 5\n-4\\n9 => 5")
        self.teacher_task_save_button = make_button(form, "Створити завдання", self._create_teacher_task, primary=True)
        self.teacher_task_save_button.pack(anchor="e", padx=14, pady=(0, 12))
        self.editing_task_id: int | None = None
        self._refresh_teacher_task_choices()

    def _load_teacher_topics(self) -> None:
        labels: list[str] = []
        self.teacher_topic_map.clear()
        for course in self.course_rows:
            for topic in self.db.list_topics(int(course["course_id"])):
                label = f"{course['title']} / {topic['title']}"
                labels.append(label)
                self.teacher_topic_map[label] = int(topic["topic_id"])
        self.teacher_topic_combo.configure(values=labels)
        if labels:
            self.teacher_topic_combo.current(0)

    def _refresh_teacher_task_choices(self) -> None:
        self.teacher_existing_task_map.clear()
        labels: list[str] = []
        for row in self.db.rows(
            "SELECT t.task_id,t.title,c.title AS course_title,tp.title AS topic_title "
            "FROM tasks t JOIN topics tp ON tp.topic_id=t.topic_id "
            "JOIN courses c ON c.course_id=tp.course_id WHERE c.teacher_id=? ORDER BY c.title,tp.position,t.task_id",
            (self.user.user_id,),
        ):
            label = f"{row['course_title']} / {row['topic_title']} / {row['title']}"
            labels.append(label)
            self.teacher_existing_task_map[label] = int(row["task_id"])
        self.teacher_existing_task_combo.configure(values=labels)
        if labels:
            self.teacher_existing_task_combo.current(0)

    def _load_teacher_task_for_edit(self) -> None:
        task_id = self.teacher_existing_task_map.get(self.teacher_existing_task_combo.get())
        if task_id is None:
            messagebox.showinfo("Завдання", "Оберіть завдання для редагування.", parent=self.root)
            return
        task = self.db.get_task(task_id)
        if task is None:
            messagebox.showerror("Завдання", "Завдання не знайдено.", parent=self.root)
            return
        self.editing_task_id = task_id
        topic_label = next((label for label, value in self.teacher_topic_map.items()
                            if value == int(task["topic_id"])), None)
        if topic_label:
            self.teacher_topic_combo.set(topic_label)
        self.teacher_task_title.delete(0, "end")
        self.teacher_task_title.insert(0, task["title"])
        self.teacher_task_statement.delete("1.0", "end")
        self.teacher_task_statement.insert("1.0", task["statement"])
        self.teacher_task_code.delete("1.0", "end")
        self.teacher_task_code.insert("1.0", task["starter_code"] or "")
        self.teacher_task_tests.delete("1.0", "end")
        cases = self.db.get_test_cases(task_id)
        case_lines = [
            str(case["input_data"]).replace("\n", "\\n") + " => " + str(case["expected_output"])
            for case in cases
        ]
        self.teacher_task_tests.insert(
            "1.0", "\n".join(case_lines),
        )
        self.teacher_task_save_button.configure(text="Зберегти зміни")

    def _reset_teacher_task_form(self) -> None:
        self.editing_task_id = None
        self.teacher_task_title.delete(0, "end")
        self.teacher_task_statement.delete("1.0", "end")
        self.teacher_task_code.delete("1.0", "end")
        self.teacher_task_tests.delete("1.0", "end")
        self.teacher_task_tests.insert("1.0", "2\\n3 => 5\n-4\\n9 => 5")
        self.teacher_task_save_button.configure(text="Створити завдання")

    def _create_teacher_task(self) -> None:
        topic_id = self.teacher_topic_map.get(self.teacher_topic_combo.get())
        if topic_id is None:
            messagebox.showwarning("Завдання", "Немає доступної теми курсу.", parent=self.root)
            return
        cases: list[tuple[str, str]] = []
        for line in self.teacher_task_tests.get("1.0", "end-1c").splitlines():
            if not line.strip():
                continue
            if "=>" not in line:
                messagebox.showerror("Тестові випадки", f"Не знайдено розділювач => у рядку:\n{line}", parent=self.root)
                return
            raw_input, expected = line.split("=>", 1)
            cases.append((raw_input.replace("\\n", "\n"), expected.strip()))
        try:
            if self.editing_task_id is None:
                task_id = self.learning.create_task(
                    self.user, topic_id, self.teacher_task_title.get(),
                    self.teacher_task_statement.get("1.0", "end-1c"),
                    self.teacher_task_code.get("1.0", "end-1c"), cases,
                )
            else:
                task_id = self.editing_task_id
                self.db.update_task(
                    self.user, task_id, self.teacher_task_title.get(),
                    self.teacher_task_statement.get("1.0", "end-1c"),
                    self.teacher_task_code.get("1.0", "end-1c"), cases,
                )
        except Exception as exc:
            messagebox.showerror("Збереження завдання", str(exc), parent=self.root)
            return
        messagebox.showinfo("Завдання", f"Завдання №{task_id} збережено разом із {len(cases)} тестами.", parent=self.root)
        self.teacher_task_title.delete(0, "end")
        self.teacher_task_statement.delete("1.0", "end")
        self.teacher_task_code.delete("1.0", "end")
        self.teacher_task_tests.delete("1.0", "end")
        self.editing_task_id = None
        self.teacher_task_save_button.configure(text="Створити завдання")
        self._refresh_teacher_task_choices()

    def _teacher_results_page(self) -> None:
        page = self.teacher_results_tab
        section_label(page, "Результати студентів призначених курсів",).pack(anchor="w", padx=16, pady=(14, 8))
        tk.Label(page, text="Відображаються всі студенти призначених курсів, зокрема ті, хто ще не надсилав розв’язків.",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16)
        tools = tk.Frame(page, bg=BG)
        tools.pack(fill="x", padx=16, pady=(8, 0))
        make_button(tools, "Призначити студента до курсу / групи", self._teacher_assign_student,
                    primary=True, small=True).pack(side="left")
        make_button(tools, "Оновити результати", self._refresh_teacher_results,
                    small=True).pack(side="right")
        self.teacher_results_tree = ttk.Treeview(
            page, columns=("group", "email", "attempts", "accepted"), show="headings", height=18,
        )
        for col, title, width in [("group", "Група", 130), ("email", "Email", 260),
                                  ("attempts", "Спроби", 100), ("accepted", "Зараховано", 120)]:
            self.teacher_results_tree.heading(col, text=title)
            self.teacher_results_tree.column(col, width=width, anchor="w")
        self.teacher_results_tree.pack(fill="both", expand=True, padx=16, pady=10)
        self._refresh_teacher_results()

    def _refresh_teacher_results(self) -> None:
        self.teacher_results_tree.delete(*self.teacher_results_tree.get_children())
        for row in self.db.teacher_group_summary(self.user.user_id):
            self.teacher_results_tree.insert("", "end", iid=str(row["user_id"]),
                                             values=(row["group_name"] or "—", row["email"], row["attempts"], row["accepted"]))

    def _teacher_assign_student(self) -> None:
        students = self.db.rows(
            "SELECT user_id,full_name,email FROM users WHERE role='student' AND is_active=1 ORDER BY full_name"
        )
        courses = self.db.list_courses(self.user)
        groups = self.db.groups()
        if not students or not courses:
            messagebox.showinfo("Призначення", "Потрібен хоча б один активний студент і доступний курс.", parent=self.root)
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Призначення студента до курсу")
        dialog.geometry("520x300")
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.grab_set()
        card = make_card(dialog)
        card.pack(fill="both", expand=True, padx=14, pady=14)

        def add_choice(label: str, values: list[str]) -> ttk.Combobox:
            tk.Label(card, text=label, bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(10, 2))
            combo = ttk.Combobox(card, values=values, state="readonly")
            combo.pack(fill="x", padx=14)
            if values:
                combo.current(0)
            return combo

        student_map = {f"{row['full_name']} · {row['email']}": int(row["user_id"]) for row in students}
        course_map = {str(row["title"]): int(row["course_id"]) for row in courses}
        group_map = {str(row["name"]): int(row["group_id"]) for row in groups}
        student_combo = add_choice("Студент", list(student_map))
        course_combo = add_choice("Навчальний курс", list(course_map))
        group_combo = add_choice("Навчальна група", list(group_map))

        def save() -> None:
            try:
                self.db.assign_student_course(
                    self.user, student_map[student_combo.get()], course_map[course_combo.get()],
                    group_map.get(group_combo.get()),
                )
            except Exception as exc:
                messagebox.showerror("Призначення", str(exc), parent=dialog)
                return
            dialog.destroy()
            self._refresh_teacher_results()
            messagebox.showinfo("Призначення", "Студента призначено до курсу та групи.", parent=self.root)

        make_button(card, "Зберегти призначення", save, primary=True).pack(anchor="e", padx=14, pady=14)

    # ----- administrator workspace -------------------------------------
    def _build_admin_tabs(self) -> None:
        self.admin_users_tab = tk.Frame(self.tabs, bg=BG)
        self.admin_feedback_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.admin_users_tab, text="Облікові записи")
        self.tabs.add(self.admin_feedback_tab, text="Відгуки")
        self._admin_users_page()
        self._admin_feedback_page()

    def _admin_users_page(self) -> None:
        page = self.admin_users_tab
        section_label(page, "Керування користувачами та ролями").pack(anchor="w", padx=16, pady=(14, 5))
        tools = tk.Frame(page, bg=BG)
        tools.pack(fill="x", padx=16, pady=5)
        make_button(tools, "Додати користувача", self._admin_add_user, primary=True, small=True).pack(side="left")
        make_button(tools, "Змінити роль", self._admin_change_role, small=True).pack(side="left", padx=6)
        make_button(tools, "Призначити курс / групу", self._admin_assign_student, small=True).pack(side="left", padx=6)
        make_button(tools, "Заблокувати / відновити", self._admin_toggle_user, small=True).pack(side="left")
        self.admin_users_tree = ttk.Treeview(
            page, columns=("email", "role", "group", "status"), show="headings", height=18,
        )
        for col, title, width in [("email", "Електронна пошта", 300), ("role", "Роль", 150),
                                  ("group", "Група", 150), ("status", "Стан", 130)]:
            self.admin_users_tree.heading(col, text=title)
            self.admin_users_tree.column(col, width=width, anchor="w")
        self.admin_users_tree.pack(fill="both", expand=True, padx=16, pady=8)
        self._refresh_admin_users()

    def _refresh_admin_users(self) -> None:
        self.admin_users_tree.delete(*self.admin_users_tree.get_children())
        for row in self.db.list_users():
            role = {"student": "Студент", "teacher": "Викладач", "admin": "Адміністратор"}.get(row["role"], row["role"])
            self.admin_users_tree.insert("", "end", iid=str(row["user_id"]),
                                         values=(row["email"], role, row["group_name"] or "—",
                                                 "Активний" if row["is_active"] else "Заблокований"))

    def _selected_admin_user(self) -> int | None:
        selected = self.admin_users_tree.selection()
        return int(selected[0]) if selected else None

    def _admin_change_role(self) -> None:
        user_id = self._selected_admin_user()
        if user_id is None:
            messagebox.showinfo("Користувач", "Оберіть обліковий запис.", parent=self.root)
            return
        role = simpledialog.askstring("Зміна ролі", "Введіть роль: student, teacher або admin", parent=self.root)
        if not role:
            return
        try:
            self.db.set_user_role(self.user, user_id, role.strip().lower())
        except Exception as exc:
            messagebox.showerror("Зміна ролі", str(exc), parent=self.root)
            return
        self._refresh_admin_users()

    def _admin_assign_student(self) -> None:
        user_id = self._selected_admin_user()
        if user_id is None:
            messagebox.showinfo("Призначення", "Оберіть обліковий запис студента.", parent=self.root)
            return
        user_row = self.db.row("SELECT full_name,role FROM users WHERE user_id=?", (user_id,))
        if user_row is None or user_row["role"] != "student":
            messagebox.showwarning("Призначення", "Призначати курс можна лише студенту.", parent=self.root)
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Призначення курсу та групи")
        dialog.configure(bg=BG)
        dialog.geometry("460x250")
        dialog.transient(self.root)
        dialog.grab_set()
        card = make_card(dialog)
        card.pack(fill="both", expand=True, padx=14, pady=14)
        tk.Label(card, text=f"Студент: {user_row['full_name']}", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(14, 8))
        courses = self.db.rows("SELECT course_id,title FROM courses ORDER BY title")
        course_map = {str(row["title"]): int(row["course_id"]) for row in courses}
        course_combo = ttk.Combobox(card, values=list(course_map), state="readonly")
        course_combo.pack(fill="x", padx=14, pady=5)
        if course_map:
            course_combo.current(0)
        groups = self.db.groups()
        group_map = {str(row["name"]): int(row["group_id"]) for row in groups}
        group_combo = ttk.Combobox(card, values=list(group_map), state="readonly")
        group_combo.pack(fill="x", padx=14, pady=5)
        if group_map:
            group_combo.current(0)
        def save() -> None:
            course_id = course_map.get(course_combo.get())
            if course_id is None:
                messagebox.showwarning("Призначення", "Оберіть курс.", parent=dialog)
                return
            try:
                self.db.assign_student_course(self.user, user_id, course_id, group_map.get(group_combo.get()))
            except Exception as exc:
                messagebox.showerror("Призначення", str(exc), parent=dialog)
                return
            dialog.destroy()
            self._refresh_admin_users()
            messagebox.showinfo("Призначення", "Студента призначено до курсу та групи.", parent=self.root)
        make_button(card, "Зберегти призначення", save, primary=True).pack(anchor="e", padx=14, pady=12)

    def _admin_toggle_user(self) -> None:
        user_id = self._selected_admin_user()
        if user_id is None:
            messagebox.showinfo("Користувач", "Оберіть обліковий запис.", parent=self.root)
            return
        row = self.db.row("SELECT is_active,full_name FROM users WHERE user_id=?", (user_id,))
        if not row:
            return
        active = not bool(row["is_active"])
        action = "відновити" if active else "заблокувати"
        if not messagebox.askyesno("Підтвердження", f"{action.capitalize()} доступ для {row['full_name']}?", parent=self.root):
            return
        try:
            self.db.set_user_active(self.user, user_id, active)
        except Exception as exc:
            messagebox.showerror("Керування доступом", str(exc), parent=self.root)
            return
        self._refresh_admin_users()

    def _admin_add_user(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Новий обліковий запис")
        dialog.configure(bg=BG)
        dialog.geometry("430x430")
        dialog.transient(self.root)
        dialog.grab_set()
        body = tk.Frame(dialog, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        body.pack(fill="both", expand=True, padx=16, pady=16)
        entries: dict[str, tk.Entry] = {}
        for title, key in [("ПІБ", "name"), ("Електронна пошта", "email"), ("Пароль (від 8 символів)", "password")]:
            tk.Label(body, text=title, bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(12, 2))
            entry = tk.Entry(body, font=FONT, show="•" if key == "password" else "")
            entry.pack(fill="x", padx=14, ipady=5)
            entries[key] = entry
        tk.Label(body, text="Роль", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(12, 2))
        role_combo = ttk.Combobox(body, values=["student", "teacher", "admin"], state="readonly")
        role_combo.current(0)
        role_combo.pack(fill="x", padx=14)
        tk.Label(body, text="Навчальна група (для студента)", bg=CARD, fg=DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(12, 2))
        group_rows = self.db.groups()
        group_map = {str(row["name"]): int(row["group_id"]) for row in group_rows}
        group_combo = ttk.Combobox(body, values=list(group_map), state="readonly")
        if group_map:
            group_combo.current(0)
        group_combo.pack(fill="x", padx=14)

        def save() -> None:
            role = role_combo.get()
            gid = group_map.get(group_combo.get()) if role == "student" else None
            try:
                self.db.create_user(self.user, entries["name"].get(), entries["email"].get(), entries["password"].get(), role, gid)
            except Exception as exc:
                messagebox.showerror("Створення користувача", str(exc), parent=dialog)
                return
            dialog.destroy()
            self._refresh_admin_users()

        make_button(body, "Створити обліковий запис", save, primary=True).pack(fill="x", padx=14, pady=18)

    def _admin_feedback_page(self) -> None:
        page = self.admin_feedback_tab
        section_label(page, "Повідомлення користувачів").pack(anchor="w", padx=16, pady=(14, 8))
        self.feedback_tree = ttk.Treeview(page, columns=("date", "message"), show="headings", height=18)
        self.feedback_tree.heading("date", text="Дата")
        self.feedback_tree.heading("message", text="Повідомлення")
        self.feedback_tree.column("date", width=180, anchor="w")
        self.feedback_tree.column("message", width=820, anchor="w")
        self.feedback_tree.pack(fill="both", expand=True, padx=16, pady=10)
        for row in self.db.list_feedback():
            self.feedback_tree.insert("", "end", values=(row["created_at"], f"{row['full_name']}: {row['message']}"))

    def close(self) -> None:
        self.db.close()
        self.root.destroy()
