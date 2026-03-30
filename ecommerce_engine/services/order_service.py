"""
Order Service - Tasks 5, 7, 8, 11, 12, 13, 19
Order placement engine with atomic transactions, state machine,
rollback system, cancellation, and returns.
"""

import uuid
import time
from datetime import datetime
from utils.display import Display
from services.audit_service import AuditService
from services.event_service import Event, EventService


# ─── Task 8: Order State Machine ──────────────────────────────────────────────

class OrderStatus:
    CREATED = "CREATED"
    PENDING_PAYMENT = "PENDING_PAYMENT"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


# Valid state transitions (Task 8)
VALID_TRANSITIONS = {
    OrderStatus.CREATED:         [OrderStatus.PENDING_PAYMENT, OrderStatus.CANCELLED],
    OrderStatus.PENDING_PAYMENT: [OrderStatus.PAID, OrderStatus.FAILED],
    OrderStatus.PAID:            [OrderStatus.SHIPPED, OrderStatus.CANCELLED],
    OrderStatus.SHIPPED:         [OrderStatus.DELIVERED],
    OrderStatus.DELIVERED:       [],
    OrderStatus.FAILED:          [],
    OrderStatus.CANCELLED:       [],
}


class OrderItem:
    def __init__(self, pid, name, price, qty):
        self.pid = pid
        self.name = name
        self.price = price
        self.qty = qty
        self.returned_qty = 0


class Order:
    def __init__(self, user, items, subtotal, discount, coupon_discount, total, coupon):
        self.order_id = "ORD-" + uuid.uuid4().hex[:8].upper()
        self.user = user
        self.items = items  # list of OrderItem
        self.subtotal = subtotal
        self.discount = discount
        self.coupon_discount = coupon_discount
        self.total = total
        self.coupon = coupon
        self.status = OrderStatus.CREATED
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.updated_at = self.created_at
        self.idempotency_key: str = None  # Task 19


