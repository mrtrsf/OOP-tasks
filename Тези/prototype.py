from __future__ import annotations

import math
import threading
import tkinter as tk
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from tkinter import filedialog, messagebox, ttk

from currency import NBU_URL, RateBook, RateUpdater, SourceRate, exchange, fmt_rate
from lab10 import ExpressionApp
try:  # чіткий (не розмитий) інтерфйс у Windows
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:  # noqa: BLE001
    pass

HEADER, BG, DARK, GREEN = "#133b2b", "#f1f8f3", "#133b2b", "#17864b"
PANEL, CARD, BORDER, MUTED = "#e3f1e7", "#f7fbf8", "#a9cdb5", "#587a66"
UI, UI_B, UI_S = ("Segoe UI", 10), ("Segoe UI", 10, "bold"), ("Segoe UI", 9)


# спільні дрібниці
def make_button(parent: tk.Misc, text: str, command: Callable[[], None],
                primary: bool = False) -> tk.Button:
    if primary:
        return tk.Button(parent, text=text, command=command, bg=GREEN, fg="white",
                         activebackground=DARK, activeforeground="white", relief="flat",
                         font=UI_B, pady=8, cursor="hand2")
    return tk.Button(parent, text=text, command=command, bg=PANEL, fg=DARK,
                     activebackground="#cfe6d6", relief="flat", font=UI, pady=8,
                     highlightbackground=BORDER, highlightthickness=1, cursor="hand2")


def make_card(parent: tk.Misc) -> tk.Frame:
    return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)


def section(parent: tk.Misc, text: str) -> tk.Label:
    return tk.Label(parent, text=text, bg=BG, fg=DARK, font=("Segoe UI", 11, "bold"), anchor="w")


def parse_decimal(text: str, name: str, *, allow_zero: bool = False) -> Decimal:
    raw = text.strip().replace(",", ".").replace(" ", "")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"У полі «{name}» потрібно ввести число.") from None
    if not value.is_finite():
        raise ValueError(f"У полі «{name}» потрібно ввести скінченне число.")
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"Поле «{name}» має бути {'невід’ємним' if allow_zero else 'додатним'} числом.")
    return value


class Tooltip:
    """Підказка біля елемента (аналог Hint / ShowHint)."""

    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _show(self, _event: object = None) -> None:
        if self.tip:
            return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, bg="#ffffe0", fg="#222", relief="solid", bd=1,
                 font=UI_S, padx=6, pady=3).pack()

    def _hide(self, _event: object = None) -> None:
        if self.tip:
            self.tip.destroy()
            self.tip = None


def run_async(widget: tk.Misc, work: Callable[[], object],
              done: Callable[[object, Exception | None], None]) -> None:
    """Виконує work() у потоці (вікно не «зависає»), а done(результат, помилка) - в головному потоці."""
    box: dict[str, object] = {}

    def target() -> None:
        try:
            box["ok"] = work()
        except Exception as exc:  # noqa: BLE001
            box["err"] = exc

    def poll() -> None:
        try:
            if "ok" in box or "err" in box:
                done(box.get("ok"), box.get("err"))  # type: ignore[arg-type]
            else:
                widget.after(100, poll)
        except tk.TclError:
            pass  # вікно закрили, поки йшло завантаження

    threading.Thread(target=target, daemon=True).start()
    widget.after(100, poll)


def update_rates_async(widget: tk.Misc, rates: RateBook, silent: bool = False,
                       on_finish: Callable[[], None] | None = None) -> None:
    """Оновлює курси з джерела й показує віконце «Курси успішно оновлено»."""
    updater = RateUpdater(rates.source_url)

    def work() -> dict[str, float]:
        return updater.find(updater.fetch_all(), rates.codes())

    def done(found: object, err: Exception | None) -> None:
        if err is not None:
            if not silent:
                messagebox.showerror("Оновлення курсів", str(err), parent=widget)
            return
        assert isinstance(found, dict)
        count = rates.apply_update(found)
        missing = [c for c in rates.codes() if c not in found]
        text = f"Курси успішно оновлено: {count} валют(и)."
        if missing:
            text += "\nНе знайдено в джерелі: " + ", ".join(missing)
        messagebox.showinfo("Курси оновлено", text, parent=widget)
        if on_finish:
            on_finish()

    run_async(widget, work, done)


