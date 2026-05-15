"""
ShopOS — Billing Service
Handles bill creation, GST computation, price overrides, and loan marking.
"""

from datetime import datetime, date
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from database.models import Bill, BillItem, Loan, LoanPayment, ShopSettings
from database.db import get_settings
from services.inventory_service import deduct_stock_for_sale, get_product_by_id


# ─────────────────────────────────────────────
#  CART ITEM (in-memory, before saving)
# ─────────────────────────────────────────────

class CartItem:
    """Represents one item in the billing cart before saving."""

    def __init__(self, product_id: int, product_name: str, product_unit: str,
                 unit_price: float, billed_price: float, quantity: float,
                 gst_rate: float, hsn_code: str = ""):
        self.product_id   = product_id
        self.product_name = product_name
        self.product_unit = product_unit
        self.unit_price   = unit_price      # catalogue price
        self.billed_price = billed_price    # actual charged price (may be overridden)
        self.quantity     = quantity
        self.gst_rate     = gst_rate
        self.hsn_code     = hsn_code
        self._compute()

    def _compute(self):
        self.cgst_rate       = round(self.gst_rate / 2, 2)
        self.sgst_rate       = round(self.gst_rate / 2, 2)
        self.discount_amount = round((self.unit_price - self.billed_price) * self.quantity, 2)
        self.taxable_amount  = round(self.billed_price * self.quantity, 2)
        self.cgst_amount     = round(self.taxable_amount * self.cgst_rate / 100, 2)
        self.sgst_amount     = round(self.taxable_amount * self.sgst_rate / 100, 2)
        self.subtotal        = round(self.taxable_amount + self.cgst_amount + self.sgst_amount, 2)

    def update_billed_price(self, new_price: float):
        """Call when cashier overrides the price."""
        self.billed_price = new_price
        self._compute()

    def update_quantity(self, new_qty: float):
        self.quantity = new_qty
        self._compute()

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}


# ─────────────────────────────────────────────
#  BILL TOTALS CALCULATOR
# ─────────────────────────────────────────────

def compute_bill_totals(cart_items: List[CartItem],
                         extra_discount: float = 0.0) -> Dict:
    """
    Given a list of CartItems and an optional bill-level discount,
    return a dict of all totals needed for the bill summary.
    """
    subtotal_before_tax = sum(i.taxable_amount for i in cart_items)
    total_discount      = sum(i.discount_amount for i in cart_items)
    total_cgst          = sum(i.cgst_amount for i in cart_items)
    total_sgst          = sum(i.sgst_amount for i in cart_items)
    total_tax           = total_cgst + total_sgst
    grand_total         = round(subtotal_before_tax + total_tax - extra_discount, 2)

    # GST breakdown by rate (for the bill printout)
    gst_breakup = {}
    for item in cart_items:
        rate_key = item.gst_rate
        if rate_key not in gst_breakup:
            gst_breakup[rate_key] = {"taxable": 0.0, "cgst": 0.0, "sgst": 0.0, "total_tax": 0.0}
        gst_breakup[rate_key]["taxable"]   = round(gst_breakup[rate_key]["taxable"] + item.taxable_amount, 2)
        gst_breakup[rate_key]["cgst"]      = round(gst_breakup[rate_key]["cgst"] + item.cgst_amount, 2)
        gst_breakup[rate_key]["sgst"]      = round(gst_breakup[rate_key]["sgst"] + item.sgst_amount, 2)
        gst_breakup[rate_key]["total_tax"] = round(gst_breakup[rate_key]["cgst"] + gst_breakup[rate_key]["sgst"], 2)

    return {
        "subtotal_before_tax": round(subtotal_before_tax, 2),
        "total_discount":      round(total_discount, 2),
        "total_cgst":          round(total_cgst, 2),
        "total_sgst":          round(total_sgst, 2),
        "total_tax":           round(total_tax, 2),
        "extra_discount":      round(extra_discount, 2),
        "grand_total":         max(0.0, grand_total),
        "gst_breakup":         gst_breakup,   # {18.0: {taxable, cgst, sgst}}
    }


# ─────────────────────────────────────────────
#  SAVE BILL
# ─────────────────────────────────────────────

