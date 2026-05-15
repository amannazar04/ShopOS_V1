"""
ShopOS — Login Screen
PIN-based entry screen shown on app launch.
"""

import customtkinter as ctk
import tkinter as tk
from config import *
from database.db import get_settings, get_session


class LoginScreen(ctk.CTkFrame):
    """
    Shown before the main window. Asks for admin PIN.
    on_success callback is called with the session when PIN is correct.
    """

    def __init__(self, parent, on_success, **kwargs):
        super().__init__(parent, fg_color="#f8fafc", **kwargs)
        self.on_success  = on_success
        self.pin_var     = tk.StringVar()
        self._attempts   = 0
        self._build_ui()

    def _build_ui(self):
        self.pack(fill="both", expand=True)

        # Centre column
        centre = ctk.CTkFrame(self, fg_color="transparent")
        centre.place(relx=0.5, rely=0.5, anchor="center")

        # Logo / shop name placeholder
        ctk.CTkLabel(
            centre, text="🏪",
            font=ctk.CTkFont(size=52)
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            centre, text=APP_NAME,
            font=ctk.CTkFont(family=FONT_FAMILY, size=28, weight="bold"),
            text_color=COLOR_PRIMARY
        ).pack()

        ctk.CTkLabel(
            centre, text="Shop Management System",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            text_color="#6b7280"
        ).pack(pady=(2, 32))

        # PIN card
        card = ctk.CTkFrame(centre, width=320, corner_radius=16,
                            fg_color="white",
                            border_width=1, border_color="#e5e7eb")
        card.pack(padx=20)
        card.pack_propagate(False)

        ctk.CTkLabel(
            card, text="Enter PIN to continue",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color="#374151"
        ).pack(pady=(24, 12))

        # PIN entry (shows dots)
        self.pin_entry = ctk.CTkEntry(
            card, textvariable=self.pin_var,
            show="●", width=200, height=44,
            font=ctk.CTkFont(family=FONT_FAMILY, size=22),
            corner_radius=10, justify="center",
            placeholder_text="• • • •"
        )
        self.pin_entry.pack(pady=(0, 6))
        self.pin_entry.bind("<Return>", lambda e: self._try_login())
        self.pin_entry.focus()

        # Error message label (hidden by default)
        self.error_label = ctk.CTkLabel(
            card, text="",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            text_color=COLOR_DANGER
        )
        self.error_label.pack()

        # Login button
        ctk.CTkButton(
            card, text="Unlock →", command=self._try_login,
            width=200, height=40,
            fg_color=COLOR_PRIMARY, hover_color=COLOR_PRIMARY_DK,
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            corner_radius=10
        ).pack(pady=(10, 24))

        # Numpad (helpful since shop staff may prefer clicking)
        self._build_numpad(centre)

        ctk.CTkLabel(
            centre, text="Default PIN: 1234  •  Change in Settings",
            font=ctk.CTkFont(family=FONT_FAMILY, size=10),
            text_color="#9ca3af"
        ).pack(pady=(16, 0))

    def _build_numpad(self, parent):
        pad_frame = ctk.CTkFrame(parent, fg_color="transparent")
        pad_frame.pack(pady=(16, 0))

        buttons = [
            ["1", "2", "3"],
            ["4", "5", "6"],
            ["7", "8", "9"],
            ["⌫", "0", "✓"],
        ]
        for row_vals in buttons:
            row = ctk.CTkFrame(pad_frame, fg_color="transparent")
            row.pack(pady=3)
            for val in row_vals:
                if val == "⌫":
                    btn = ctk.CTkButton(
                        row, text=val, width=68, height=48,
                        fg_color="#fee2e2", hover_color="#fecaca",
                        text_color=COLOR_DANGER,
                        font=ctk.CTkFont(family=FONT_FAMILY, size=16),
                        corner_radius=10,
                        command=self._backspace
                    )
                elif val == "✓":
                    btn = ctk.CTkButton(
                        row, text=val, width=68, height=48,
                        fg_color=COLOR_SUCCESS, hover_color="#046049",
                        text_color="white",
                        font=ctk.CTkFont(family=FONT_FAMILY, size=16),
                        corner_radius=10,
                        command=self._try_login
                    )
                else:
                    v = val
                    btn = ctk.CTkButton(
                        row, text=val, width=68, height=48,
                        fg_color="#f3f4f6", hover_color="#e5e7eb",
                        text_color="#111827",
                        font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold"),
                        corner_radius=10,
                        command=lambda d=v: self._append_digit(d)
                    )
                btn.pack(side="left", padx=3)

    def _append_digit(self, digit: str):
        current = self.pin_var.get()
        if len(current) < 6:
            self.pin_var.set(current + digit)

    def _backspace(self):
        current = self.pin_var.get()
        self.pin_var.set(current[:-1])

    def _try_login(self):
        entered = self.pin_var.get().strip()
        if not entered:
            self.error_label.configure(text="Please enter your PIN")
            return

        session = get_session()
        try:
            settings = get_settings(session)
            if entered == settings.admin_pin:
                self.on_success(session)
            else:
                self._attempts += 1
                self.pin_var.set("")
                if self._attempts >= 3:
                    self.error_label.configure(
                        text=f"Incorrect PIN ({self._attempts} attempts). Try: {settings.admin_pin}"
                    )
                else:
                    self.error_label.configure(
                        text=f"Incorrect PIN. Attempt {self._attempts}/3"
                    )
                self.pin_entry.focus()
        except Exception as e:
            self.error_label.configure(text=f"Error: {e}")
        finally:
            pass
