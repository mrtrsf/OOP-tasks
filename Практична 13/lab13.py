from __future__ import annotations
import csv
import binascii
from datetime import datetime


import base64
import io
import math
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

from lab13_core import DataModule, Dataset, DatasetError, Field

try:  # чіткий (не розмитий) інтерфейс у Windows
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:  # noqa: BLE001
    pass

HEADER, BG, DARK, GREEN = "#133b2b", "#f1f8f3", "#133b2b", "#17864b"
PANEL, CARD, BORDER, MUTED = "#e3f1e7", "#f7fbf8", "#a9cdb5", "#587a66"
UI, UI_B, UI_S = ("Segoe UI", 10), ("Segoe UI", 10, "bold"), ("Segoe UI", 9)
MAX_PHOTO_BYTES = 5_000_000


def make_button(parent: tk.Misc, text: str, command: Callable[[], None], primary: bool = False,
                small: bool = False) -> tk.Button:
    pad = {"pady": 3, "padx": 8} if small else {"pady": 6, "padx": 12}
    if primary:
        return tk.Button(parent, text=text, command=command, bg=GREEN, fg="white", activebackground=DARK,
                         activeforeground="white", relief="flat", font=UI_B, cursor="hand2", **pad)
    return tk.Button(parent, text=text, command=command, bg=PANEL, fg=DARK, activebackground="#cfe6d6",
                     relief="flat", font=UI, highlightbackground=BORDER, highlightthickness=1,
                     cursor="hand2", disabledforeground="#9bb3a5", **pad)


MAX_IMPORT_BYTES = 50_000_000
MAX_IMPORT_ROWS = 50_000


def export_dataset_csv(parent: tk.Misc, ds: Dataset, filename: str) -> None:
    """Export a dataset to UTF-8 CSV. Blob fields are stored as Base64."""
    fields = [f for f in ds.fields if f.kind != "auto"]

    if not fields:
        messagebox.showwarning("Експорт", "Немає полів для експорту.", parent=parent)
        return

    path = filedialog.asksaveasfilename(
        parent=parent,
        title="Експорт таблиці",
        initialfile=f"{filename}.csv",
        defaultextension=".csv",
        filetypes=[("CSV файли", "*.csv")]
    )
    if not path:
        return

    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow([f.name for f in fields])

            for row in ds.rows:
                output = []

                for f in fields:
                    value = (
                        ds.display(f, row)
                        if f.kind == "lookup"
                        else row.get(f.name)
                    )

                    if value is None:
                        cell = ""
                    elif f.kind == "blob":
                        cell = base64.b64encode(bytes(value)).decode("ascii")
                    elif f.kind == "bool":
                        cell = (
                            "1" if str(value).strip().casefold()
                            in {"1", "true", "yes", "так"}
                            else "0"
                        )
                    else:
                        cell = str(value)

                    output.append(cell)

                writer.writerow(output)

    except (OSError, ValueError, TypeError, DatasetError) as exc:
        messagebox.showerror("Експорт", str(exc), parent=parent)
        return

    messagebox.showinfo(
        "Експорт",
        f"Експортовано {ds.count} записів.",
        parent=parent
    )


