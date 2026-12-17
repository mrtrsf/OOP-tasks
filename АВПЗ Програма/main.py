"""Launch the local programming-learning system prototype."""
from __future__ import annotations

import argparse
import tkinter as tk
from pathlib import Path

from avpz_app.database import Database
from avpz_app.ui import LoginWindow, MainWindow


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Інформаційна система для вивчення програмування")
    parser.add_argument("--db", default=str(Path(__file__).with_name("data") / "avpz_learning.db"),
                        help="Шлях до SQLite бази даних (за замовчуванням data/avpz_learning.db).")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    db = Database(args.db)
    root = tk.Tk()
    holder: list[object] = []

    def logout() -> None:
        for widget in root.winfo_children():
            widget.destroy()
        holder.clear()
        LoginWindow(root, db, on_success).root.title("Вхід — Інформаційна система")

    def on_success(user) -> None:
        for widget in root.winfo_children():
            widget.destroy()
        holder.clear()
        holder.append(MainWindow(root, db, user, logout))

    LoginWindow(root, db, on_success)
    root.mainloop()
    try:
        db.close()
    except Exception:
        pass


if __name__ == "__main__":
    main()
