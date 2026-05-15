"""
ShopOS — Dashboard Screen
Home screen: today's summary, low stock alerts, outstanding loans.
"""

import customtkinter as ctk
from datetime import datetime, date
from config import *
from ui.widgets import heading_label, small_label


class DashboardScreen(ctk.CTkFrame):
    def __init__(self, parent, session, navigate=None, **kwargs):
        super().__init__(parent, fg_color="#f1f5f9", **kwargs)
        self.session  = session
        self.navigate = navigate
        self._build()

    def _build(self):
        # ── Header ────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 0))

        heading_label(hdr, f"Good {'morning' if datetime.now().hour < 12 else 'afternoon'} 👋").pack(side="left")
        ctk.CTkLabel(hdr,
            text=date.today().strftime("%A, %d %B %Y"),
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            text_color="#6b7280"
        ).pack(side="right", pady=(8, 0))

        # ── Stat cards row ─────────────────────────────────────
        cards_row = ctk.CTkFrame(self, fg_color="transparent")
        cards_row.pack(fill="x", padx=24, pady=(16, 0))
        cards_row.columnconfigure((0, 1, 2, 3), weight=1, uniform="col")

        self._stat_frames = {}
        stat_defs = [
            ("today_sales",  "Today's Sales",    "₹0",   "💰", "#1a56db", "#e8f0fe"),
            ("today_bills",  "Bills Today",      "0",    "🧾", "#057a55", "#e6f4ea"),
            ("loans_due",    "Loans Outstanding","₹0",   "💳", "#c27803", "#fef3c0"),
            ("low_stock",    "Low Stock Items",  "0",    "⚠️",  "#e02424", "#fde8e8"),
        ]
        for col, (key, title, default, icon, color, bg) in enumerate(stat_defs):
            frame = self._stat_card(cards_row, title, default, icon, color, bg)
            frame.grid(row=0, column=col, padx=6, sticky="ew")
            self._stat_frames[key] = frame

        # ── Middle row: Low stock + Recent bills ───────────────
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="both", expand=True, padx=24, pady=16)
        mid.columnconfigure(0, weight=1)
        mid.columnconfigure(1, weight=2)
        mid.rowconfigure(0, weight=1)

        # Low stock panel
        self._build_low_stock_panel(mid)

        # Recent bills panel
        self._build_recent_bills_panel(mid)

        # ── Quick action buttons ───────────────────────────────
        self._build_quick_actions()

        # Load live data
        self._load_data()

    def _stat_card(self, parent, title, default_val, icon, color, bg):
        card = ctk.CTkFrame(parent, corner_radius=12,
                            fg_color=bg, border_width=0)
        card.pack_propagate(False)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(14, 0))
        ctk.CTkLabel(top, text=icon, font=(FONT_FAMILY, 20)).pack(side="left")
        ctk.CTkLabel(top, text=title,
                     font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                     text_color="#6b7280").pack(side="left", padx=8)

        val_label = ctk.CTkLabel(
            card, text=default_val,
            font=ctk.CTkFont(family=FONT_FAMILY, size=26, weight="bold"),
            text_color=color
        )
        val_label.pack(padx=16, pady=(4, 14), anchor="w")
        card._val_label = val_label
        return card

    def _build_low_stock_panel(self, parent):
        panel = ctk.CTkFrame(parent, corner_radius=12,
                             fg_color="white", border_width=1,
                             border_color="#e5e7eb")
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        hdr = ctk.CTkFrame(panel, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(hdr, text="⚠️  Low Stock",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
                     text_color="#92400e").pack(side="left")

        if self.navigate:
            ctk.CTkButton(hdr, text="View All →",
                          command=lambda: self.navigate("inventory"),
                          width=80, height=26,
                          fg_color="transparent", text_color=COLOR_PRIMARY,
                          hover_color="#eff6ff", font=(FONT_FAMILY, 11)
            ).pack(side="right")

        self.low_stock_frame = ctk.CTkScrollableFrame(
            panel, fg_color="transparent", height=200
        )
        self.low_stock_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _build_recent_bills_panel(self, parent):
        panel = ctk.CTkFrame(parent, corner_radius=12,
                             fg_color="white", border_width=1,
                             border_color="#e5e7eb")
        panel.grid(row=0, column=1, sticky="nsew")

        hdr = ctk.CTkFrame(panel, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(hdr, text="🧾  Recent Bills",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
                     text_color="#1e3a5f").pack(side="left")

        if self.navigate:
            ctk.CTkButton(hdr, text="Go to Billing →",
                          command=lambda: self.navigate("billing"),
                          width=110, height=26,
                          fg_color="transparent", text_color=COLOR_PRIMARY,
                          hover_color="#eff6ff", font=(FONT_FAMILY, 11)
            ).pack(side="right")

        self.bills_frame = ctk.CTkScrollableFrame(
            panel, fg_color="transparent", height=200
        )
        self.bills_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _build_quick_actions(self):
        bar = ctk.CTkFrame(self, fg_color="white", height=56,
                           corner_radius=0,
                           border_width=0)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        ctk.CTkLabel(bar, text="Quick actions:",
                     font=(FONT_FAMILY, 12), text_color="#6b7280"
        ).pack(side="left", padx=(20, 10), pady=10)

        actions = [
            ("➕ New Bill",       "billing"),
            ("📦 Add Stock",      "purchases"),
            ("💳 Record Payment", "loans"),
            ("📊 Reports",        "reports"),
        ]
        for label, key in actions:
            ctk.CTkButton(
                bar, text=label,
                command=lambda k=key: self.navigate(k) if self.navigate else None,
                height=36, width=140,
                fg_color="#f3f4f6", hover_color="#e5e7eb",
                text_color="#374151",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                corner_radius=8
            ).pack(side="left", padx=4, pady=10)

    # ─────────────────────────────────────────
    #  LIVE DATA LOADING
    # ─────────────────────────────────────────

    def _load_data(self):
        try:
            self._load_today_summary()
            self._load_low_stock()
            self._load_recent_bills()
        except Exception as e:
            print(f"Dashboard load error: {e}")

    def _load_today_summary(self):
        from services.billing_service import get_today_summary
        from services.billing_service import get_outstanding_loans

        summary = get_today_summary(self.session)
        loans   = get_outstanding_loans(self.session)
        total_loan_balance = sum(l.balance for l in loans)

        self._stat_frames["today_sales"]._val_label.configure(
            text=f"₹{summary['total_sales']:,.2f}"
        )
        self._stat_frames["today_bills"]._val_label.configure(
            text=str(summary["bill_count"])
        )
        self._stat_frames["loans_due"]._val_label.configure(
            text=f"₹{total_loan_balance:,.2f}"
        )

    def _load_low_stock(self):
        from services.inventory_service import get_low_stock_products

        # Clear existing
        for w in self.low_stock_frame.winfo_children():
            w.destroy()

        products = get_low_stock_products(self.session)

        self._stat_frames["low_stock"]._val_label.configure(
            text=str(len(products))
        )

        if not products:
            ctk.CTkLabel(
                self.low_stock_frame, text="✓  All stock levels are good",
                font=(FONT_FAMILY, 12), text_color=COLOR_SUCCESS
            ).pack(pady=20)
            return

        for p in products[:10]:
            row = ctk.CTkFrame(self.low_stock_frame,
                               fg_color="#fef9c3" if p.stock_qty > 0 else "#fee2e2",
                               corner_radius=6)
            row.pack(fill="x", pady=2, padx=4)

            ctk.CTkLabel(row, text=p.name,
                         font=(FONT_FAMILY, 12),
                         text_color="#92400e").pack(side="left", padx=10, pady=6)

            ctk.CTkLabel(row,
                         text=f"{p.stock_qty} {p.unit}  (min: {p.min_stock})",
                         font=(FONT_FAMILY, 11),
                         text_color="#b45309").pack(side="right", padx=10)

    def _load_recent_bills(self):
        from services.billing_service import get_bills

        for w in self.bills_frame.winfo_children():
            w.destroy()

        bills = get_bills(self.session, limit=8)

        if not bills:
            ctk.CTkLabel(
                self.bills_frame, text="No bills today yet",
                font=(FONT_FAMILY, 12), text_color="#9ca3af"
            ).pack(pady=20)
            return

        for b in bills:
            row = ctk.CTkFrame(self.bills_frame, fg_color="#f9fafb", corner_radius=6)
            row.pack(fill="x", pady=2, padx=4)

            badge_color = "#fce7f3" if b.is_loan else "#d1fae5"
            badge_text  = "LOAN" if b.is_loan else "PAID"
            badge_fg    = "#be185d" if b.is_loan else "#065f46"

            ctk.CTkLabel(row,
                text=b.invoice_no,
                font=ctk.CTkFont(family="Consolas", size=12, weight="bold"),
                text_color=COLOR_PRIMARY
            ).pack(side="left", padx=(10, 6), pady=6)

            ctk.CTkLabel(row,
                text=b.customer_name,
                font=(FONT_FAMILY, 12), text_color="#374151"
            ).pack(side="left")

            ctk.CTkLabel(row,
                text=badge_text,
                font=(FONT_FAMILY, 10, "bold"),
                text_color=badge_fg,
                fg_color=badge_color,
                corner_radius=4,
                width=40
            ).pack(side="right", padx=6)

            ctk.CTkLabel(row,
                text=f"₹{b.grand_total:,.2f}",
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                text_color="#111827"
            ).pack(side="right", padx=4)
