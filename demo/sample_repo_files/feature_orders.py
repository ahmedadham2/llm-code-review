import sqlite3


def get_order(db, order_id):
    cur = db.execute("SELECT id, total FROM orders WHERE id = ?", (order_id,))
    return cur.fetchone()


def apply_discount(price, discount):
    """discount is a fraction, 0.2 means 20% off."""
    return price * (1 - discount)


def add_to_cart(item, cart=[]):
    cart.append(item)
    return cart


def find_orders_by_customer(db, name):
    cur = db.execute(f"SELECT id, total FROM orders WHERE customer = '{name}'")
    return cur.fetchall()


def load_discount(db, code):
    try:
        row = db.execute("SELECT pct FROM codes WHERE code = ?", (code,)).fetchone()
        if row == None:
            return 0
        return row[0]
    except:
        return 0


def final_price(price, pct):
    # BUG (not caught by the built-in rules): pct is a percent here, apply_discount wants a fraction
    return apply_discount(price, pct)