def import_dataset_csv(parent: tk.Misc, ds: Dataset, filename: str) -> None:
    """Import CSV records. Existing records are preserved."""
    if ds.state != "browse":
        messagebox.showwarning(
            "Імпорт",
            "Спочатку завершіть редагування поточного запису.",
            parent=parent
        )
        return

    path = filedialog.askopenfilename(
        parent=parent,
        title="Імпорт таблиці",
        filetypes=[("CSV файли", "*.csv")]
    )
    if not path:
        return

    try:
        if Path(path).stat().st_size > MAX_IMPORT_BYTES:
            raise ValueError("Файл завеликий (максимум 50 МБ).")

        with open(path, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("CSV-файл не містить заголовків.")

            if any(not name for name in reader.fieldnames):
                raise ValueError("У файлі є порожні назви стовпців.")

            if len(reader.fieldnames) != len(set(reader.fieldnames)):
                raise ValueError("CSV-файл містить однакові назви стовпців.")

            fields = [
                f for f in ds.fields
                if f.kind != "auto" and f.name in reader.fieldnames
            ]

            if not fields:
                raise ValueError(
                    "У файлі немає стовпців, які відповідають цій таблиці."
                )

            records = []
            for line_number, row in enumerate(reader, start=2):
                if line_number > MAX_IMPORT_ROWS + 1:
                    raise ValueError("Перевищено ліміт у 50 000 записів.")

                # Ignore completely empty CSV lines.
                if not any(
                    (value or "").strip()
                    for value in row.values()
                    if value is not None
                ):
                    continue

                records.append((line_number, row))

        if not records:
            messagebox.showinfo(
                "Імпорт", "Файл не містить записів.", parent=parent
            )
            return

        # Prepare lookup values before importing anything.
        lookup_maps: dict[str, dict[str, Any]] = {}

        for f in fields:
            if f.kind != "lookup":
                continue

            if f.lookup is None:
                raise ValueError(
                    f"Поле «{f.caption}» не має налаштованого Lookup."
                )

            lookup_map: dict[str, Any] = {}

            for key, label in ds.lookup_choices(f):
                normalized = str(label).strip().casefold()

                if normalized in lookup_map and lookup_map[normalized] != key:
                    raise ValueError(
                        f"Неоднозначні значення у списку поля «{f.caption}»."
                    )

                lookup_map[normalized] = key

            lookup_maps[f.name] = lookup_map

    except (OSError, UnicodeError, csv.Error, ValueError, DatasetError) as exc:
        messagebox.showerror("Імпорт", str(exc), parent=parent)
        return

    if not messagebox.askyesno(
        "Підтвердження імпорту",
        f"Буде додано {len(records)} записів до таблиці.\n\n"
        "Наявні записи не видалятимуться. Продовжити?",
        parent=parent
    ):
        return

    imported = 0

    for line_number, row in records:
        try:
            ds.append()

            for f in fields:
                raw = (row.get(f.name) or "").strip()

                if f.kind == "lookup":
                    if not raw:
                        continue

                    assert f.lookup is not None
                    key = lookup_maps[f.name].get(raw.casefold())

                    if key is None:
                        raise ValueError(
                            f"Не знайдено значення «{raw}» "
                            f"для поля «{f.caption}»."
                        )

                    ds.set_value(f.lookup.key_field, key)

                elif f.kind == "blob":
                    if not raw:
                        continue

                    try:
                        photo = base64.b64decode(
                            raw.encode("ascii"),
                            validate=True
                        )
                    except (ValueError, binascii.Error):
                        raise ValueError(
                            f"Некоректне зображення у полі «{f.caption}»."
                        ) from None

                    if len(photo) > MAX_PHOTO_BYTES:
                        raise ValueError(
                            "Розмір фотографії перевищує 5 МБ."
                        )

                    ds.set_value(f.name, photo)

                elif f.kind == "bool":
                    if not raw:
                        continue

                    normalized = raw.casefold()

                    if normalized in {"1", "true", "yes", "так", "y"}:
                        ds.set_value(f.name, True)
                    elif normalized in {"0", "false", "no", "ні", "n"}:
                        ds.set_value(f.name, False)
                    else:
                        raise ValueError(
                            f"Некоректне логічне значення «{raw}»."
                        )

                else:
                    ds.set_value(f.name, raw)

            ds.post()
            imported += 1

        except Exception as exc:
            if ds.state in ("edit", "insert"):
                ds.cancel()

            messagebox.showerror(
                "Помилка імпорту",
                f"Помилка у рядку CSV №{line_number}:\n{exc}\n\n"
                f"Успішно додано записів: {imported}.\n"
                "Попередньо додані записи залишаються в базі.",
                parent=parent
            )
            return

    messagebox.showinfo(
        "Імпорт завершено",
        f"Успішно імпортовано {imported} записів.",
        parent=parent
    )


def data_transfer_buttons(
    parent: tk.Misc,
    ds: Dataset,
    filename: str
) -> tk.Frame:
    """Small reusable import/export toolbar."""
    bar = tk.Frame(parent, bg=BG)

    make_button(
        bar,
        "Експорт CSV",
        lambda: export_dataset_csv(parent, ds, filename),
        small=True
    ).pack(side="left", padx=(0, 5))

    make_button(
        bar,
        "Імпорт CSV",
        lambda: import_dataset_csv(parent, ds, filename),
        small=True
    ).pack(side="left")

    return bar

def image_from_bytes(data: bytes, w: int, h: int) -> tk.PhotoImage:
    """Зображення з байтів Blob-поля. Без Pillow - лише PNG/GIF, з Pillow - і JPEG."""
    try:
        from PIL import Image, ImageTk
    except ImportError:
        if data[:2] == b"\xff\xd8":  # заголовок JPEG (у методичці: *(Word*)Memory == 0xD8FF)
            raise ValueError("Фото у форматі JPEG відображається після pip install pillow; "
                             "або завантажте PNG чи GIF.") from None
        try:
            img = tk.PhotoImage(data=base64.b64encode(data))
        except tk.TclError:
            raise ValueError("Невідомий формат зображення.") from None
        k = max(1, math.ceil(img.width() / w), math.ceil(img.height() / h))
        return img.subsample(k) if k > 1 else img
    try:
        pic = Image.open(io.BytesIO(data))
        pic.thumbnail((w, h))
        return ImageTk.PhotoImage(pic)
    except OSError:
        raise ValueError("Невідомий формат зображення.") from None


# ---------------------------------------------------------------- візуальні компоненти даних
class RecordDialog(tk.Toplevel):
    """Форма редагування запису: поля введення, список для поля підстановки, Memo."""

    def __init__(self, master: tk.Misc, dataset: Dataset) -> None:
        super().__init__(master)
        self.ds = dataset
        self.title("Новий запис" if dataset.state == "insert" else "Редагування запису")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(master)
        self.getters: dict[str, Callable[[], Any]] = {}
        self.choices: dict[str, dict[str, Any]] = {}
        body = tk.Frame(self, bg=BG)
        body.pack(padx=18, pady=(14, 6))
        self.form_fields = [f for f in dataset.fields if f.form and f.kind not in ("auto", "blob")]
        for row, f in enumerate(self.form_fields):
            tk.Label(body, text=f.caption, bg=BG, fg=DARK, font=UI_B).grid(row=row, column=0, sticky="nw",
                                                                            padx=(0, 10), pady=5)
            self._make_widget(body, f).grid(row=row, column=1, sticky="w", pady=5)
        hints = {"date": "дд.мм.рррр"}
        for row, f in enumerate(self.form_fields):
            if f.kind in hints:
                tk.Label(body, text=hints[f.kind], bg=BG, fg=MUTED, font=UI_S).grid(row=row, column=2, padx=8)
        buttons = tk.Frame(self, bg=BG)
        buttons.pack(fill="x", padx=18, pady=(4, 14))
        make_button(buttons, "Зберегти", self.save, primary=True).pack(side="right")
        make_button(buttons, "Скасувати", self.cancel).pack(side="right", padx=(0, 8))
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda _e: self.cancel())
        self.wait_visibility()
        self.grab_set()

    def _make_widget(self, parent: tk.Misc, f: Field) -> tk.Widget:
        initial = self.ds.edit_text(f.name)
        if f.kind == "memo":
            text = tk.Text(parent, width=38, height=4, font=UI, relief="solid", bd=1, wrap="word")
            text.insert("1.0", initial)
            self.getters[f.name] = lambda: text.get("1.0", "end-1c")
            return text
        if f.kind == "bool":
            var = tk.BooleanVar(value=bool(self.ds.value(f.name)))
            self.getters[f.name] = var.get
            return tk.Checkbutton(parent, text="Так", variable=var, bg=BG, activebackground=BG, font=UI)
        if f.kind == "lookup":
            pairs = self.ds.lookup_choices(f)
            self.choices[f.name] = {text: key for key, text in pairs}
            combo = ttk.Combobox(parent, values=[text for _k, text in pairs], state="readonly", width=34)
            combo.set(initial)
            self.getters[f.name] = combo.get
            return combo
        entry = tk.Entry(parent, width=36, font=UI, relief="solid", bd=1)
        entry.insert(0, initial)
        self.getters[f.name] = entry.get
        return entry

    def save(self) -> None:
        try:
            for f in self.form_fields:
                value = self.getters[f.name]()
                if f.kind == "lookup":
                    assert f.lookup is not None
                    key = self.choices[f.name].get(value)
                    if key is None:
                        raise DatasetError(f"Оберіть значення в полі «{f.caption}» зі списку.")
                    self.ds.set_value(f.lookup.key_field, key)
                else:
                    self.ds.set_value(f.name, value)
            self.ds.post()
        except DatasetError as exc:
            messagebox.showerror("Помилка даних", str(exc), parent=self)
            return
        self.destroy()

    def cancel(self) -> None:
        if self.ds.state in ("edit", "insert"):
            self.ds.cancel()
        self.destroy()