# ---------------------------------------------------------------- вкладка 1: анкета
PHOTO_LABELS = ("Портретна фотографія", "Художня фотографія", "Третя фотографія")
UPLOAD_LABELS = ("Портрет", "Художнє", "Третє фото")


def draw_demo(c: tk.Canvas, i: int, w: int, h: int) -> None:
    """Демонстраційні зображення (малюються самі, файлів не потрібно)."""
    bg, dark, light, mid, title = (
        ("#d9efe0", "#17714a", "#7fbf96", "#55a676", "ДЕМО: ПОРТРЕТ"),
        ("#ece9d3", "#7a6a1f", "#d9c56a", "#b39a3e", "ДЕМО: ХУДОЖНЄ ФОТО"),
        ("#d9e8ef", "#1f6a7f", "#6ab5c9", "#3e8fa8", "ДЕМО: ТРЕТЄ ФОТО"),
    )[i]
    c.create_rectangle(0, 0, w, h, fill=bg, outline=BORDER)
    if i == 0:  # портрет: голова і плечі
        c.create_oval(w * 0.40, h * 0.22, w * 0.60, h * 0.62, fill=light, outline="")
        c.create_oval(w * 0.30, h * 0.58, w * 0.70, h * 1.15, fill=mid, outline="")
    elif i == 1:  # «художнє»: сонце і пагорби
        c.create_oval(w * 0.62, h * 0.18, w * 0.78, h * 0.18 + w * 0.16, fill=light, outline="")
        c.create_oval(-w * 0.2, h * 0.55, w * 0.55, h * 1.5, fill=mid, outline="")
        c.create_oval(w * 0.3, h * 0.65, w * 1.2, h * 1.6, fill=light, outline="")
    else:  # третє: три кола
        for k, color in enumerate((light, mid, dark)):
            c.create_oval(w * (0.22 + 0.2 * k), h * 0.3, w * (0.42 + 0.2 * k), h * 0.3 + w * 0.2,
                          fill=color, outline="")
    c.create_rectangle(w * 0.18, 12, w * 0.82, 52, fill=dark, outline="")
    c.create_text(w / 2, 32, text=title, fill="white", font=UI)
    c.create_rectangle(w * 0.18, h - 48, w * 0.82, h - 12, fill=dark, outline="")
    c.create_text(w * 0.18 + 10, h - 30, text="Замініть зображення власною фотографією",
                  fill="white", font=("Segoe UI", 8), anchor="w")


