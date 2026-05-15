"""
ShopOS — Entry Point
Run this file to start the application.
  Development:   python main.py
  Production:    ShopOS.exe (built by PyInstaller)
"""

import os
import sys
import customtkinter as ctk

# ── Make sure imports work whether run from source or .exe ───────────────
if getattr(sys, "frozen", False):
    # Running as compiled PyInstaller executable
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BASE_DIR)

# ── Apply theme BEFORE creating any widgets ──────────────────────────────
from config import APPEARANCE_MODE, COLOR_THEME, WINDOW_TITLE, WINDOW_SIZE, MIN_SIZE
ctk.set_appearance_mode(APPEARANCE_MODE)
ctk.set_default_color_theme(COLOR_THEME)

# ── Initialise database (creates shop.db on first run) ───────────────────
from database.db import init_db
init_db()


def main():
    # ── Root window ───────────────────────────────────────────────────────
    root = ctk.CTk()
    root.title(WINDOW_TITLE)
    root.geometry(WINDOW_SIZE)
    root.minsize(*MIN_SIZE)

    # App icon (if logo exists)
    try:
        from config import ASSETS_DIR
        ico_path = ASSETS_DIR / "icon.ico"
        if ico_path.exists():
            root.iconbitmap(str(ico_path))
    except Exception:
        pass

    # ── Show login screen ─────────────────────────────────────────────────
    from ui.login import LoginScreen
    from ui.main_window import MainWindow

    login_frame = [None]   # mutable container so callback can reference it

    def on_login_success(session):
        """Called by LoginScreen when PIN is correct."""
        if login_frame[0]:
            login_frame[0].destroy()
        MainWindow(root, session=session)

    login_frame[0] = LoginScreen(root, on_success=on_login_success)

    # ── Graceful shutdown ─────────────────────────────────────────────────
    def on_close():
        try:
            # Auto-backup on close if backup path is configured
            from database.db import get_settings, get_session
            s = get_session()
            settings = get_settings(s)
            if settings and settings.backup_path:
                from services.backup_service import auto_backup
                auto_backup(settings.backup_path)
            s.close()
        except Exception as e:
            print(f"Shutdown cleanup error: {e}")
        finally:
            root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