class DBNavigator(tk.Frame):
    """Аналог DBNavigator: переміщення, додавання, зміна, видалення, оновлення."""

    def __init__(self, master: tk.Misc, dataset: Dataset) -> None:
        super().__init__(master, bg=BG)
        self.ds = dataset
        self.buttons: dict[str, tk.Button] = {}
        spec = (("<<", "first", dataset.first), ("<", "prior", dataset.prior),
                (">", "next", dataset.next), (">>", "last", dataset.last),
                ("Додати", "insert", lambda: self._open_dialog(dataset.append)),
                ("Змінити", "edit", lambda: self._open_dialog(dataset.edit)),
                ("Видалити", "delete", self._delete), ("Оновити", "refresh", dataset.refresh))
        for text, name, action in spec:
            button = make_button(self, text, lambda a=action: self._run(a), small=True)
            button.pack(side="left", padx=1)
            self.buttons[name] = button
        self.counter = tk.Label(self, bg=BG, fg=MUTED, font=UI_S)
        self.counter.pack(side="left", padx=8)
        dataset.subscribe(self.update_state)
        self.bind("<Destroy>", lambda e: dataset.unsubscribe(self.update_state) if e.widget is self else None)
        self.update_state()

    def _run(self, action: Callable[[], None]) -> None:
        try:
            action()
        except DatasetError as exc:
            messagebox.showerror("Набір даних", str(exc), parent=self)

    def _open_dialog(self, start: Callable[[], None]) -> None:
        try:
            start()
        except DatasetError as exc:
            messagebox.showerror("Набір даних", str(exc), parent=self)
            return
        RecordDialog(self.winfo_toplevel(), self.ds)

    def _delete(self) -> None:
        if messagebox.askyesno("Видалення", "Видалити поточний запис?", parent=self):
            self.ds.delete()

    def update_state(self, _kind: str = "") -> None:
        browse = self.ds.state == "browse"
        has = browse and self.ds.count > 0
        for name in ("first", "prior", "next", "last", "edit", "delete"):
            self.buttons[name].configure(state="normal" if has else "disabled")
        for name in ("insert", "refresh"):
            self.buttons[name].configure(state="normal" if browse else "disabled")
        self.counter.configure(text=f"Запис {self.ds.index + 1} з {self.ds.count}" if has else "Немає записів")