class StudentForm(tk.Frame):
    W, H = 470, 262
    FIELDS = ("Прізвище та ім’я", "Навчальна група", "Спеціальність", "Курс", "Навчальний заклад")

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=BG)
        self.entries: list[tk.Entry] = []
        self.custom: list[tk.PhotoImage | None] = [None, None, None]
        self.next_index = 0
        self.current: int | None = None
        self.status = tk.StringVar()
        self._build()
        self._next()  # одразу показати портретну фотографію

    def _build(self) -> None:
        tk.Label(self, text="Анкета студента", bg=BG, fg=DARK,
                 font=("Segoe UI", 20, "bold")).grid(row=0, column=0, columnspan=2, sticky="w",
                                                      padx=22, pady=(14, 0))
        tk.Label(self, text="Заповніть свої дані та завантажте фотографії. Демо-зображення можна замінити.",
                 bg=BG, fg=MUTED, font=UI_S).grid(row=1, column=0, columnspan=2, sticky="w", padx=22)

        left = tk.Frame(self, bg=BG)
        left.grid(row=2, column=0, sticky="n", padx=(22, 10), pady=12)
        section(left, "Особисті дані").pack(anchor="w")
        card = make_card(left)
        card.pack(fill="x", pady=(2, 0))
        for label in self.FIELDS:
            tk.Label(card, text=label, bg=CARD, fg=DARK, font=UI_B).pack(anchor="w", padx=18, pady=(14, 2))
            entry = tk.Entry(card, width=38, relief="solid", bd=1, font=UI)
            entry.pack(padx=18, ipady=6)
            self.entries.append(entry)
        make_button(card, "Очистити анкету", self.clear).pack(fill="x", padx=18, pady=18)

        right = tk.Frame(self, bg=BG)
        right.grid(row=2, column=1, sticky="n", padx=(10, 22), pady=12)
        section(right, "Фотографії").pack(anchor="w")
        card = make_card(right)
        card.pack(fill="x", pady=(2, 0))
        self.canvas = tk.Canvas(card, width=self.W, height=self.H, highlightthickness=0, bg=CARD)
        self.canvas.pack(padx=16, pady=(16, 6))
        tk.Label(card, textvariable=self.status, bg=CARD, fg=MUTED, font=UI_S).pack(anchor="w", padx=16)

        row = tk.Frame(card, bg=CARD)
        row.pack(fill="x", padx=16, pady=8)
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        self.next_btn = make_button(row, "", self._next, primary=True)
        self.next_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.hide_btn = make_button(row, "Забрати фотографію", self._hide)
        self.hide_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        tk.Label(card, text="Завантажити свої фотографії:", bg=CARD, fg=DARK,
                 font=UI_B).pack(anchor="w", padx=16, pady=(6, 2))
        up = tk.Frame(card, bg=CARD)
        up.pack(fill="x", padx=16)
        for i, text in enumerate(UPLOAD_LABELS):
            up.columnconfigure(i, weight=1)
            make_button(up, text, lambda i=i: self._upload(i)).grid(row=0, column=i, sticky="ew", padx=3)
        tk.Label(card, text="Після приховування фото порядок перемикання зберігається.",
                 bg=CARD, fg=MUTED, font=UI_S).pack(anchor="w", padx=16, pady=(8, 14))

    # ----- перемикання фото (модифікації 8.5.23-8.5.28)
    def _next(self) -> None:
        index = self.next_index
        self.next_index = (self.next_index + 1) % len(PHOTO_LABELS)
        self._show(index)

    def _hide(self) -> None:
        self._show(None)

    def _show(self, index: int | None) -> None:
        self.current = index
        c = self.canvas
        c.delete("all")
        if index is None:
            c.create_rectangle(0, 0, self.W, self.H, fill="#d9efe0", outline=BORDER)
            c.create_text(self.W / 2, self.H / 2, text="Фотографію приховано", fill=MUTED, font=UI)
            self.status.set("Зараз показано: фото приховано")
            self.hide_btn.grid_remove()  # друга кнопка зникає
        else:
            if self.custom[index] is not None:
                c.create_rectangle(0, 0, self.W, self.H, fill="#ffffff", outline=BORDER)
                c.create_image(self.W / 2, self.H / 2, image=self.custom[index])
            else:
                draw_demo(c, index, self.W, self.H)
            self.status.set(f"Зараз показано: {PHOTO_LABELS[index]}")
            self.hide_btn.grid()
        self.next_btn.configure(text=PHOTO_LABELS[self.next_index])  # підпис = наступне фото

    def _load(self, path: str) -> tk.PhotoImage:
        try:
            from PIL import Image, ImageTk  # необов’язково: pip install pillow (тоді й JPG)
        except ImportError:
            img = tk.PhotoImage(file=path)  # без Pillow - лише PNG/GIF
            k = max(1, math.ceil(img.width() / self.W), math.ceil(img.height() / self.H))
            return img.subsample(k) if k > 1 else img
        pic = Image.open(path)
        pic.thumbnail((self.W, self.H))
        return ImageTk.PhotoImage(pic)

    def _upload(self, i: int) -> None:
        path = filedialog.askopenfilename(
            parent=self, title=f"Оберіть фото: {UPLOAD_LABELS[i]}",
            filetypes=[("Зображення", "*.png *.gif *.jpg *.jpeg *.bmp"), ("Усі файли", "*.*")])
        if not path:
            return
        try:
            self.custom[i] = self._load(path)
        except (OSError, tk.TclError) as exc:
            messagebox.showerror("Фото", f"Не вдалося відкрити зображення.\nБез Pillow підтримуються "
                                         f"лише PNG і GIF.\n\n{exc}", parent=self)
            return
        self._show(i)

    def clear(self) -> None:
        for entry in self.entries:
            entry.delete(0, "end")