class OrderService:
    def __init__(self, product_svc, cart_svc, payment_svc, event_svc: EventService, audit_svc: AuditService):
        self._product_svc = product_svc
        self._cart_svc = cart_svc
        self._payment_svc = payment_svc
        self._event_svc = event_svc
        self._audit = audit_svc
        self._orders: dict[str, Order] = {}
        self._idempotency_keys: set = set()  # Task 19

    # ─── Task 8: State Transition ─────────────────────────────────────────────

    def _transition(self, order: Order, new_status: str) -> bool:
        if new_status not in VALID_TRANSITIONS.get(order.status, []):
            Display.error(
                f"Invalid state transition: {order.status} → {new_status}"
            )
            return False
        order.status = new_status
        order.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return True

    # ─── Task 5 & 7: Place Order (Atomic + Rollback) ─────────────────────────

    def place_order(self, user: str):
        """
        Atomic order placement:
        1. Validate cart
        2. Calculate total
        3. Lock stock (commit reservations)
        4. Create order
        5. Process payment
        6. On failure → rollback (Task 7)
        """
        Display.header(f"PLACING ORDER — {user}")

        # Task 19: Idempotency check
        idem_key = f"{user}_{int(time.time() // 10)}"  # Same key within 10-sec window
        if idem_key in self._idempotency_keys:
            Display.error("Duplicate order detected (idempotency check). Order not placed again.")
            self._audit.log(user, "Duplicate order blocked by idempotency check")
            return

        cart = self._cart_svc.get_cart(user)
        if not cart.items:
            Display.error("Cart is empty. Add products before placing order.")
            return

        # Step 1: Validate cart
        print("  Step 1: Validating cart...")
        for pid, item in cart.items.items():
            p = self._product_svc.get_product(pid)
            if not p:
                Display.error(f"Product '{pid}' no longer exists. Order aborted.")
                return

        # Step 2: Calculate total
        print("  Step 2: Calculating total with discounts...")
        subtotal, discount, coupon_disc, total, breakdown = self._cart_svc.calculate_total(user)
        print(f"          Subtotal: ₹{subtotal:,.2f} | Discount: -₹{discount:,.2f} | Coupon: -₹{coupon_disc:,.2f} | Total: ₹{total:,.2f}")

        # Step 3: Commit stock (already reserved, just formalize)
        print("  Step 3: Locking stock...")
        order_items = []
        for pid, item in cart.items.items():
            self._product_svc.commit_stock(pid, item.qty)
            order_items.append(OrderItem(pid, item.name, item.price, item.qty))

        self._event_svc.emit(Event.STOCK_RESERVED, {"detail": f"Stock locked for {user}"})

        # Step 4: Create order
        print("  Step 4: Creating order record...")
        order = Order(user, order_items, subtotal, discount, coupon_disc, total, cart.coupon)
        self._orders[order.order_id] = order
        self._transition(order, OrderStatus.PENDING_PAYMENT)
        self._event_svc.emit(Event.ORDER_CREATED, {"detail": f"{order.order_id} created for {user}"})
        self._audit.log(user, f"Order {order.order_id} created, total ₹{total:.2f}")

        # Step 5: Payment
        print("  Step 5: Processing payment...")
        success = self._payment_svc.process_payment(order.order_id, total, user)

        if success:
            # ── Payment Success Path ──
            self._transition(order, OrderStatus.PAID)
            self._event_svc.emit(Event.PAYMENT_SUCCESS, {"detail": f"₹{total:.2f} received for {order.order_id}"})
            self._event_svc.emit(Event.INVENTORY_UPDATED, {"detail": f"Stock committed for {order.order_id}"})
            self._cart_svc.clear_cart(user)
            self._idempotency_keys.add(idem_key)  # Mark key as used

            # Simulate shipping
            self._transition(order, OrderStatus.SHIPPED)
            self._event_svc.emit(Event.ORDER_SHIPPED, {"detail": f"{order.order_id} dispatched"})
            self._transition(order, OrderStatus.DELIVERED)
            self._event_svc.emit(Event.ORDER_DELIVERED, {"detail": f"{order.order_id} delivered"})

            self._audit.log(user, f"Order {order.order_id} completed successfully ₹{total:.2f}")
            Display.success(f"\n  ✅ ORDER {order.order_id} PLACED SUCCESSFULLY! Total: ₹{total:,.2f}")

        else:
            # ── Task 7: Rollback ──
            print("\n  ⏪ ROLLING BACK TRANSACTION...")
            self._event_svc.emit(Event.PAYMENT_FAILED, {"detail": f"Payment failed for {order.order_id}"})

            # Restore stock
            for item in order_items:
                self._product_svc.restore_stock(item.pid, item.qty)
            self._event_svc.emit(Event.STOCK_RELEASED, {"detail": f"Stock restored for {user}"})

            # Cancel order
            order.status = OrderStatus.FAILED
            order.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            self._audit.log(user, f"Order {order.order_id} FAILED — rollback complete, stock restored")
            Display.error(f"\n  ❌ ORDER FAILED. All changes rolled back. Stock restored.")

    # ─── Task 11: View / Search Orders ───────────────────────────────────────

    def view_orders(self, filter_status: str = None):
        Display.header(f"ORDERS{' — ' + filter_status if filter_status else ''}")
        orders = list(self._orders.values())
        if filter_status:
            orders = [o for o in orders if o.status == filter_status]
        if not orders:
            Display.warn("No orders found.")
            return

        for o in orders:
            status_color = {
                OrderStatus.DELIVERED: "\033[92m",
                OrderStatus.FAILED: "\033[91m",
                OrderStatus.CANCELLED: "\033[93m",
                OrderStatus.PAID: "\033[96m",
                OrderStatus.SHIPPED: "\033[94m",
            }.get(o.status, "\033[37m")
            print(
                f"\n  \033[1m{o.order_id}\033[0m | {o.user} | "
                f"{status_color}{o.status}\033[0m | ₹{o.total:,.2f} | {o.created_at}"
            )
            for item in o.items:
                ret = f" (returned {item.returned_qty})" if item.returned_qty > 0 else ""
                print(f"    • {item.name} x{item.qty} @ ₹{item.price:,.2f}{ret}")

    def search_order(self, order_id: str):
        o = self._orders.get(order_id)
        if not o:
            Display.error(f"Order '{order_id}' not found.")
            return
        Display.header(f"ORDER DETAILS — {order_id}")
        print(f"  User: {o.user}")
        print(f"  Status: {o.status}")
        print(f"  Created: {o.created_at}")
        print(f"  Subtotal: ₹{o.subtotal:,.2f}")
        print(f"  Discount: -₹{o.discount:,.2f}")
        print(f"  Coupon Discount: -₹{o.coupon_discount:,.2f}")
        print(f"  Total Paid: ₹{o.total:,.2f}")
        print("  Items:")
        for item in o.items:
            print(f"    • {item.name} x{item.qty} @ ₹{item.price:,.2f}")

    # ─── Task 12: Cancel Order ────────────────────────────────────────────────

    def cancel_order(self, order_id: str, user: str):
        o = self._orders.get(order_id)
        if not o:
            Display.error(f"Order '{order_id}' not found.")
            return
        if o.status == OrderStatus.CANCELLED:
            Display.error("Order is already cancelled.")
            return
        if not self._transition(o, OrderStatus.CANCELLED):
            return
        # Restore stock
        for item in o.items:
            self._product_svc.restore_stock(item.pid, item.qty - item.returned_qty)
        self._event_svc.emit(Event.ORDER_CANCELLED, {"detail": f"{order_id} cancelled by {user}"})
        self._event_svc.emit(Event.STOCK_RELEASED, {"detail": f"Stock restored from {order_id}"})
        self._audit.log(user, f"Order {order_id} cancelled, stock restored")
        Display.success(f"Order {order_id} cancelled and stock restored.")

    # ─── Task 13: Return & Refund ────────────────────────────────────────────

    def return_product(self, order_id: str, pid: str, qty: int, user: str):
        o = self._orders.get(order_id)
        if not o:
            Display.error(f"Order '{order_id}' not found.")
            return
        if o.status not in [OrderStatus.DELIVERED, OrderStatus.PAID]:
            Display.error(f"Cannot return from an order with status '{o.status}'.")
            return

        item = next((i for i in o.items if i.pid == pid), None)
        if not item:
            Display.error(f"Product '{pid}' not in order '{order_id}'.")
            return

        returnable = item.qty - item.returned_qty
        if qty > returnable:
            Display.error(f"Can only return up to {returnable} units of '{item.name}'.")
            return

        # Partial return
        item.returned_qty += qty
        refund = item.price * qty
        o.total -= refund

        self._product_svc.restore_stock(pid, qty)
        self._event_svc.emit(Event.REFUND_PROCESSED, {"detail": f"Refund ₹{refund:.2f} for {order_id}"})
        self._audit.log(user, f"Returned {item.name} x{qty} from {order_id}, refund ₹{refund:.2f}")
        Display.success(f"Returned {item.name} x{qty}. Refund of ₹{refund:,.2f} processed.")