class DBGrid(tk.Frame):
    """Enhanced DBGrid: searching, sorting, draggable columns and copying."""

    def __init__(self, master: tk.Misc, dataset: Dataset, height: int = 6) -> None:
        super().__init__(master, bg=BG)

        self.ds = dataset
        self.fields = [f for f in dataset.fields if f.visible]

        self._busy = False
        self._display_order = [f.name for f in self.fields]
        self._sort_field: str | None = None
        self._sort_reverse = False
        self._drag_start_index: int | None = None
        self._dragged_header = False

        # Search toolbar
        search_bar = tk.Frame(self, bg=BG)
        search_bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 5))

        tk.Label(
            search_bar,
            text="Пошук:",
            bg=BG,
            fg=DARK,
            font=UI_B
        ).pack(side="left", padx=(0, 6))

        self.search_var = tk.StringVar()

        self.search_entry = tk.Entry(
            search_bar,
            textvariable=self.search_var,
            font=UI,
            relief="solid",
            bd=1,
            width=28
        )
        self.search_entry.pack(side="left", fill="x", expand=True)

        make_button(
            search_bar,
            "Очистити",
            self.clear_search,
            small=True
        ).pack(side="left", padx=(5, 0))

        # Table
        self.tree = ttk.Treeview(
            self,
            columns=[f.name for f in self.fields],
            show="headings",
            height=height,
            selectmode="browse"
        )

        for f in self.fields:
            self.tree.heading(
                f.name,
                text=f.caption,
                command=lambda name=f.name: self.sort_by(name)
            )

            self.tree.column(
                f.name,
                width=f.width,
                minwidth=40,
                stretch=False,
                anchor="e" if f.kind in ("int", "real", "auto") else "w"
            )

        self.tree.tag_configure("even", background="white")
        self.tree.tag_configure("odd", background="#edf6f0")

        scroll_y = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.tree.yview
        )

        scroll_x = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self.tree.xview
        )

        self.tree.configure(
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set
        )

        self.tree.grid(row=1, column=0, sticky="nsew")
        scroll_y.grid(row=1, column=1, sticky="ns")
        scroll_x.grid(row=2, column=0, sticky="ew")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Events
        self.tree.bind("<<TreeviewSelect>>", self._selected)

        self.tree.bind(
            "<ButtonPress-1>",
            self._header_press,
            add="+"
        )

        self.tree.bind(
            "<ButtonRelease-1>",
            self._header_release,
            add="+"
        )

        self.tree.bind("<Control-c>", self.copy_selected)
        self.tree.bind("<Control-f>", self.focus_search)
        self.search_entry.bind("<Escape>", self.clear_search)

        self.search_var.trace_add(
            "write",
            self._search_changed
        )

        dataset.subscribe(self.refresh)

        self.bind(
            "<Destroy>",
            lambda e: dataset.unsubscribe(self.refresh)
            if e.widget is self else None
        )

        self.refresh("data")

    # ------------------------------------------------------
    # SEARCH

    def _search_changed(self, *_args: object) -> None:
        self.refresh("data")

    def clear_search(self, _event: object = None) -> str:
        self.search_var.set("")
        return "break"

    def focus_search(self, _event: object = None) -> str:
        self.search_entry.focus_set()
        self.search_entry.selection_range(0, "end")
        return "break"

    # ------------------------------------------------------
    # COLUMN DRAGGING

    def _column_index_at(self, x: int) -> int | None:
        column = self.tree.identify_column(x)

        if not column or column == "#0":
            return None

        try:
            index = int(column[1:]) - 1
        except ValueError:
            return None

        if 0 <= index < len(self._display_order):
            return index

        return None

    def _header_press(self, event: tk.Event) -> None:
        self._drag_start_index = None

        # Do not interfere with native column resizing.
        if self.tree.identify_region(event.x, event.y) != "heading":
            return

        self._drag_start_index = self._column_index_at(event.x)

    def _header_release(self, event: tk.Event) -> None:
        start = self._drag_start_index
        self._drag_start_index = None

        if start is None:
            return

        if self.tree.identify_region(event.x, event.y) != "heading":
            return

        target = self._column_index_at(event.x)

        if target is None or target == start:
            return

        order = list(self._display_order)
        moved_column = order.pop(start)
        order.insert(target, moved_column)

        self._display_order = order
        self.tree.configure(displaycolumns=tuple(order))

        # Prevent the release of a drag from triggering a sort click.
        self._dragged_header = True
        self.after_idle(self._reset_drag_flag)

    def _reset_drag_flag(self) -> None:
        self._dragged_header = False

    # ------------------------------------------------------
    # SORTING

    def _sort_value(self, field_name: str, value: str) -> tuple:
        field = next(
            (f for f in self.fields if f.name == field_name),
            None
        )

        value = str(value).strip()

        if not value:
            return (2, "")

        if field is not None:
            if field.kind in ("int", "auto"):
                try:
                    return (0, int(value.replace(" ", "")))
                except ValueError:
                    pass

            if field.kind == "real":
                try:
                    return (0, float(value.replace(",", ".")))
                except ValueError:
                    pass

            if field.kind == "date":
                for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
                    try:
                        return (
                            0,
                            datetime.strptime(value, fmt).timestamp()
                        )
                    except ValueError:
                        pass

        return (1, value.casefold())

    def sort_by(self, field_name: str) -> None:
        if self._dragged_header:
            return

        if self._sort_field == field_name:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_field = field_name
            self._sort_reverse = False

        self._apply_sort()

        for f in self.fields:
            caption = f.caption

            if f.name == self._sort_field:
                caption += " ▼" if self._sort_reverse else " ▲"

            self.tree.heading(
                f.name,
                text=caption,
                command=lambda name=f.name: self.sort_by(name)
            )

    def _apply_sort(self) -> None:
        if self._sort_field is None:
            return

        items = list(self.tree.get_children(""))

        items.sort(
            key=lambda iid: self._sort_value(
                self._sort_field,
                self.tree.set(iid, self._sort_field)
            ),
            reverse=self._sort_reverse
        )

        for position, iid in enumerate(items):
            self.tree.move(iid, "", position)

    # ------------------------------------------------------
    # COPY

    def copy_selected(self, _event: object = None) -> str:
        selection = self.tree.selection()

        if not selection:
            return "break"

        values = self.tree.item(
            selection[0],
            "values"
        )

        self.clipboard_clear()
        self.clipboard_append("\t".join(map(str, values)))

        return "break"

    # ------------------------------------------------------
    # REFRESH

    def refresh(self, kind: str = "data") -> None:
        self._busy = True

        try:
            if kind == "data":
                self.tree.delete(*self.tree.get_children())

                query = self.search_var.get().strip().casefold()
                visible_position = 0

                for i, row in enumerate(self.ds.rows):
                    values = [
                        self.ds.display(f, row)
                        for f in self.fields
                    ]

                    searchable_text = " ".join(
                        str(value or "")
                        for value in values
                    ).casefold()

                    if query and query not in searchable_text:
                        continue

                    tag = (
                        "even"
                        if visible_position % 2 == 0
                        else "odd"
                    )

                    self.tree.insert(
                        "",
                        "end",
                        iid=str(i),
                        values=values,
                        tags=(tag,)
                    )

                    visible_position += 1

                self._apply_sort()

            current_id = str(self.ds.index)

            if (
                0 <= self.ds.index < self.ds.count
                and self.tree.exists(current_id)
            ):
                self.tree.selection_set(current_id)
                self.tree.see(current_id)
            else:
                self.tree.selection_remove(
                    *self.tree.selection()
                )

        finally:
            self._busy = False

    def _selected(self, _event: object = None) -> None:
        if self._busy or self.ds.state != "browse":
            return

        selection = self.tree.selection()

        if selection:
            self.ds.move_to(int(selection[0]))

    def _selected(self, _event: object = None) -> None:
        if self._busy or self.ds.state != "browse":
            return
        selection = self.tree.selection()
        if selection:
            self.ds.move_to(int(selection[0]))