# вкладка 2: обмін валюти
class CurrencyForm(tk.Frame):
    def __init__(self, master: tk.Misc, rates: RateBook, on_exit: Callable[[], None],
                 on_settings: Callable[[], None]) -> None:
        super().__init__(master, bg=BG)
        self.rates = rates
        self.code = tk.StringVar()
        self.buy = tk.StringVar()
        self.sell = tk.StringVar()
        self.mode = tk.StringVar(value="buy")
        self.amount = tk.StringVar(value="0")
        self.result = tk.StringVar()
        self.amount_label = tk.StringVar()
        self.result_label = tk.StringVar()
        self.direction_text = tk.StringVar()
        self.name_text = tk.StringVar()
        self.updated_text = tk.StringVar()
        self.to_uah = True
        self._build(on_exit, on_settings)
        rates.subscribe(self.refresh)
        self.refresh()

    def _build(self, on_exit: Callable[[], None], on_settings: Callable[[], None]) -> None:
        tk.Label(self, text="Обмін валюти", bg=BG, fg=DARK,
                 font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=22, pady=(14, 0))
        tk.Label(self, text="Оберіть валюту, перевірте курси й суму. Постійні курси та автооновлення - "
                            "у налаштуваннях.", bg=BG, fg=MUTED, font=UI_S).pack(anchor="w", padx=22)
        card = make_card(self)
        card.pack(fill="x", padx=22, pady=14)
        card.columnconfigure(1, weight=1)

        def label(text: str | None, row: int, var: tk.StringVar | None = None) -> None:
            tk.Label(card, text=text, textvariable=var, bg=CARD, fg=DARK, font=UI_B).grid(
                row=row, column=0, sticky="w", padx=(18, 10), pady=8)

        label("Валюта", 0)
        top = tk.Frame(card, bg=CARD)
        top.grid(row=0, column=1, sticky="w", pady=8)
        self.combo = ttk.Combobox(top, textvariable=self.code, state="readonly", width=10, font=UI)
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self._fill_rates())
        tk.Label(top, textvariable=self.name_text, bg=CARD, fg=MUTED, font=UI).pack(side="left", padx=10)

        label("Курс купівлі, грн", 1)
        buy = tk.Entry(card, textvariable=self.buy, relief="solid", bd=1, font=UI, width=16)
        buy.grid(row=1, column=1, sticky="w", ipady=4)
        label("Курс продажу, грн", 2)
        sell = tk.Entry(card, textvariable=self.sell, relief="solid", bd=1, font=UI, width=16)
        sell.grid(row=2, column=1, sticky="w", ipady=4)
        Tooltip(buy, "Курс, за яким пункт обміну КУПУЄ валюту у клієнта")
        Tooltip(sell, "Курс, за яким пункт обміну ПРОДАЄ валюту клієнту")

        label("Операція", 3)
        ops = tk.Frame(card, bg=CARD)
        ops.grid(row=3, column=1, sticky="w")
        for text, value in (("Купівля (пункт купує валюту)", "buy"), ("Продаж (пункт продає валюту)", "sell")):
            tk.Radiobutton(ops, text=text, value=value, variable=self.mode, bg=CARD, activebackground=CARD,
                           fg=DARK, font=UI, anchor="w").pack(anchor="w")

        label("Напрямок", 4)
        direction = tk.Frame(card, bg=CARD)
        direction.grid(row=4, column=1, sticky="w", pady=6)
        arrow = tk.Button(direction, text="⇄", command=self._toggle, bg=GREEN, fg="white",
                          activebackground=DARK, activeforeground="white", relief="flat",
                          font=("Segoe UI", 13, "bold"), width=4, cursor="hand2")
        arrow.pack(side="left")
        Tooltip(arrow, "Змінити напрямок обміну")
        tk.Label(direction, textvariable=self.direction_text, bg=CARD, fg=DARK, font=UI).pack(side="left", padx=10)

        label(None, 5, self.amount_label)
        tk.Entry(card, textvariable=self.amount, relief="solid", bd=1, font=UI, width=16).grid(
            row=5, column=1, sticky="w", ipady=4)
        label(None, 6, self.result_label)
        tk.Entry(card, textvariable=self.result, state="readonly", relief="solid", bd=1, font=UI_B,
                 width=16).grid(row=6, column=1, sticky="w", ipady=4)  # лише для читання

        buttons = tk.Frame(card, bg=CARD)
        buttons.grid(row=7, column=0, columnspan=2, sticky="ew", padx=18, pady=(14, 6))
        for i in range(4):
            buttons.columnconfigure(i, weight=1)
        make_button(buttons, "Конвертувати", self.convert, primary=True).grid(row=0, column=0, sticky="ew", padx=3)
        make_button(buttons, "Очистити", self.clear).grid(row=0, column=1, sticky="ew", padx=3)
        make_button(buttons, "Налаштування курсів…", on_settings).grid(row=0, column=2, sticky="ew", padx=3)
        make_button(buttons, "Вихід", on_exit).grid(row=0, column=3, sticky="ew", padx=3)
        tk.Label(card, textvariable=self.updated_text, bg=CARD, fg=MUTED, font=UI_S).grid(
            row=8, column=0, columnspan=2, sticky="w", padx=18, pady=(2, 14))

    def refresh(self) -> None:
        """Викликається при зміні довідника курсів (у т.ч. після автооновлення)."""
        codes = self.rates.codes()
        self.combo.configure(values=codes)
        if self.code.get() not in codes:
            self.code.set(codes[0])
        self._fill_rates()
        self.updated_text.set(f"Курси оновлено: {self.rates.updated_at}" if self.rates.updated_at
                              else "Курси навчальні (не з джерела). Оновіть їх у налаштуваннях.")
        self._labels()

    def _fill_rates(self) -> None:
        cur = self.rates.get(self.code.get())
        self.buy.set(fmt_rate(cur.buy))
        self.sell.set(fmt_rate(cur.sell))
        self.name_text.set(cur.name)
        self._labels()

    def _labels(self) -> None:
        code = self.code.get()
        self.direction_text.set(f"{code} → гривня" if self.to_uah else f"гривня → {code}")
        self.amount_label.set(f"Сума, {code}" if self.to_uah else "Сума, грн")
        self.result_label.set("Результат, грн" if self.to_uah else f"Результат, {code}")

    def _toggle(self) -> None:
        self.to_uah = not self.to_uah
        self.result.set("")
        self._labels()

    def convert(self) -> None:
        try:
            rate = parse_decimal(self.buy.get() if self.mode.get() == "buy" else self.sell.get(), "курс")
            amount = parse_decimal(self.amount.get(), "сума", allow_zero=True)
            self.result.set(f"{exchange(amount, rate, self.to_uah):.2f}")
        except ValueError as exc:
            messagebox.showerror("Помилка введення", str(exc), parent=self)

    def clear(self) -> None:
        self.amount.set("0")
        self.result.set("")
        self._fill_rates()


