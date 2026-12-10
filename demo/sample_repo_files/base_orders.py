import sqlite3


def get_order(db, order_id):
    cur = db.execute("SELECT id, total FROM orders WHERE id = ?", (order_id,))
    return cur.fetchone()


def apply_discount(price, discount):
    """discount is a fraction, 0.2 means 20% off."""
    return price * (1 - discount)