class DBMemo(tk.LabelFrame):
    """Аналог DBMemo (тут - для перегляду): показує Memo-поле поточного запису."""

    def __init__(self, master: tk.Misc, dataset: Dataset, field_name: str, title: str) -> None:
        super().__init__(master, text=title, bg=BG, fg=DARK, font=UI_B, padx=6, pady=4)
        self.ds, self.field_name = dataset, field_name
        self.text = tk.Text(self, width=30, height=6, wrap="word", font=UI, relief="solid", bd=1,
                            state="disabled", bg="white")
        self.text.pack(fill="both", expand=True)
        dataset.subscribe(self.refresh)
        self.bind("<Destroy>", lambda e: dataset.unsubscribe(self.refresh) if e.widget is self else None)
        self.refresh()

    def refresh(self, _kind: str = "") -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", self.ds.value(self.field_name) or "")
        self.text.configure(state="disabled")


class DBImage(tk.Frame):
    """Аналог Image для Blob-поля: пунктирна рамка, фото по центру, «Visible = false» без фото."""

    W, H = 230, 270

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=BG)
        self.canvas = tk.Canvas(self, width=self.W, height=self.H, bg="white", highlightthickness=0)
        self.canvas.pack()
        self.photo: tk.PhotoImage | None = None
        self.show(None)

    def show(self, data: bytes | None) -> None:
        c = self.canvas
        c.delete("all")
        self.photo = None
        c.create_rectangle(3, 3, self.W - 3, self.H - 3, outline="#888", dash=(6, 4))
        if not data:
            c.create_text(self.W / 2, self.H / 2, text="Фото відсутнє", fill=MUTED, font=UI)
            return
        try:
            self.photo = image_from_bytes(data, self.W - 12, self.H - 12)
        except ValueError as exc:
            c.create_text(self.W / 2, self.H / 2, text=str(exc), fill="#a33", font=UI_S, width=self.W - 30)
            return
        c.create_image(self.W / 2, self.H / 2, image=self.photo)