# вкладка 3: милі
class DistanceForm(tk.Frame):
    FACTORS = {"land": Decimal("1.609344"), "nautical": Decimal("1.852")}

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=BG)
        self.kind = tk.StringVar(value="land")
        self.direction = tk.StringVar(value="to_km")
        self.value = tk.StringVar(value="10")
        self.result = tk.StringVar()
        tk.Label(self, text="Милі та кілометри", bg=BG, fg=DARK,
                 font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=22, pady=(14, 0))
        tk.Label(self, text="1 звичайна миля = 1,609344 км; 1 морська миля = 1,852 км.", bg=BG,
                 fg=MUTED, font=UI_S).pack(anchor="w", padx=22)
        card = make_card(self)
        card.pack(fill="x", padx=22, pady=14)

        def group(title: str, var: tk.StringVar, items: tuple[tuple[str, str], ...]) -> None:
            tk.Label(card, text=title, bg=CARD, fg=DARK, font=UI_B).pack(anchor="w", padx=18, pady=(14, 2))
            for text, value in items:
                tk.Radiobutton(card, text=text, value=value, variable=var, bg=CARD, activebackground=CARD,
                               fg=DARK, font=UI).pack(anchor="w", padx=30)

        group("Тип милі", self.kind, (("Звичайна миля", "land"), ("Морська миля", "nautical")))
        group("Напрямок переведення", self.direction,
              (("Милі → кілометри", "to_km"), ("Кілометри → милі", "to_miles")))
        tk.Label(card, text="Значення", bg=CARD, fg=DARK, font=UI_B).pack(anchor="w", padx=18, pady=(14, 2))
        tk.Entry(card, textvariable=self.value, relief="solid", bd=1, font=UI, width=24).pack(
            anchor="w", padx=18, ipady=4)
        make_button(card, "Обчислити", self.calculate, primary=True).pack(anchor="w", padx=18, pady=12, ipadx=24)
        tk.Label(card, text="Результат", bg=CARD, fg=DARK, font=UI_B).pack(anchor="w", padx=18)
        tk.Entry(card, textvariable=self.result, state="readonly", relief="solid", bd=1, font=UI_B,
                 width=24).pack(anchor="w", padx=18, pady=(2, 18), ipady=4)

    def calculate(self) -> None:
        try:
            value = parse_decimal(self.value.get(), "Значення", allow_zero=True)
        except ValueError as exc:
            messagebox.showerror("Помилка введення", str(exc), parent=self)
            return
        k = self.FACTORS[self.kind.get()]
        res, unit = (value * k, "км") if self.direction.get() == "to_km" else (value / k, "миль")
        self.result.set(f"{res.quantize(Decimal('0.000001'), rounding=ROUND_HALF_UP):f} {unit}")


