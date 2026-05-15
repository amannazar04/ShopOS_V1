"""
ShopOS — Reusable UI Widgets
Common styled components used across all screens.
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from config import *


# ─────────────────────────────────────────────
#  STYLED BUTTONS
# ─────────────────────────────────────────────

def primary_button(parent, text, command=None, width=140, **kwargs):
    return ctk.CTkButton(
        parent, text=text, command=command, width=width,
        fg_color=COLOR_PRIMARY, hover_color=COLOR_PRIMARY_DK,
        font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
        corner_radius=8, height=36, **kwargs
    )

def success_button(parent, text, command=None, width=140, **kwargs):
    return ctk.CTkButton(
        parent, text=text, command=command, width=width,
        fg_color=COLOR_SUCCESS, hover_color="#046049",
        font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
        corner_radius=8, height=36, **kwargs
    )

def danger_button(parent, text, command=None, width=140, **kwargs):
    return ctk.CTkButton(
        parent, text=text, command=command, width=width,
        fg_color=COLOR_DANGER, hover_color="#b91c1c",
        font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
        corner_radius=8, height=36, **kwargs
    )

def secondary_button(parent, text, command=None, width=140, **kwargs):
    return ctk.CTkButton(
        parent, text=text, command=command, width=width,
        fg_color="transparent", hover_color="#e2e8f0",
        text_color="#374151", border_width=1, border_color="#d1d5db",
        font=ctk.CTkFont(family=FONT_FAMILY, size=13),
        corner_radius=8, height=36, **kwargs
    )


# ─────────────────────────────────────────────
#  LABELS
# ─────────────────────────────────────────────

def heading_label(parent, text, **kwargs):
    return ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold"),
        **kwargs
    )

def section_label(parent, text, **kwargs):
    return ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
        text_color="#374151", **kwargs
    )

def small_label(parent, text, color="#6b7280", **kwargs):
    return ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(family=FONT_FAMILY, size=11),
        text_color=color, **kwargs
    )

def amount_label(parent, text, color=COLOR_PRIMARY, **kwargs):
    """Large styled label for rupee amounts."""
    return ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
        text_color=color, **kwargs
    )


# ─────────────────────────────────────────────
#  FORM FIELDS
# ─────────────────────────────────────────────

def labeled_entry(parent, label_text, row, col=0, width=220,
                  placeholder="", colspan=1):
    """Label + Entry pair, placed in a grid."""
    ctk.CTkLabel(
        parent, text=label_text,
        font=ctk.CTkFont(family=FONT_FAMILY, size=12),
        text_color="#374151"
    ).grid(row=row, column=col, sticky="w", padx=(0, 6), pady=(8, 0))
    entry = ctk.CTkEntry(
        parent, width=width, placeholder_text=placeholder,
        font=ctk.CTkFont(family=FONT_FAMILY, size=13),
        corner_radius=6, height=34
    )
    entry.grid(row=row+1, column=col, columnspan=colspan,
               sticky="ew", pady=(0, 4))
    return entry

def labeled_dropdown(parent, label_text, values, row, col=0, width=220):
    ctk.CTkLabel(
        parent, text=label_text,
        font=ctk.CTkFont(family=FONT_FAMILY, size=12),
        text_color="#374151"
    ).grid(row=row, column=col, sticky="w", padx=(0, 6), pady=(8, 0))
    var = tk.StringVar(value=values[0] if values else "")
    dropdown = ctk.CTkOptionMenu(
        parent, values=values, variable=var, width=width,
        font=ctk.CTkFont(family=FONT_FAMILY, size=13),
        corner_radius=6
    )
    dropdown.grid(row=row+1, column=col, sticky="ew", pady=(0, 4))
    return dropdown, var


# ─────────────────────────────────────────────
#  DATA TABLE (using ttk.Treeview — best option for tabular data in Tkinter)
# ─────────────────────────────────────────────

def styled_table(parent, columns: list, height=18):
    """
    columns: list of (column_id, display_name, width, anchor)
    Returns the Treeview widget. Caller adds rows with table.insert().
    """
    # Style the treeview to match the app
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("ShopOS.Treeview",
        background="#ffffff", foreground="#111827",
        rowheight=32, fieldbackground="#ffffff",
        font=(FONT_FAMILY, 12), borderwidth=0
    )
    style.configure("ShopOS.Treeview.Heading",
        background="#f3f4f6", foreground="#374151",
        font=(FONT_FAMILY, 12, "bold"), relief="flat", padding=(8, 6)
    )
    style.map("ShopOS.Treeview",
        background=[("selected", "#dbeafe")],
        foreground=[("selected", "#1e40af")]
    )

    frame = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10,
                         border_width=1, border_color="#e5e7eb")
    frame.pack(fill="both", expand=True)

    col_ids = [c[0] for c in columns]
    tree = ttk.Treeview(frame, columns=col_ids, show="headings",
                        height=height, style="ShopOS.Treeview",
                        selectmode="browse")

    for col_id, col_name, col_width, anchor in columns:
        tree.heading(col_id, text=col_name, anchor=anchor)
        tree.column(col_id, width=col_width, minwidth=50, anchor=anchor)

    # Scrollbars
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    frame.grid_rowconfigure(0, weight=1)
    frame.grid_columnconfigure(0, weight=1)

    # Alternating row colours
    tree.tag_configure("odd",  background="#f9fafb")
    tree.tag_configure("even", background="#ffffff")
    tree.tag_configure("low",  background="#fef3c7")   # low stock warning
    tree.tag_configure("loan", background="#fce7f3")   # loan row
    tree.tag_configure("paid", background="#d1fae5")   # cleared loan

    return tree, frame


def clear_table(tree):
    """Remove all rows from a Treeview."""
    tree.delete(*tree.get_children())


def insert_row(tree, values: tuple, tags=("even",)):
    tree.insert("", "end", values=values, tags=tags)


# ─────────────────────────────────────────────
#  SEARCH BAR
# ─────────────────────────────────────────────

def search_bar(parent, placeholder="Search...", command=None, width=280):
    """Search entry with a magnifier icon label."""
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    ctk.CTkLabel(frame, text="🔍", font=(FONT_FAMILY, 14)).pack(side="left", padx=(0, 4))
    entry = ctk.CTkEntry(
        frame, width=width, placeholder_text=placeholder,
        font=ctk.CTkFont(family=FONT_FAMILY, size=13),
        corner_radius=20, height=34, border_width=1
    )
    entry.pack(side="left")
    if command:
        entry.bind("<KeyRelease>", lambda e: command(entry.get()))
    return frame, entry


# ─────────────────────────────────────────────
#  STATUS BAR (bottom of the window)
# ─────────────────────────────────────────────

class StatusBar(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, height=28, corner_radius=0,
                         fg_color="#f1f5f9", **kwargs)
        self._label = ctk.CTkLabel(
            self, text="Ready", font=(FONT_FAMILY, 11),
            text_color="#64748b"
        )
        self._label.pack(side="left", padx=12)

    def set(self, message: str, color: str = "#64748b"):
        self._label.configure(text=message, text_color=color)

    def ok(self, message: str):
        self.set(f"✓  {message}", COLOR_SUCCESS)

    def error(self, message: str):
        self.set(f"✗  {message}", COLOR_DANGER)

    def info(self, message: str):
        self.set(f"ℹ  {message}", COLOR_PRIMARY)


# ─────────────────────────────────────────────
#  CONFIRM DIALOG
# ─────────────────────────────────────────────

def confirm_dialog(title: str, message: str) -> bool:
    """Simple yes/no dialog. Returns True if user clicks Yes."""
    dialog = ctk.CTkToplevel()
    dialog.title(title)
    dialog.geometry("380x160")
    dialog.resizable(False, False)
    dialog.grab_set()

    result = tk.BooleanVar(value=False)

    ctk.CTkLabel(dialog, text=message,
                 font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                 wraplength=340).pack(pady=(24, 16), padx=20)

    btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
    btn_frame.pack()

    def yes():
        result.set(True)
        dialog.destroy()

    def no():
        dialog.destroy()

    danger_button(btn_frame, "Yes, proceed", command=yes, width=140).pack(side="left", padx=6)
    secondary_button(btn_frame, "Cancel", command=no, width=100).pack(side="left", padx=6)

    dialog.wait_window()
    return result.get()


# ─────────────────────────────────────────────
#  TOAST NOTIFICATION (non-blocking popup)
# ─────────────────────────────────────────────

def show_toast(root, message: str, duration_ms=2500, success=True):
    """Shows a small floating notification that auto-dismisses."""
    color = COLOR_SUCCESS if success else COLOR_DANGER
    toast = tk.Toplevel(root)
    toast.overrideredirect(True)
    toast.attributes("-topmost", True)

    # Position bottom-right of root window
    rx = root.winfo_x() + root.winfo_width() - 320
    ry = root.winfo_y() + root.winfo_height() - 70
    toast.geometry(f"300x48+{rx}+{ry}")

    tk.Label(
        toast, text=message,
        bg=color, fg="white",
        font=(FONT_FAMILY, 12),
        padx=16, pady=12
    ).pack(fill="both", expand=True)

    toast.after(duration_ms, toast.destroy)