# ---------------------------------------------------------------- сторінки
class StudentsPage(tk.Frame):
    title = "Студенти групи"

    def __init__(self, master: tk.Misc, module: DataModule) -> None:
        super().__init__(master, bg=BG)
        self.ds = module.students
        self.pending: bytes | None = None  # фото, завантажене з файлу, але ще не збережене в БД
        tk.Label(self, text="База даних «Студенти групи»", bg=BG, fg=DARK,
                 font=("Segoe UI", 15, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(12, 0))
        tk.Label(self, text="Таблиця «Студенти»: клацніть по рядку, щоб побачити фотографію. "
                            "Додавання й зміна записів - кнопки навігатора.", bg=BG, fg=MUTED,
                 font=UI_S).grid(row=1, column=0, columnspan=2, sticky="w", padx=14)
        left = tk.Frame(self, bg=BG)
        left.grid(row=2, column=0, sticky="nsew", padx=14, pady=10)

        data_transfer_buttons(left, self.ds, "students").pack(
            anchor="w", pady=(0, 6)
        )
        
        DBGrid(left, self.ds, height=14).pack(fill="both", expand=True)
        DBNavigator(left, self.ds).pack(anchor="w", pady=(8, 0))
        right = tk.Frame(self, bg=BG)
        right.grid(row=2, column=1, sticky="n", padx=(0, 14), pady=10)
        self.image = DBImage(right)
        self.image.pack()
        make_button(right, "Завантажити фото", self.load_photo).pack(fill="x", pady=(8, 2))
        make_button(right, "Зберегти фото", self.save_photo, primary=True).pack(fill="x", pady=2)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.ds.subscribe(self._on_data)
        self.bind("<Destroy>", lambda e: self.ds.unsubscribe(self._on_data) if e.widget is self else None)
        self.show_current()

    def _on_data(self, kind: str) -> None:
        if kind in ("data", "cursor"):  # OnCellClick: показати фото поточного запису
            self.pending = None
            self.show_current()

    def show_current(self) -> None:
        row = self.ds.current
        self.image.show(row.get("photo") if row else None)

    def load_photo(self) -> None:
        """Button1: OpenPictureDialog -> Image1->LoadFromFile."""
        path = filedialog.askopenfilename(
            parent=self, title="Оберіть фотографію",
            filetypes=[("Зображення", "*.png *.gif *.jpg *.jpeg *.bmp"), ("Усі файли", "*.*")])
        if not path:
            return
        data = Path(path).read_bytes()
        if len(data) > MAX_PHOTO_BYTES:
            messagebox.showerror("Фото", "Файл завеликий (понад 5 МБ).", parent=self)
            return
        self.pending = data
        self.image.show(data)

    def save_photo(self) -> None:
        """Button2: Edit -> записати зображення в Blob-поле -> Post."""
        if self.ds.current is None:
            messagebox.showwarning("Фото", "Немає запису, до якого можна додати фото.", parent=self)
            return
        if self.pending is None:
            messagebox.showinfo("Фото", "Спочатку натисніть «Завантажити фото».", parent=self)
            return
        try:
            self.ds.edit()
            self.ds.set_value("photo", self.pending)
            self.ds.post()
        except DatasetError as exc:
            if self.ds.state in ("edit", "insert"):
                self.ds.cancel()
            messagebox.showerror("Фото", str(exc), parent=self)
            return
        messagebox.showinfo("Фото", "Фотографію збережено в базі даних.", parent=self)


class RentalPage(tk.Frame):
    title = "Перегляд таблиць"

    def __init__(self, master: tk.Misc, module: DataModule) -> None:
        super().__init__(master, bg=BG)
        tk.Label(self, text="База даних «Прокат касет»", bg=BG, fg=DARK,
                 font=("Segoe UI", 15, "bold")).grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(12, 4))

        def block(
            parent: tk.Misc,
            title: str,
            dataset: Dataset,
            height: int,
            filename: str
        ) -> tk.LabelFrame:
            frame = tk.LabelFrame(
                parent,
                text=title,
                bg=BG,
                fg=DARK,
                font=UI_B,
                padx=6,
                pady=4
            )

            data_transfer_buttons(frame, dataset, filename).pack(
                anchor="w", pady=(0, 5)
            )

            DBGrid(frame, dataset, height=height).pack(
                fill="both", expand=True
            )

            DBNavigator(frame, dataset).pack(
                anchor="w", pady=(6, 0)
            )

            return frame

        block(self, "Таблиця «Касети»", module.cassettes, 5, "cassettes").grid(
            row=1, column=0, columnspan=2, sticky="nsew",
            padx=(14, 6), pady=4
        )

        block(self, "Таблиця «Клієнти»", module.clients, 5, "clients").grid(
            row=1, column=2, sticky="nsew",
            padx=(6, 14), pady=4
        )

        block(self, "Таблиця «Прокат»", module.rentals, 7, "rentals").grid(
            row=2, column=0, columnspan=2, sticky="nsew",
            padx=(14, 6), pady=4
        )                                                      
        memos = tk.Frame(self, bg=BG)
        memos.grid(row=2, column=2, sticky="nsew", padx=(6, 14), pady=4)
        DBMemo(memos, module.cassettes, "info", "Інформація про касету").pack(fill="both", expand=True, pady=(0, 6))
        DBMemo(memos, module.clients, "info", "Інформація про клієнта").pack(fill="both", expand=True)
        for column, weight in ((0, 1), (1, 1), (2, 1)):
            self.columnconfigure(column, weight=weight)
        self.rowconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)