# вікно
class Lab08App(tk.Toplevel):
    def __init__(self, master: tk.Misc | None, rates: RateBook | None = None) -> None:
        super().__init__(master)
        self.rates = rates or RateBook()
        self._settings: CurrencySettings | None = None
        self._lab10: ExpressionApp | None = None
        self.title("Віконний Інтерфейс")
        self.geometry("1040x800")
        self.minsize(960, 720)
        self.configure(bg=BG)

        head = tk.Frame(self, bg=HEADER)
        head.pack(fill="x")
        tk.Label(head, text="Інформаційна система для вивчення програмування", bg=HEADER, fg="white",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=26, pady=(14, 0))
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 8), background=PANEL, foreground=DARK, font=UI)
        style.map("TNotebook.Tab", background=[("selected", GREEN)], foreground=[("selected", "white")])

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=12, pady=(12, 0))
        notebook.add(StudentForm(notebook), text="Анкета студента")
        notebook.add(CurrencyForm(notebook, self.rates, self.destroy, self.open_settings), text="Обмін валюти")
        notebook.add(DistanceForm(notebook), text="Милі та кілометри")

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=12, pady=10)
        make_button(bottom, "Налаштування курсів валют…", self.open_settings).pack(side="left")
        make_button(bottom, "Закрити вікно", self.destroy).pack(side="right")
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=12, pady=10)
        make_button(bottom, "Налаштування курсів валют…", self.open_settings).pack(side="left")
        make_button(bottom, "Практична №10 – вирази…", self.open_lab10).pack(side="left", padx=(8, 0))
        make_button(bottom, "Закрити вікно", self.destroy).pack(side="right")

    def open_settings(self) -> None:
        if self._settings is not None and self._settings.winfo_exists():
            self._settings.lift()
            return
        self._settings = CurrencySettings(self, self.rates)
    def open_lab10(self) -> None:
        if self._lab10 is not None and self._lab10.winfo_exists():
            self._lab10.lift()  # вікно вже відкрито
            return
        self._lab10 = ExpressionApp(self, self.rates)

