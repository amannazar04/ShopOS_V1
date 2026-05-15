"""
ShopOS — App Configuration
Central place for all constants: colours, fonts, sizes.
Change here → reflects everywhere.
"""

import os
from pathlib import Path

# ─────────────────────────────────────────────
#  PATHS
# ─────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
ASSETS_DIR  = BASE_DIR / "assets"
REPORTS_DIR = BASE_DIR / "reports"
DB_PATH     = BASE_DIR / "shop.db"

# ─────────────────────────────────────────────
#  APP INFO
# ─────────────────────────────────────────────
APP_NAME    = "ShopOS"
APP_VERSION = "1.0.0"
WINDOW_TITLE= f"{APP_NAME} v{APP_VERSION}"
WINDOW_SIZE = "1200x720"
MIN_SIZE    = (1000, 600)

# ─────────────────────────────────────────────
#  THEME
# ─────────────────────────────────────────────
# CustomTkinter appearance: "Dark", "Light", or "System"
APPEARANCE_MODE = "Light"
COLOR_THEME     = "blue"    # built-in: "blue", "dark-blue", "green"

# Brand colours (used in sidebar, headers, buttons)
COLOR_PRIMARY    = "#1a56db"   # blue
COLOR_PRIMARY_DK = "#1041a3"   # darker blue for hover
COLOR_SUCCESS    = "#057a55"   # green (paid, in-stock)
COLOR_WARNING    = "#c27803"   # amber (low stock, partial)
COLOR_DANGER     = "#e02424"   # red (overdue loans, out of stock)
COLOR_SIDEBAR_BG = "#1e2a3a"   # dark navy sidebar
COLOR_SIDEBAR_FG = "#cbd5e1"   # sidebar text

# ─────────────────────────────────────────────
#  FONTS
# ─────────────────────────────────────────────
FONT_FAMILY  = "Segoe UI"    # Windows default, clean
FONT_NORMAL  = (FONT_FAMILY, 13)
FONT_SMALL   = (FONT_FAMILY, 11)
FONT_LARGE   = (FONT_FAMILY, 15)
FONT_HEADING = (FONT_FAMILY, 18, "bold")
FONT_TITLE   = (FONT_FAMILY, 22, "bold")
FONT_MONO    = ("Consolas", 12)   # for invoice numbers, amounts

# ─────────────────────────────────────────────
#  GST RATES (standard Indian GST slabs)
# ─────────────────────────────────────────────
GST_RATES = [0.0, 5.0, 12.0, 18.0, 28.0]

# ─────────────────────────────────────────────
#  UNITS (common for a small shop)
# ─────────────────────────────────────────────
UNITS = ["pcs", "kg", "g", "litre", "ml", "box", "packet",
         "dozen", "bundle", "pair", "set", "metre", "feet"]

# ─────────────────────────────────────────────
#  PRODUCT CATEGORIES (editable in settings)
# ─────────────────────────────────────────────
DEFAULT_CATEGORIES = [
    "General", "Groceries", "Beverages", "Snacks",
    "Dairy", "Stationery", "Household", "Personal Care", "Other"
]

# ─────────────────────────────────────────────
#  PAYMENT MODES
# ─────────────────────────────────────────────
PAYMENT_MODES = ["Cash", "UPI", "Card", "Loan"]

# ─────────────────────────────────────────────
#  EXPENSE CATEGORIES
# ─────────────────────────────────────────────
EXPENSE_CATEGORIES = [
    "Rent", "Electricity", "Water", "Internet",
    "Staff Salary", "Packaging", "Transport", "Maintenance", "Other"
]