class SchemaPage(tk.Frame):
    title = "Схема даних"

    def __init__(self, master: tk.Misc, module: DataModule) -> None:
        super().__init__(master, bg=BG)
        tk.Label(self, text="Схема даних бази «Прокат касет»", bg=BG, fg=DARK,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=14, pady=(12, 0))
        tk.Label(self, text="Зв’язки «один до багатьох»: одна касета й один клієнт можуть бути в багатьох записах "
                            "прокату. Код касети й код клієнта в «Прокаті» - вторинні ключі.",
                 bg=BG, fg=MUTED, font=UI_S, wraplength=980, justify="left").pack(anchor="w", padx=14)
        self.canvas = tk.Canvas(self, width=1040, height=430, bg="white", highlightthickness=1,
                                highlightbackground=BORDER)
        self.canvas.pack(padx=14, pady=10)
        self.draw()

    def table(self, x: int, y: int, name: str, rows: list[tuple[str, str]]) -> dict[str, int]:
        """Малює таблицю; повертає y-координати рядків полів."""
        c, w = self.canvas, 250
        height = 34 + 26 * len(rows)
        c.create_rectangle(x, y, x + w, y + height, fill=CARD, outline=GREEN, width=2)
        c.create_rectangle(x, y, x + w, y + 34, fill=GREEN, outline=GREEN)
        c.create_text(x + w / 2, y + 17, text=name, fill="white", font=UI_B)
        anchors = {}
        for i, (field, role) in enumerate(rows):
            yy = y + 34 + 13 + 26 * i
            c.create_text(x + 10, yy, text=field, anchor="w", font=UI_B if role == "PK" else UI)
            if role:
                c.create_text(x + w - 10, yy, text=role, anchor="e", fill=MUTED, font=UI_S)
            anchors[field] = yy
        return anchors

    def draw(self) -> None:
        c = self.canvas
        cass = self.table(40, 40, "Касети", [("Код_касети", "PK"), ("Назва_касети", ""), ("Тип_касети", ""),
                                            ("Ціна", ""), ("Інф_касета", "Memo")])
        rent = self.table(395, 40, "Прокат", [("Код_операції", "PK"), ("Код_касети", "FK"), ("Дата_видачі", ""),
                                             ("Дата_прийому", ""), ("Код_клієнта", "FK"), ("Кількість_копій", ""),
                                             ("Дата_повернення", ""), ("Відмітка_повернення", "")])
        cli = self.table(750, 40, "Клієнти", [("Код_клієнта", "PK"), ("ПІБ", ""), ("Інф_клієнт", "Memo")])
        c.create_line(290, cass["Код_касети"], 395, rent["Код_касети"], width=2, fill="#444")
        c.create_text(300, cass["Код_касети"] - 10, text="1", font=UI_B)
        c.create_text(383, rent["Код_касети"] - 10, text="∞", font=UI_B)
        c.create_line(750, cli["Код_клієнта"], 645, rent["Код_клієнта"], width=2, fill="#444")
        c.create_text(740, cli["Код_клієнта"] - 10, text="1", font=UI_B)
        c.create_text(657, rent["Код_клієнта"] - 10, text="∞", font=UI_B)
        c.create_text(520, 345, text="Поле підстановки «Касета» в таблиці «Прокат» показує Назва_касети за Код_касети,\n"
                                     "поле «Клієнт» - ПІБ за Код_клієнта (властивості Lookup: Key Fields, Dataset, "
                                     "Lookup Keys, Result Field).", font=UI_S, fill=MUTED, justify="center")


