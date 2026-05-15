"""
ShopOS — Database Models
All SQLAlchemy ORM models for the shop management system.
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    Date, Text, ForeignKey, CheckConstraint, create_engine
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()


# ─────────────────────────────────────────────
#  PRODUCTS / INVENTORY
# ─────────────────────────────────────────────
class Product(Base):
    __tablename__ = "products"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    name          = Column(String(200), nullable=False)
    category      = Column(String(100), default="General")
    unit          = Column(String(30), default="pcs")       # pcs, kg, litre, box, etc.

    # Pricing
    cost_price    = Column(Float, nullable=False, default=0.0)
    sell_price    = Column(Float, nullable=False, default=0.0)

    # GST
    gst_rate      = Column(Float, default=0.0)              # e.g. 18.0 for 18%
    hsn_code      = Column(String(20), default="")          # optional HSN/SAC code

    # Stock
    stock_qty     = Column(Float, default=0.0)
    min_stock     = Column(Float, default=5.0)              # alert below this
    stock_date    = Column(Date, default=datetime.today)    # last stock entry date
    expiry_date   = Column(Date, nullable=True)

    # Supplier
    supplier_name = Column(String(150), default="")
    supplier_phone= Column(String(20), default="")

    # Meta
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.now)
    updated_at    = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Notes
    notes         = Column(Text, default="")

    # Relationships
    bill_items    = relationship("BillItem", back_populates="product")
    purchases     = relationship("Purchase", back_populates="product")
    stock_logs    = relationship("StockLog", back_populates="product")

    def __repr__(self):
        return f"<Product {self.name} | ₹{self.sell_price} | qty:{self.stock_qty}>"

    @property
    def is_low_stock(self):
        return self.stock_qty <= self.min_stock

    @property
    def profit_margin(self):
        if self.cost_price > 0:
            return round(((self.sell_price - self.cost_price) / self.cost_price) * 100, 2)
        return 0.0


# ─────────────────────────────────────────────
#  BILLS (invoices)
# ─────────────────────────────────────────────
class Bill(Base):
    __tablename__ = "bills"

    id                  = Column(Integer, primary_key=True, autoincrement=True)
    invoice_no          = Column(String(20), unique=True, nullable=False)  # e.g. INV-00042

    # Customer (optional for walk-in)
    customer_name       = Column(String(150), default="Walk-in Customer")
    customer_phone      = Column(String(20), default="")

    # Totals
    subtotal_before_tax = Column(Float, default=0.0)    # sum of billed_price * qty
    total_discount      = Column(Float, default=0.0)    # sum of (unit_price - billed_price) * qty
    total_cgst          = Column(Float, default=0.0)
    total_sgst          = Column(Float, default=0.0)
    extra_discount      = Column(Float, default=0.0)    # bill-level discount
    grand_total         = Column(Float, default=0.0)

    # Payment
    payment_mode        = Column(String(30), default="Cash")  # Cash, UPI, Card, Loan
    amount_paid         = Column(Float, default=0.0)
    change_given        = Column(Float, default=0.0)

    # Loan flag
    is_loan             = Column(Boolean, default=False)
    loan_paid           = Column(Boolean, default=False)

    # Meta
    bill_date           = Column(DateTime, default=datetime.now)
    notes               = Column(Text, default="")
    created_by          = Column(String(50), default="admin")

    # Relationships
    items               = relationship("BillItem", back_populates="bill", cascade="all, delete-orphan")
    loan                = relationship("Loan", back_populates="bill", uselist=False)

    def __repr__(self):
        return f"<Bill {self.invoice_no} | ₹{self.grand_total} | {'LOAN' if self.is_loan else 'PAID'}>"


# ─────────────────────────────────────────────
#  BILL ITEMS (line items in a bill)
# ─────────────────────────────────────────────
class BillItem(Base):
    __tablename__ = "bill_items"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    bill_id         = Column(Integer, ForeignKey("bills.id", ondelete="CASCADE"), nullable=False)
    product_id      = Column(Integer, ForeignKey("products.id"), nullable=True)

    # Product snapshot (stored so bill is accurate even if product is edited/deleted later)
    product_name    = Column(String(200), nullable=False)
    product_unit    = Column(String(30), default="pcs")
    hsn_code        = Column(String(20), default="")

    # Pricing
    unit_price      = Column(Float, nullable=False)     # catalogue price at time of sale
    billed_price    = Column(Float, nullable=False)     # ACTUAL charged price (may be lower)
    quantity        = Column(Float, nullable=False, default=1.0)

    # GST — computed on billed_price, stored permanently
    gst_rate        = Column(Float, default=0.0)
    cgst_rate       = Column(Float, default=0.0)        # gst_rate / 2
    sgst_rate       = Column(Float, default=0.0)        # gst_rate / 2
    cgst_amount     = Column(Float, default=0.0)
    sgst_amount     = Column(Float, default=0.0)

    # Computed totals (stored for reporting consistency)
    discount_amount = Column(Float, default=0.0)        # (unit_price - billed_price) * qty
    taxable_amount  = Column(Float, default=0.0)        # billed_price * qty (before tax)
    subtotal        = Column(Float, default=0.0)        # taxable_amount + cgst + sgst

    # Relationships
    bill            = relationship("Bill", back_populates="items")
    product         = relationship("Product", back_populates="bill_items")

    def compute(self):
        """Call this after setting unit_price, billed_price, quantity, gst_rate."""
        self.cgst_rate       = round(self.gst_rate / 2, 2)
        self.sgst_rate       = round(self.gst_rate / 2, 2)
        self.discount_amount = round((self.unit_price - self.billed_price) * self.quantity, 2)
        self.taxable_amount  = round(self.billed_price * self.quantity, 2)
        self.cgst_amount     = round(self.taxable_amount * self.cgst_rate / 100, 2)
        self.sgst_amount     = round(self.taxable_amount * self.sgst_rate / 100, 2)
        self.subtotal        = round(self.taxable_amount + self.cgst_amount + self.sgst_amount, 2)

    def __repr__(self):
        return f"<BillItem {self.product_name} x{self.quantity} @ ₹{self.billed_price}>"


# ─────────────────────────────────────────────
#  PURCHASES (stock arrivals)
# ─────────────────────────────────────────────
class Purchase(Base):
    __tablename__ = "purchases"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    product_id      = Column(Integer, ForeignKey("products.id"), nullable=False)
    product_name    = Column(String(200), nullable=False)   # snapshot

    quantity        = Column(Float, nullable=False)
    cost_price      = Column(Float, nullable=False)         # per unit at time of purchase
    total_cost      = Column(Float, nullable=False)

    supplier_name   = Column(String(150), default="")
    supplier_phone  = Column(String(20), default="")
    invoice_ref     = Column(String(100), default="")       # supplier's invoice number

    purchase_date   = Column(Date, default=datetime.today)
    notes           = Column(Text, default="")
    created_at      = Column(DateTime, default=datetime.now)

    # Relationship
    product         = relationship("Product", back_populates="purchases")

    def __repr__(self):
        return f"<Purchase {self.product_name} x{self.quantity} on {self.purchase_date}>"


# ─────────────────────────────────────────────
#  LOANS (credit sales)
# ─────────────────────────────────────────────
class Loan(Base):
    __tablename__ = "loans"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    bill_id         = Column(Integer, ForeignKey("bills.id"), nullable=False, unique=True)

    customer_name   = Column(String(150), nullable=False)
    customer_phone  = Column(String(20), default="")
    customer_address= Column(Text, default="")

    total_amount    = Column(Float, nullable=False)         # grand_total of the bill
    amount_paid     = Column(Float, default=0.0)            # sum of all repayments
    # balance = total_amount - amount_paid (computed property)

    due_date        = Column(Date, nullable=True)
    is_cleared      = Column(Boolean, default=False)
    notes           = Column(Text, default="")

    created_at      = Column(DateTime, default=datetime.now)
    last_payment_at = Column(DateTime, nullable=True)

    # Relationships
    bill            = relationship("Bill", back_populates="loan")
    payments        = relationship("LoanPayment", back_populates="loan", cascade="all, delete-orphan")

    @property
    def balance(self):
        return round(self.total_amount - self.amount_paid, 2)

    def __repr__(self):
        return f"<Loan {self.customer_name} | ₹{self.balance} remaining>"


# ─────────────────────────────────────────────
#  LOAN PAYMENTS (repayment history)
# ─────────────────────────────────────────────
class LoanPayment(Base):
    __tablename__ = "loan_payments"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    loan_id         = Column(Integer, ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)

    amount          = Column(Float, nullable=False)
    payment_date    = Column(DateTime, default=datetime.now)
    payment_mode    = Column(String(30), default="Cash")    # Cash, UPI, Card
    notes           = Column(Text, default="")

    # Relationship
    loan            = relationship("Loan", back_populates="payments")

    def __repr__(self):
        return f"<LoanPayment ₹{self.amount} on {self.payment_date}>"


# ─────────────────────────────────────────────
#  EXPENSES (non-sale costs)
# ─────────────────────────────────────────────
class Expense(Base):
    __tablename__ = "expenses"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    description     = Column(String(255), nullable=False)
    category        = Column(String(100), default="General")  # Rent, Electricity, etc.
    amount          = Column(Float, nullable=False)
    expense_date    = Column(Date, default=datetime.today)
    notes           = Column(Text, default="")
    created_at      = Column(DateTime, default=datetime.now)

    def __repr__(self):
        return f"<Expense {self.description} ₹{self.amount}>"


# ─────────────────────────────────────────────
#  STOCK LOG (every stock change)
# ─────────────────────────────────────────────
class StockLog(Base):
    __tablename__ = "stock_log"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    product_id      = Column(Integer, ForeignKey("products.id"), nullable=False)
    product_name    = Column(String(200), nullable=False)   # snapshot

    change_qty      = Column(Float, nullable=False)         # +ve = added, -ve = sold/removed
    reason          = Column(String(100), default="")       # SALE, PURCHASE, ADJUSTMENT, RETURN
    reference_id    = Column(Integer, nullable=True)        # bill_id or purchase_id
    stock_before    = Column(Float, default=0.0)
    stock_after     = Column(Float, default=0.0)

    created_at      = Column(DateTime, default=datetime.now)

    # Relationship
    product         = relationship("Product", back_populates="stock_logs")

    def __repr__(self):
        return f"<StockLog {self.product_name} {self.change_qty:+.2f} [{self.reason}]>"


# ─────────────────────────────────────────────
#  SHOP SETTINGS (singleton config)
# ─────────────────────────────────────────────
class ShopSettings(Base):
    __tablename__ = "shop_settings"

    id              = Column(Integer, primary_key=True, default=1)

    # Shop identity
    shop_name       = Column(String(200), default="My Shop")
    owner_name      = Column(String(150), default="")
    address_line1   = Column(String(255), default="")
    address_line2   = Column(String(255), default="")
    city            = Column(String(100), default="")
    state           = Column(String(100), default="Kerala")
    pincode         = Column(String(10), default="")
    phone           = Column(String(20), default="")
    email           = Column(String(150), default="")
    gstin           = Column(String(20), default="")        # GST registration number
    fssai_no        = Column(String(30), default="")        # optional for food shops

    # Bill settings
    invoice_prefix  = Column(String(10), default="INV")
    invoice_counter = Column(Integer, default=1)
    default_gst_rate= Column(Float, default=0.0)
    tax_inclusive   = Column(Boolean, default=False)        # prices include tax?
    currency_symbol = Column(String(5), default="₹")

    # PIN login
    admin_pin       = Column(String(10), default="1234")

    # Backup
    backup_path     = Column(String(500), default="")

    updated_at      = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def next_invoice_no(self):
        no = f"{self.invoice_prefix}-{str(self.invoice_counter).zfill(5)}"
        self.invoice_counter += 1
        return no
