"""
Product Service - Tasks 1 & 10
Manages products, inventory, stock reservations, and low-stock alerts.
"""

import threading
from utils.display import Display


class Product:
    def __init__(self, pid: str, name: str, price: float, stock: int):
        self.pid = pid
        self.name = name
        self.price = price
        self.stock = stock          # Available stock
        self.reserved = 0           # Stock reserved by carts (Task 3)
        self.lock = threading.Lock()  # Per-product lock (Task 4)

    def available(self):
        return self.stock - self.reserved

    def __repr__(self):
        return f"Product({self.pid}, {self.name}, ₹{self.price}, stock={self.stock}, reserved={self.reserved})"


class ProductService:
    LOW_STOCK_THRESHOLD = 3

    def __init__(self):
        self._products: dict[str, Product] = {}
        self._global_lock = threading.Lock()

    # ─── Task 1: Add Product ───────────────────────────────────────────────────

    def add_product(self, pid: str, name: str, price: float, stock: int) -> bool:
        """Public add with validation and display feedback."""
        if not pid or not name:
            Display.error("Product ID and name cannot be empty.")
            return False
        if price < 0:
            Display.error("Price cannot be negative.")
            return False
        if stock < 0:
            Display.error("Stock cannot be negative.")
            return False
        with self._global_lock:
            if pid in self._products:
                Display.error(f"Product ID '{pid}' already exists. Duplicate IDs not allowed.")
                return False
            self._products[pid] = Product(pid, name, price, stock)
        Display.success(f"Product '{name}' (ID: {pid}) added with stock {stock} @ ₹{price:,.2f}")
        return True

    def _add_product_silent(self, pid, name, price, stock):
        """Internal seeder - no duplicate check display."""
        if pid not in self._products:
            self._products[pid] = Product(pid, name, price, stock)

    def get_product(self, pid: str):
        return self._products.get(pid)

    def update_stock(self, pid: str, delta: int) -> bool:
        """Adjust stock by delta (positive = add, negative = remove)."""
        p = self._products.get(pid)
        if not p:
            return False
        with p.lock:
            new_stock = p.stock + delta
            if new_stock < 0:
                Display.error(f"Stock cannot go negative for {p.name}.")
                return False
            p.stock = new_stock
        return True

    # ─── Task 3: Reserve / Release Stock ──────────────────────────────────────

    def reserve_stock(self, pid: str, qty: int) -> bool:
        """Reserve stock when added to cart. Prevents overselling."""
        p = self._products.get(pid)
        if not p:
            Display.error(f"Product '{pid}' not found.")
            return False
        with p.lock:
            if p.available() < qty:
                Display.error(
                    f"Insufficient stock for '{p.name}'. "
                    f"Available: {p.available()}, Requested: {qty}"
                )
                return False
            p.reserved += qty
        return True

    def release_stock(self, pid: str, qty: int):
        """Release reserved stock (on cart remove or order cancel)."""
        p = self._products.get(pid)
        if p:
            with p.lock:
                p.reserved = max(0, p.reserved - qty)

    def commit_stock(self, pid: str, qty: int):
        """Commit reserved stock to actual sale (deduct from stock)."""
        p = self._products.get(pid)
        if p:
            with p.lock:
                p.reserved = max(0, p.reserved - qty)
                p.stock = max(0, p.stock - qty)

    def restore_stock(self, pid: str, qty: int):
        """Restore stock after failed payment / cancellation / return."""
        p = self._products.get(pid)
        if p:
            with p.lock:
                p.stock += qty

    # ─── Task 2: View Products ────────────────────────────────────────────────

    def view_all_products(self):
        Display.header("PRODUCT CATALOG")
        if not self._products:
            Display.warn("No products available.")
            return
        print(f"  {'ID':<8} {'Name':<35} {'Price':>12} {'Stock':>6} {'Reserved':>9} {'Available':>10}")
        print("  " + "─" * 83)
        for p in self._products.values():
            avail_color = "\033[91m" if p.available() == 0 else (
                "\033[93m" if p.available() <= self.LOW_STOCK_THRESHOLD else "\033[92m"
            )
            tag = " ⚠ LOW" if 0 < p.available() <= self.LOW_STOCK_THRESHOLD else (
                " ✗ OUT" if p.available() == 0 else ""
            )
            print(
                f"  \033[96m{p.pid:<8}\033[0m {p.name:<35} \033[93m₹{p.price:>10,.2f}\033[0m "
                f"{p.stock:>6} {p.reserved:>9} "
                f"{avail_color}{p.available():>10}{tag}\033[0m"
            )

    # ─── Task 10: Low Stock Alert ─────────────────────────────────────────────

    def low_stock_alert(self):
        Display.header("LOW STOCK ALERT")
        low = [p for p in self._products.values() if p.available() <= self.LOW_STOCK_THRESHOLD]
        if not low:
            Display.success("All products have healthy stock levels.")
            return
        print(f"  {'ID':<8} {'Name':<35} {'Available':>10} Status")
        print("  " + "─" * 62)
        for p in low:
            status = "\033[91m✗ OUT OF STOCK\033[0m" if p.available() == 0 else "\033[93m⚠ LOW STOCK\033[0m"
            print(f"  \033[96m{p.pid:<8}\033[0m {p.name:<35} {p.available():>10}  {status}")