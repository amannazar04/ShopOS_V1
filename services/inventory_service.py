"""
ShopOS — Inventory Service
All product and stock management logic.
"""

from datetime import datetime, date
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from database.models import Product, Purchase, StockLog


# ─────────────────────────────────────────────
#  PRODUCT CRUD
# ─────────────────────────────────────────────

def get_all_products(session: Session, active_only: bool = True) -> List[Product]:
    q = session.query(Product)
    if active_only:
        q = q.filter(Product.is_active == True)
    return q.order_by(Product.name).all()


def search_products(session: Session, query: str) -> List[Product]:
    """Search by name, category, or supplier."""
    q = f"%{query}%"
    return (
        session.query(Product)
        .filter(
            Product.is_active == True,
            (Product.name.ilike(q)) |
            (Product.category.ilike(q)) |
            (Product.supplier_name.ilike(q))
        )
        .order_by(Product.name)
        .all()
    )


def get_product_by_id(session: Session, product_id: int) -> Optional[Product]:
    return session.query(Product).filter_by(id=product_id).first()


def add_product(session: Session, **kwargs) -> Product:
    """
    Create a new product.
    Required kwargs: name, cost_price, sell_price
    Optional: category, unit, gst_rate, hsn_code, stock_qty, min_stock,
              supplier_name, supplier_phone, stock_date, expiry_date, notes
    """
    product = Product(**kwargs)
    session.add(product)
    session.flush()  # get ID without full commit

    # Log initial stock if provided
    if product.stock_qty and product.stock_qty > 0:
        _log_stock(session, product, product.stock_qty,
                   reason="INITIAL", stock_before=0.0)
    return product


def update_product(session: Session, product_id: int, **kwargs) -> Optional[Product]:
    product = get_product_by_id(session, product_id)
    if not product:
        return None
    for key, value in kwargs.items():
        if hasattr(product, key):
            setattr(product, key, value)
    product.updated_at = datetime.now()
    return product


def delete_product(session: Session, product_id: int) -> bool:
    """Soft delete — marks inactive, preserves billing history."""
    product = get_product_by_id(session, product_id)
    if not product:
        return False
    product.is_active = False
    product.updated_at = datetime.now()
    return True


def get_low_stock_products(session: Session) -> List[Product]:
    return (
        session.query(Product)
        .filter(
            Product.is_active == True,
            Product.stock_qty <= Product.min_stock
        )
        .order_by(Product.stock_qty)
        .all()
    )


def get_categories(session: Session) -> List[str]:
    rows = session.query(Product.category).distinct().all()
    return sorted([r[0] for r in rows if r[0]])


# ─────────────────────────────────────────────
#  STOCK MANAGEMENT
# ─────────────────────────────────────────────

def add_stock(session: Session, product_id: int, quantity: float,
              cost_price: float, supplier_name: str = "",
              supplier_phone: str = "", invoice_ref: str = "",
              purchase_date: date = None, notes: str = "") -> Tuple[Product, Purchase]:
    """Add new stock via a purchase record. Updates product cost price."""
    product = get_product_by_id(session, product_id)
    if not product:
        raise ValueError(f"Product ID {product_id} not found")

    stock_before = product.stock_qty

    # Create purchase record
    purchase = Purchase(
        product_id    = product_id,
        product_name  = product.name,
        quantity      = quantity,
        cost_price    = cost_price,
        total_cost    = round(cost_price * quantity, 2),
        supplier_name = supplier_name,
        supplier_phone= supplier_phone,
        invoice_ref   = invoice_ref,
        purchase_date = purchase_date or date.today(),
        notes         = notes,
    )
    session.add(purchase)
    session.flush()

    # Update product
    product.stock_qty   = round(product.stock_qty + quantity, 3)
    product.cost_price  = cost_price        # update to latest purchase cost
    product.stock_date  = purchase_date or date.today()
    if supplier_name:
        product.supplier_name  = supplier_name
    if supplier_phone:
        product.supplier_phone = supplier_phone
    product.updated_at  = datetime.now()

    # Log
    _log_stock(session, product, quantity, reason="PURCHASE",
               reference_id=purchase.id, stock_before=stock_before)

    return product, purchase


def adjust_stock(session: Session, product_id: int, new_qty: float,
                 reason: str = "ADJUSTMENT", notes: str = "") -> Product:
    """Manually set stock quantity (for stock-take corrections)."""
    product = get_product_by_id(session, product_id)
    if not product:
        raise ValueError(f"Product ID {product_id} not found")

    stock_before     = product.stock_qty
    change           = round(new_qty - stock_before, 3)
    product.stock_qty = round(new_qty, 3)
    product.updated_at = datetime.now()

    _log_stock(session, product, change, reason=reason, stock_before=stock_before)
    return product


def deduct_stock_for_sale(session: Session, product: Product,
                          quantity: float, bill_id: int):
    """Called by billing service when a bill is saved."""
    stock_before      = product.stock_qty
    product.stock_qty = round(product.stock_qty - quantity, 3)
    product.updated_at = datetime.now()
    _log_stock(session, product, -quantity, reason="SALE",
               reference_id=bill_id, stock_before=stock_before)


# ─────────────────────────────────────────────
#  STOCK LOG
# ─────────────────────────────────────────────

def _log_stock(session: Session, product: Product, change_qty: float,
               reason: str, reference_id: int = None, stock_before: float = None):
    if stock_before is None:
        stock_before = product.stock_qty - change_qty
    log = StockLog(
        product_id   = product.id,
        product_name = product.name,
        change_qty   = change_qty,
        reason       = reason,
        reference_id = reference_id,
        stock_before = round(stock_before, 3),
        stock_after  = round(stock_before + change_qty, 3),
    )
    session.add(log)


def get_stock_log(session: Session, product_id: int = None,
                  limit: int = 200) -> List[StockLog]:
    q = session.query(StockLog)
    if product_id:
        q = q.filter(StockLog.product_id == product_id)
    return q.order_by(StockLog.created_at.desc()).limit(limit).all()


# ─────────────────────────────────────────────
#  PURCHASES HISTORY
# ─────────────────────────────────────────────

def get_purchases(session: Session, product_id: int = None,
                  limit: int = 100) -> List[Purchase]:
    q = session.query(Purchase)
    if product_id:
        q = q.filter(Purchase.product_id == product_id)
    return q.order_by(Purchase.purchase_date.desc()).limit(limit).all()