# ---------------------------------------------------------------- налаштування курсів
class CurrencySettings(tk.Toplevel):
    def __init__(self, master: tk.Misc | None, rates: RateBook) -> None:
        super().__init__(master)
        self.rates = rates
        self.available: list[SourceRate] = []
        self.title("Налаштування курсів валют")
        self.geometry("620x760")
        self.configure(bg=BG)

        self.code = tk.StringVar()
        self.buy = tk.StringVar()
        self.sell = tk.StringVar()
        self.new_code, self.new_name = tk.StringVar(), tk.StringVar()
        self.new_buy, self.new_sell = tk.StringVar(), tk.StringVar()
        self.source_pick = tk.StringVar()
        self.auto = tk.BooleanVar(value=rates.auto_update)
        self.url = tk.StringVar(value=rates.source_url)
        self.spread = tk.StringVar(value=fmt_rate(rates.spread_percent))
        self.info = tk.StringVar()
        self.status = tk.StringVar()
        self._build()
        rates.subscribe(self._reload)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._reload()

    def _close(self) -> None:
        self.rates.unsubscribe(self._reload)
        self.destroy()

    @staticmethod
    def _row(parent: tk.Misc, text: str, var: tk.StringVar, row: int, width: int = 18) -> None:
        tk.Label(parent, text=text, bg=CARD, fg=DARK, font=UI).grid(row=row, column=0, sticky="w", padx=14, pady=5)
        tk.Entry(parent, textvariable=var, relief="solid", bd=1, font=UI, width=width).grid(
            row=row, column=1, sticky="w", ipady=3)

    def _build(self) -> None:
        pad = {"padx": 16, "pady": (12, 0)}

        section(self, "Курси валют").pack(anchor="w", **pad)
        card = make_card(self)
        card.pack(fill="x", padx=16, pady=(2, 0))
        tk.Label(card, text="Валюта", bg=CARD, fg=DARK, font=UI).grid(row=0, column=0, sticky="w", padx=14, pady=8)
        self.combo = ttk.Combobox(card, textvariable=self.code, state="readonly", width=12, font=UI)
        self.combo.grid(row=0, column=1, sticky="w")
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self._pick())
        self._row(card, "Курс купівлі, грн", self.buy, 1)
        self._row(card, "Курс продажу, грн", self.sell, 2)
        row = tk.Frame(card, bg=CARD)
        row.grid(row=3, column=0, columnspan=2, sticky="w", padx=14, pady=10)
        make_button(row, "Зберегти курс", self.save_rate, primary=True).pack(side="left", padx=(0, 8), ipadx=8)
        make_button(row, "Видалити валюту", self.delete).pack(side="left", ipadx=8)

        section(self, "Нова валюта").pack(anchor="w", **pad)
        card = make_card(self)
        card.pack(fill="x", padx=16, pady=(2, 0))
        src = tk.Frame(card, bg=CARD)
        src.grid(row=0, column=0, columnspan=2, sticky="w", padx=14, pady=8)
        make_button(src, "Список із джерела", self.load_list).pack(side="left", padx=(0, 8), ipadx=6)
        self.pick_combo = ttk.Combobox(src, textvariable=self.source_pick, state="readonly", width=30, font=UI)
        self.pick_combo.pack(side="left")
        self.pick_combo.bind("<<ComboboxSelected>>", lambda _e: self._from_source())
        self._row(card, "Код (наприклад, CHF)", self.new_code, 1, 10)
        self._row(card, "Назва", self.new_name, 2, 26)
        self._row(card, "Курс купівлі, грн", self.new_buy, 3)
        self._row(card, "Курс продажу, грн", self.new_sell, 4)
        make_button(card, "Додати валюту", self.add_currency, primary=True).grid(
            row=5, column=0, columnspan=2, sticky="w", padx=14, pady=10, ipadx=8)

        section(self, "Автоматичне оновлення курсів").pack(anchor="w", **pad)
        card = make_card(self)
        card.pack(fill="x", padx=16, pady=(2, 0))
        tk.Checkbutton(card, text="Оновлювати курси автоматично під час запуску програми", variable=self.auto,
                       bg=CARD, activebackground=CARD, fg=DARK, font=UI).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 2))
        self._row(card, "Джерело (URL)", self.url, 1, 48)
        self._row(card, "Спред купівля/продаж, %", self.spread, 2, 10)
        row = tk.Frame(card, bg=CARD)
        row.grid(row=3, column=0, columnspan=2, sticky="w", padx=14, pady=8)
        make_button(row, "Оновити зараз", self.update_now, primary=True).pack(side="left", padx=(0, 8), ipadx=8)
        make_button(row, "Зберегти налаштування", self.save_settings).pack(side="left", ipadx=8)
        tk.Label(card, textvariable=self.info, bg=CARD, fg=MUTED, font=UI_S).grid(
            row=4, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 10))

        tk.Label(self, textvariable=self.status, bg=BG, fg=GREEN, font=UI).pack(anchor="w", padx=16, pady=(10, 0))
        make_button(self, "Закрити", self._close).pack(anchor="e", padx=16, pady=10, ipadx=16)

    # ----- дії
    def _reload(self) -> None:
        codes = self.rates.codes()
        self.combo.configure(values=codes)
        if self.code.get() not in codes:
            self.code.set(codes[0])
        self._pick()
        self.info.set(f"Останнє оновлення: {self.rates.updated_at}" if self.rates.updated_at
                      else "Курси ще не оновлювалися з джерела.")

    def _pick(self) -> None:
        cur = self.rates.get(self.code.get())
        self.buy.set(fmt_rate(cur.buy))
        self.sell.set(fmt_rate(cur.sell))

    def _persist(self, message: str) -> None:
        self.status.set(message if self.rates.save() else "Не вдалося записати rates.json.")

    def save_rate(self) -> None:
        try:
            buy = float(parse_decimal(self.buy.get(), "Курс купівлі"))
            sell = float(parse_decimal(self.sell.get(), "Курс продажу"))
            self.rates.set_rates(self.code.get(), buy, sell)
        except ValueError as exc:
            messagebox.showerror("Помилка введення", str(exc), parent=self)
            return
        self._persist(f"Курси {self.code.get()} збережено.")

    def delete(self) -> None:
        code = self.code.get()
        if not messagebox.askyesno("Видалення", f"Видалити валюту {code}?", parent=self):
            return
        try:
            self.rates.remove(code)
        except ValueError as exc:
            messagebox.showerror("Видалення", str(exc), parent=self)
            return
        self._persist(f"Валюту {code} видалено.")

    def add_currency(self) -> None:
        try:
            buy = float(parse_decimal(self.new_buy.get(), "Курс купівлі"))
            sell = float(parse_decimal(self.new_sell.get(), "Курс продажу"))
            self.rates.add(self.new_code.get(), self.new_name.get(), buy, sell)
        except ValueError as exc:
            messagebox.showerror("Помилка введення", str(exc), parent=self)
            return
        self.code.set(self.new_code.get().strip().upper())
        self._reload()
        self._persist(f"Валюту {self.code.get()} додано.")

    def load_list(self) -> None:
        updater = RateUpdater(self.url.get().strip() or NBU_URL)
        self.status.set("Завантаження списку…")

        def done(rows: object, err: Exception | None) -> None:
            if err is not None:
                self.status.set("")
                messagebox.showerror("Список валют", str(err), parent=self)
                return
            assert isinstance(rows, list)
            self.available = rows  # уже відсортовано за кодом
            self.pick_combo.configure(values=[f"{r.code} – {r.name}" for r in rows])
            self.status.set(f"Отримано валют: {len(rows)}. Оберіть зі списку.")

        run_async(self, updater.fetch_all, done)

    def _from_source(self) -> None:
        code = self.source_pick.get().split(" – ")[0]
        row = next((r for r in self.available if r.code == code), None)
        if row is None:
            return
        try:
            spread = float(parse_decimal(self.spread.get(), "Спред", allow_zero=True)) / 100
        except ValueError:
            spread = self.rates.spread_percent / 100
        self.new_code.set(row.code)
        self.new_name.set(row.name)
        self.new_buy.set(fmt_rate(row.rate * (1 - spread)))
        self.new_sell.set(fmt_rate(row.rate * (1 + spread)))

    def save_settings(self) -> bool:
        try:
            self.rates.spread_percent = float(parse_decimal(self.spread.get(), "Спред", allow_zero=True))
        except ValueError as exc:
            messagebox.showerror("Помилка введення", str(exc), parent=self)
            return False
        self.rates.auto_update = self.auto.get()
        self.rates.source_url = self.url.get().strip() or NBU_URL
        self._persist("Налаштування збережено.")
        return True

    def update_now(self) -> None:
        if self.save_settings():
            self.status.set("Оновлення…")
            update_rates_async(self, self.rates, on_finish=lambda: self.status.set("Курси оновлено."))


def main() -> None:
    root = tk.Tk()
    root.withdraw()
    win = Lab08App(root)
    win.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
