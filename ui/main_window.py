"""
ShopOS — Main Window
The primary shell after login: sidebar navigation + content area.
Screens are loaded lazily into the content frame.
"""

import customtkinter as ctk
import tkinter as tk
from datetime import datetime
from config import *
from ui.widgets import StatusBar


# Sidebar navigation items: (display_name, icon_emoji, screen_key)
NAV_ITEMS = [
    ("Dashboard",   "📊", "dashboard"),
    ("Billing",     "🧾", "billing"),
    ("Inventory",   "📦", "inventory"),
    ("Purchases",   "🛒", "purchases"),
    ("Loans",       "💳", "loans"),
    ("Reports",     "📈", "reports"),
    ("Expenses",    "💰", "expenses"),
    ("Settings",    "⚙️",  "settings"),
]


class MainWindow(ctk.CTkFrame):
    """
    Top-level frame that replaces the login screen.
    Holds: sidebar | content_area
    """

    def __init__(self, parent, session, **kwargs):
        super().__init__(parent, fg_color="#f1f5f9", **kwargs)
        self.session       = session
        self._screens      = {}          # cache of loaded screen frames
        self._active_key   = None
        self._nav_buttons  = {}          # sidebar buttons for highlight

        self.pack(fill="both", expand=True)
        self._build_layout()
        self._navigate("dashboard")      # open dashboard by default

    # ─────────────────────────────────────────
    #  LAYOUT BUILD
    # ─────────────────────────────────────────

    def _build_layout(self):
        # ── Sidebar ───────────────────────────
        self.sidebar = ctk.CTkFrame(
            self, width=220, corner_radius=0,
            fg_color=COLOR_SIDEBAR_BG
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self._build_sidebar()

        # ── Right side ────────────────────────
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True)

        # Top bar (date/time + shop name)
        self.topbar = ctk.CTkFrame(
            right, height=52, corner_radius=0,
            fg_color="white",
            border_width=0
        )
        self.topbar.pack(fill="x")
        self.topbar.pack_propagate(False)
        self._build_topbar()

        # Content area — screens load here
        self.content = ctk.CTkFrame(right, fg_color="#f1f5f9", corner_radius=0)
        self.content.pack(fill="both", expand=True, padx=0, pady=0)

        # Status bar at the bottom
        self.status_bar = StatusBar(right)
        self.status_bar.pack(fill="x", side="bottom")

    def _build_sidebar(self):
        # App logo / name
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent", height=72)
        logo_frame.pack(fill="x", padx=0)
        logo_frame.pack_propagate(False)

        ctk.CTkLabel(
            logo_frame, text="🏪  ShopOS",
            font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold"),
            text_color="white"
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Divider
        ctk.CTkFrame(self.sidebar, height=1, fg_color="#2d3f55").pack(fill="x")

        # Nav buttons
        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, pady=(8, 0))

        for label, icon, key in NAV_ITEMS:
            btn = ctk.CTkButton(
                nav_frame,
                text=f"  {icon}   {label}",
                command=lambda k=key: self._navigate(k),
                anchor="w",
                width=220, height=44,
                fg_color="transparent",
                hover_color="#2d3f55",
                text_color=COLOR_SIDEBAR_FG,
                font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                corner_radius=0
            )
            btn.pack(fill="x", pady=1)
            self._nav_buttons[key] = btn

        # Bottom: logout / lock
        ctk.CTkFrame(self.sidebar, height=1, fg_color="#2d3f55").pack(fill="x", side="bottom")
        ctk.CTkButton(
            self.sidebar,
            text="  🔒   Lock Screen",
            command=self._lock,
            anchor="w",
            width=220, height=40,
            fg_color="transparent",
            hover_color="#2d3f55",
            text_color="#94a3b8",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            corner_radius=0
        ).pack(fill="x", side="bottom")

    def _build_topbar(self):
        # Screen title (updated on navigation)
        self.topbar_title = ctk.CTkLabel(
            self.topbar, text="Dashboard",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color="#111827"
        )
        self.topbar_title.pack(side="left", padx=20)

        # Live clock on the right
        self.clock_label = ctk.CTkLabel(
            self.topbar, text="",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            text_color="#6b7280"
        )
        self.clock_label.pack(side="right", padx=20)
        self._tick_clock()

    def _tick_clock(self):
        now = datetime.now().strftime("%A, %d %b %Y   %I:%M %p")
        self.clock_label.configure(text=now)
        self.after(30_000, self._tick_clock)   # update every 30 seconds

    # ─────────────────────────────────────────
    #  NAVIGATION
    # ─────────────────────────────────────────

    def _navigate(self, screen_key: str):
        """Load and show a screen. Caches already-built screens."""

        # Unhighlight previous button
        if self._active_key and self._active_key in self._nav_buttons:
            self._nav_buttons[self._active_key].configure(
                fg_color="transparent", text_color=COLOR_SIDEBAR_FG
            )

        # Highlight active button
        if screen_key in self._nav_buttons:
            self._nav_buttons[screen_key].configure(
                fg_color=COLOR_PRIMARY, text_color="white"
            )

        self._active_key = screen_key
        label = next((n for n, _, k in NAV_ITEMS if k == screen_key), screen_key.title())
        self.topbar_title.configure(text=label)

        # Hide current screen
        for frame in self._screens.values():
            frame.pack_forget()

        # Build screen if not cached, then show it
        if screen_key not in self._screens:
            self._screens[screen_key] = self._build_screen(screen_key)

        if self._screens[screen_key]:
            self._screens[screen_key].pack(fill="both", expand=True)

    def _build_screen(self, key: str):
        """Lazy-load each screen module."""
        try:
            if key == "dashboard":
                from ui.dashboard import DashboardScreen
                return DashboardScreen(self.content, self.session, navigate=self._navigate)

            elif key == "billing":
                from ui.billing import BillingScreen
                return BillingScreen(self.content, self.session,
                                     status_bar=self.status_bar)

            elif key == "inventory":
                from ui.inventory import InventoryScreen
                return InventoryScreen(self.content, self.session,
                                       status_bar=self.status_bar)

            elif key == "purchases":
                from ui.purchases import PurchasesScreen
                return PurchasesScreen(self.content, self.session,
                                       status_bar=self.status_bar)

            elif key == "loans":
                from ui.loans import LoansScreen
                return LoansScreen(self.content, self.session,
                                   status_bar=self.status_bar)

            elif key == "reports":
                from ui.reports import ReportsScreen
                return ReportsScreen(self.content, self.session)

            elif key == "expenses":
                from ui.expenses import ExpensesScreen
                return ExpensesScreen(self.content, self.session,
                                      status_bar=self.status_bar)

            elif key == "settings":
                from ui.settings import SettingsScreen
                return SettingsScreen(self.content, self.session,
                                      status_bar=self.status_bar)

        except Exception as e:
            # Show a placeholder if the screen isn't built yet
            frame = ctk.CTkFrame(self.content, fg_color="#f1f5f9")
            ctk.CTkLabel(
                frame,
                text=f"🚧  {key.title()} screen\ncoming in next phase",
                font=ctk.CTkFont(family=FONT_FAMILY, size=16),
                text_color="#9ca3af"
            ).place(relx=0.5, rely=0.5, anchor="center")
            return frame

    def _lock(self):
        """Re-show login screen (session stays open)."""
        from ui.login import LoginScreen
        for frame in self._screens.values():
            frame.pack_forget()
        self.pack_forget()

        def on_unlock(new_session):
            login.pack_forget()
            self.session = new_session
            self.pack(fill="both", expand=True)

        root = self.winfo_toplevel()
        login = LoginScreen(root, on_success=on_unlock)

    def refresh_current(self):
        """Force-rebuild the active screen (useful after data changes)."""
        if self._active_key in self._screens:
            self._screens[self._active_key].destroy()
            del self._screens[self._active_key]
        self._navigate(self._active_key)

    def set_status(self, message: str, kind: str = "info"):
        if kind == "ok":
            self.status_bar.ok(message)
        elif kind == "error":
            self.status_bar.error(message)
        else:
            self.status_bar.info(message)