# ---------------------------------------------------------------- вікно
class Lab13App(tk.Toplevel):
    PAGES: tuple[type[tk.Frame], ...] = (StudentsPage, RentalPage, SchemaPage)

    def __init__(self, master: tk.Misc | None = None, module: DataModule | None = None) -> None:
        super().__init__(master)
        self.owns_module = module is None
        self.module = module or DataModule()
        self.module.open_all()
        self.geometry("1120x780")
        self.minsize(1000, 700)
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self.close)

        head = tk.Frame(self, bg=HEADER)
        head.pack(fill="x")
        tk.Label(head, text="ПРАКТИЧНА РОБОТА №13", bg=HEADER, fg="white",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=26, pady=(12, 0))
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 6), background=PANEL, foreground=DARK, font=UI)
        style.map("TNotebook.Tab", background=[("selected", GREEN)], foreground=[("selected", "white")])
        style.configure("Treeview", rowheight=24, font=UI)
        style.configure("Treeview.Heading", font=UI_B)

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        for page_class in self.PAGES:
            notebook.add(page_class(notebook, self.module), text=page_class.title)  # type: ignore[call-arg]
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=10, pady=8)
        make_button(bottom, "Вихід", self.close).pack(side="right")

    def close(self) -> None:
        self.destroy()
        if self.owns_module:
            self.module.close()


def main() -> None:
    root = tk.Tk()
    root.withdraw()
    win = Lab13App(root)
    win.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
