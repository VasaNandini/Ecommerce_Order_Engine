"""
Cart Service - Tasks 2, 3, 9, 15
Multi-user cart management with real-time stock reservation,
coupon/discount engine, and reservation expiry.
"""

import threading
import time
from utils.display import Display
from services.audit_service import AuditService


VALID_COUPONS = {
    "SAVE10": ("percent", 10),
    "FLAT200": ("flat", 200),
}

RESERVATION_EXPIRY_SECONDS = 300  # Task 15: 5-minute expiry


class CartItem:
    def __init__(self, pid: str, name: str, price: float, qty: int):
        self.pid = pid
        self.name = name
        self.price = price
        self.qty = qty
        self.reserved_at = time.time()  # Task 15: expiry tracking


class Cart:
    def __init__(self, user: str):
        self.user = user
        self.items: dict[str, CartItem] = {}
        self.coupon: str = None
        self.coupon_type: str = None
        self.coupon_value: float = 0
        self.lock = threading.Lock()
        self.idempotency_token: str = None  # Task 19


class CartService:
    def __init__(self, product_svc, audit_svc: AuditService):
        self._carts: dict[str, Cart] = {}
        self._product_svc = product_svc
        self._audit = audit_svc
        # Task 15: background thread for expiry
        self._expiry_thread = threading.Thread(target=self._expiry_checker, daemon=True)
        self._expiry_thread.start()

    def _get_or_create_cart(self, user: str) -> Cart:
        if user not in self._carts:
            self._carts[user] = Cart(user)
        return self._carts[user]

    # ─── Task 2 & 3: Add to Cart + Reserve Stock ──────────────────────────────

    def add_to_cart(self, user: str, pid: str, qty: int) -> bool:
        if qty <= 0:
            Display.error("Quantity must be positive.")
            return False
        product = self._product_svc.get_product(pid)
        if not product:
            Display.error(f"Product '{pid}' not found.")
            return False
        if product.available() == 0:
            Display.error(f"'{product.name}' is out of stock!")
            return False

        cart = self._get_or_create_cart(user)
        with cart.lock:
            existing_qty = cart.items[pid].qty if pid in cart.items else 0
            additional = qty

            # Task 3: Reserve stock
            if not self._product_svc.reserve_stock(pid, additional):
                return False

            if pid in cart.items:
                cart.items[pid].qty += additional
                cart.items[pid].reserved_at = time.time()
            else:
                cart.items[pid] = CartItem(pid, product.name, product.price, additional)

        self._audit.log(user, f"Added {product.name} x{qty} to cart")
        Display.success(f"Added {product.name} x{qty} to cart. (Reserved from inventory)")
        return True

    # ─── Task 2: Remove from Cart ─────────────────────────────────────────────

    def remove_from_cart(self, user: str, pid: str) -> bool:
        cart = self._get_or_create_cart(user)
        with cart.lock:
            if pid not in cart.items:
                Display.error(f"Product '{pid}' not in cart.")
                return False
            item = cart.items.pop(pid)
            self._product_svc.release_stock(pid, item.qty)

        self._audit.log(user, f"Removed {item.name} x{item.qty} from cart")
        Display.success(f"Removed '{item.name}' from cart. Stock restored.")
        return True

    def update_quantity(self, user: str, pid: str, new_qty: int) -> bool:
        cart = self._get_or_create_cart(user)
        with cart.lock:
            if pid not in cart.items:
                Display.error("Item not in cart.")
                return False
            old_qty = cart.items[pid].qty
            diff = new_qty - old_qty
            if diff > 0:
                if not self._product_svc.reserve_stock(pid, diff):
                    return False
            elif diff < 0:
                self._product_svc.release_stock(pid, abs(diff))
            cart.items[pid].qty = new_qty
        return True

    # ─── Task 9: Discounts & Coupons ──────────────────────────────────────────

    def apply_coupon(self, user: str, code: str):
        cart = self._get_or_create_cart(user)
        if code not in VALID_COUPONS:
            Display.error(f"Invalid coupon code '{code}'.")
            return
        if cart.coupon:
            Display.error(f"Coupon '{cart.coupon}' already applied. Only one coupon allowed.")
            return
        cart.coupon = code
        cart.coupon_type, cart.coupon_value = VALID_COUPONS[code]
        self._audit.log(user, f"Applied coupon {code}")
        Display.success(f"Coupon '{code}' applied successfully!")

    def calculate_total(self, user: str) -> tuple:
        """Returns (subtotal, discount, coupon_discount, final_total, breakdown)."""
        cart = self._get_or_create_cart(user)
        subtotal = 0.0
        discount = 0.0
        breakdown = []

        for item in cart.items.values():
            item_total = item.price * item.qty
            item_discount = 0.0

            # Task 9: Quantity > 3 same product → extra 5%
            if item.qty > 3:
                item_discount += item_total * 0.05

            subtotal += item_total
            discount += item_discount
            breakdown.append((item.name, item.qty, item.price, item_total, item_discount))

        after_qty_discount = subtotal - discount

        # Task 9: Total > ₹1000 → 10% discount
        bulk_discount = 0.0
        if after_qty_discount > 1000:
            bulk_discount = after_qty_discount * 0.10

        after_bulk = after_qty_discount - bulk_discount
        discount += bulk_discount

        # Coupon
        coupon_discount = 0.0
        if cart.coupon:
            if cart.coupon_type == "percent":
                coupon_discount = after_bulk * (cart.coupon_value / 100)
            elif cart.coupon_type == "flat":
                coupon_discount = min(cart.coupon_value, after_bulk)

        final_total = after_bulk - coupon_discount
        return subtotal, discount, coupon_discount, final_total, breakdown

    # ─── Task 5: View Cart ────────────────────────────────────────────────────

    def view_cart(self, user: str):
        cart = self._get_or_create_cart(user)
        Display.header(f"CART — {user}")
        if not cart.items:
            Display.warn("Cart is empty.")
            return

        print(f"  {'Product':<35} {'Price':>10} {'Qty':>5} {'Subtotal':>12}")
        print("  " + "─" * 67)
        for item in cart.items.values():
            print(f"  {item.name:<35} ₹{item.price:>9,.2f} {item.qty:>5} ₹{item.price * item.qty:>10,.2f}")

        subtotal, discount, coupon_disc, total, _ = self.calculate_total(user)
        print("  " + "─" * 67)
        print(f"  {'Subtotal':>53} ₹{subtotal:>10,.2f}")
        if discount > 0:
            print(f"  {'Discounts':>53} \033[92m-₹{discount:>9,.2f}\033[0m")
        if coupon_disc > 0:
            label = f"Coupon ({cart.coupon})"
            print(f"  {label:>53} \033[92m-₹{coupon_disc:>9,.2f}\033[0m")
        print(f"  \033[1m{'TOTAL':>53} ₹{total:>10,.2f}\033[0m")
        if cart.coupon:
            print(f"\n  Coupon Applied: \033[93m{cart.coupon}\033[0m")

    def get_cart(self, user: str) -> Cart:
        return self._get_or_create_cart(user)

    def clear_cart(self, user: str):
        """Clear cart AFTER committing stock (order placed successfully)."""
        cart = self._get_or_create_cart(user)
        with cart.lock:
            cart.items.clear()
            cart.coupon = None
            cart.coupon_type = None
            cart.coupon_value = 0

    def release_all_reservations(self, user: str):
        """Release all reserved stock (on order failure)."""
        cart = self._get_or_create_cart(user)
        with cart.lock:
            for pid, item in cart.items.items():
                self._product_svc.release_stock(pid, item.qty)

    # ─── Task 15: Reservation Expiry ─────────────────────────────────────────

    def _expiry_checker(self):
        """Background thread: release expired reservations every 30 seconds."""
        while True:
            time.sleep(30)
            now = time.time()
            for user, cart in self._carts.items():
                with cart.lock:
                    expired = [
                        pid for pid, item in cart.items.items()
                        if (now - item.reserved_at) > RESERVATION_EXPIRY_SECONDS
                    ]
                    for pid in expired:
                        item = cart.items.pop(pid)
                        self._product_svc.release_stock(pid, item.qty)
                        self._audit.log(
                            "SYSTEM",
                            f"Reservation expired: {item.name} x{item.qty} for {user} released"
                        )