def save_bill(
    session: Session,
    cart_items: List[CartItem],
    customer_name: str = "Walk-in Customer",
    customer_phone: str = "",
    payment_mode: str = "Cash",         # Cash, UPI, Card, Loan
    amount_paid: float = 0.0,
    extra_discount: float = 0.0,
    is_loan: bool = False,
    loan_due_date=None,
    loan_customer_address: str = "",
    notes: str = "",
) -> Tuple[Bill, Optional[Loan]]:
    """
    Save a complete bill to the database.
    - Deducts stock for each item
    - Logs stock changes
    - Creates Loan record if is_loan=True
    Returns (bill, loan_or_None)
    """

    if not cart_items:
        raise ValueError("Cannot save an empty bill.")

    settings: ShopSettings = get_settings(session)
    invoice_no              = settings.next_invoice_no()
    totals                  = compute_bill_totals(cart_items, extra_discount)

    change_given = 0.0
    if not is_loan and payment_mode == "Cash":
        change_given = max(0.0, round(amount_paid - totals["grand_total"], 2))

    # ── Create Bill ────────────────────────────────
    bill = Bill(
        invoice_no          = invoice_no,
        customer_name       = customer_name,
        customer_phone      = customer_phone,
        subtotal_before_tax = totals["subtotal_before_tax"],
        total_discount      = totals["total_discount"],
        total_cgst          = totals["total_cgst"],
        total_sgst          = totals["total_sgst"],
        extra_discount      = totals["extra_discount"],
        grand_total         = totals["grand_total"],
        payment_mode        = "Loan" if is_loan else payment_mode,
        amount_paid         = 0.0 if is_loan else amount_paid,
        change_given        = change_given,
        is_loan             = is_loan,
        loan_paid           = False if is_loan else True,
        notes               = notes,
        bill_date           = datetime.now(),
    )
    session.add(bill)
    session.flush()     # get bill.id

    # ── Create BillItems ──────────────────────────
    for ci in cart_items:
        item = BillItem(
            bill_id         = bill.id,
            product_id      = ci.product_id,
            product_name    = ci.product_name,
            product_unit    = ci.product_unit,
            hsn_code        = ci.hsn_code,
            unit_price      = ci.unit_price,
            billed_price    = ci.billed_price,
            quantity        = ci.quantity,
            gst_rate        = ci.gst_rate,
            cgst_rate       = ci.cgst_rate,
            sgst_rate       = ci.sgst_rate,
            cgst_amount     = ci.cgst_amount,
            sgst_amount     = ci.sgst_amount,
            discount_amount = ci.discount_amount,
            taxable_amount  = ci.taxable_amount,
            subtotal        = ci.subtotal,
        )
        session.add(item)

        # Deduct from stock
        if ci.product_id:
            product = get_product_by_id(session, ci.product_id)
            if product:
                deduct_stock_for_sale(session, product, ci.quantity, bill.id)

    # ── Create Loan record if needed ──────────────
    loan = None
    if is_loan:
        loan = Loan(
            bill_id           = bill.id,
            customer_name     = customer_name,
            customer_phone    = customer_phone,
            customer_address  = loan_customer_address,
            total_amount      = totals["grand_total"],
            amount_paid       = 0.0,
            due_date          = loan_due_date,
            is_cleared        = False,
        )
        session.add(loan)

    session.commit()
    return bill, loan


# ─────────────────────────────────────────────
#  LOAN MANAGEMENT
# ─────────────────────────────────────────────

def record_loan_payment(session: Session, loan_id: int,
                         amount: float, payment_mode: str = "Cash",
                         notes: str = "") -> LoanPayment:
    """Record a repayment against a loan."""
    loan = session.query(Loan).filter_by(id=loan_id).first()
    if not loan:
        raise ValueError(f"Loan ID {loan_id} not found")
    if amount <= 0:
        raise ValueError("Payment amount must be positive")
    if amount > loan.balance:
        raise ValueError(f"Amount ₹{amount} exceeds outstanding balance ₹{loan.balance}")

    payment = LoanPayment(
        loan_id      = loan_id,
        amount       = amount,
        payment_mode = payment_mode,
        notes        = notes,
    )
    session.add(payment)

    loan.amount_paid    = round(loan.amount_paid + amount, 2)
    loan.last_payment_at = datetime.now()
    if loan.balance <= 0.0:
        loan.is_cleared  = True
        loan.bill.loan_paid = True

    session.commit()
    return payment


def get_outstanding_loans(session: Session) -> List[Loan]:
    return (
        session.query(Loan)
        .filter(Loan.is_cleared == False)
        .order_by(Loan.created_at.desc())
        .all()
    )


def get_all_loans(session: Session, cleared: bool = None) -> List[Loan]:
    q = session.query(Loan)
    if cleared is not None:
        q = q.filter(Loan.is_cleared == cleared)
    return q.order_by(Loan.created_at.desc()).all()


# ─────────────────────────────────────────────
#  BILL HISTORY / QUERIES
# ─────────────────────────────────────────────

def get_bill_by_id(session: Session, bill_id: int) -> Optional[Bill]:
    return session.query(Bill).filter_by(id=bill_id).first()


def get_bill_by_invoice(session: Session, invoice_no: str) -> Optional[Bill]:
    return session.query(Bill).filter_by(invoice_no=invoice_no).first()


def get_bills(session: Session, date_from: date = None,
              date_to: date = None, is_loan: bool = None,
              search: str = None, limit: int = 200) -> List[Bill]:
    from sqlalchemy import and_, cast, Date as SADate
    q = session.query(Bill)
    if date_from:
        q = q.filter(cast(Bill.bill_date, SADate) >= date_from)
    if date_to:
        q = q.filter(cast(Bill.bill_date, SADate) <= date_to)
    if is_loan is not None:
        q = q.filter(Bill.is_loan == is_loan)
    if search:
        like = f"%{search}%"
        q = q.filter(
            Bill.customer_name.ilike(like) |
            Bill.invoice_no.ilike(like) |
            Bill.customer_phone.ilike(like)
        )
    return q.order_by(Bill.bill_date.desc()).limit(limit).all()


def get_today_summary(session: Session) -> Dict:
    from sqlalchemy import func, cast, Date as SADate
    today = date.today()
    bills = session.query(Bill).filter(
        cast(Bill.bill_date, SADate) == today
    ).all()

    total_sales  = sum(b.grand_total for b in bills if not b.is_loan)
    loan_sales   = sum(b.grand_total for b in bills if b.is_loan)
    total_cgst   = sum(b.total_cgst for b in bills)
    total_sgst   = sum(b.total_sgst for b in bills)
    bill_count   = len(bills)
    loan_count   = sum(1 for b in bills if b.is_loan)

    return {
        "date":        today,
        "bill_count":  bill_count,
        "total_sales": round(total_sales, 2),
        "loan_sales":  round(loan_sales, 2),
        "total_cgst":  round(total_cgst, 2),
        "total_sgst":  round(total_sgst, 2),
        "total_tax":   round(total_cgst + total_sgst, 2),
        "loan_count":  loan_count,
    }
