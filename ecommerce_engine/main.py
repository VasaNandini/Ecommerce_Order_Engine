"""
Distributed E-Commerce Order Engine
A robust, scalable backend engine simulating real-world e-commerce systems.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.product_service import ProductService
from services.cart_service import CartService
from services.order_service import OrderService
from services.payment_service import PaymentService
from services.event_service import EventService
from services.audit_service import AuditService
from services.fraud_service import FraudService
from utils.concurrency import ConcurrencySimulator
from utils.display import Display
import threading
import time


def main():
    # Initialize services
    product_svc = ProductService()
    audit_svc = AuditService()
    event_svc = EventService(audit_svc)
    payment_svc = PaymentService(audit_svc)
    cart_svc = CartService(product_svc, audit_svc)
    order_svc = OrderService(product_svc, cart_svc, payment_svc, event_svc, audit_svc)
    fraud_svc = FraudService(audit_svc)
    concurrency_sim = ConcurrencySimulator(product_svc, cart_svc)

    # Seed demo data
    _seed_demo_data(product_svc, audit_svc)

    current_user = "USER_1"

    Display.banner()

    while True:
        Display.menu(current_user)
        choice = input("\n➤  Enter choice: ").strip()

        if choice == "1":
            _add_product(product_svc, audit_svc)

        elif choice == "2":
            product_svc.view_all_products()

        elif choice == "3":
            _add_to_cart(cart_svc, current_user)

        elif choice == "4":
            _remove_from_cart(cart_svc, current_user)

        elif choice == "5":
            cart_svc.view_cart(current_user)

        elif choice == "6":
            _apply_coupon(cart_svc, current_user)

        elif choice == "7":
            _place_order(order_svc, fraud_svc, current_user)

        elif choice == "8":
            _cancel_order(order_svc, current_user)

        elif choice == "9":
            _view_orders(order_svc)

        elif choice == "10":
            product_svc.low_stock_alert()

        elif choice == "11":
            _return_product(order_svc, current_user)

        elif choice == "12":
            concurrency_sim.simulate()

        elif choice == "13":
            audit_svc.view_logs()

        elif choice == "14":
            payment_svc.toggle_failure_mode()

        elif choice == "15":
            _switch_user(current_user)
            users = ["USER_1", "USER_2", "USER_3"]
            idx = users.index(current_user)
            current_user = users[(idx + 1) % len(users)]
            Display.success(f"Switched to {current_user}")

        elif choice == "0":
            Display.success("Goodbye! 👋")
            break

        else:
            Display.error("Invalid choice. Please try again.")

        input("\n  Press Enter to continue...")


def _seed_demo_data(product_svc, audit_svc):
    """Pre-load demo products."""
    demo_products = [
        ("P001", "iPhone 15 Pro", 89999, 10),
        ("P002", "Samsung Galaxy S24", 74999, 5),
        ("P003", "Sony WH-1000XM5 Headphones", 24999, 15),
        ("P004", "Apple AirPods Pro", 19999, 2),
        ("P005", "Logitech MX Master 3", 7999, 8),
        ("P006", "Mechanical Keyboard", 4999, 20),
        ("P007", "4K Monitor 27inch", 34999, 3),
        ("P008", "USB-C Hub 7-in-1", 1999, 1),
    ]
    for pid, name, price, stock in demo_products:
        product_svc._add_product_silent(pid, name, price, stock)
    audit_svc.log("SYSTEM", "Demo data seeded with 8 products")


def _add_product(product_svc, audit_svc):
    print("\n  ╔══ ADD NEW PRODUCT ══╗")
    pid = input("  Product ID: ").strip().upper()
    name = input("  Product Name: ").strip()
    try:
        price = float(input("  Price (₹): ").strip())
        stock = int(input("  Initial Stock: ").strip())
        product_svc.add_product(pid, name, price, stock)
    except ValueError:
        Display.error("Invalid price or stock value.")


def _add_to_cart(cart_svc, user):
    print(f"\n  ╔══ ADD TO CART ({user}) ══╗")
    pid = input("  Product ID: ").strip().upper()
    try:
        qty = int(input("  Quantity: ").strip())
        cart_svc.add_to_cart(user, pid, qty)
    except ValueError:
        Display.error("Invalid quantity.")


def _remove_from_cart(cart_svc, user):
    print(f"\n  ╔══ REMOVE FROM CART ({user}) ══╗")
    pid = input("  Product ID: ").strip().upper()
    cart_svc.remove_from_cart(user, pid)


def _apply_coupon(cart_svc, user):
    print(f"\n  ╔══ APPLY COUPON ({user}) ══╗")
    print("  Available: SAVE10 | FLAT200")
    code = input("  Coupon Code: ").strip().upper()
    cart_svc.apply_coupon(user, code)


def _place_order(order_svc, fraud_svc, user):
    print(f"\n  ╔══ PLACE ORDER ({user}) ══╗")
    if fraud_svc.check_fraud(user):
        Display.error("⚠️  FRAUD ALERT: Too many orders in short time. Order blocked.")
        return
    order_svc.place_order(user)


def _cancel_order(order_svc, user):
    print(f"\n  ╔══ CANCEL ORDER ══╗")
    oid = input("  Order ID: ").strip().upper()
    order_svc.cancel_order(oid, user)


def _view_orders(order_svc):
    print("\n  Filter: [1] All  [2] Completed  [3] Cancelled  [4] Failed  [5] Search by ID")
    f = input("  Choice: ").strip()
    if f == "1":
        order_svc.view_orders()
    elif f == "2":
        order_svc.view_orders(filter_status="DELIVERED")
    elif f == "3":
        order_svc.view_orders(filter_status="CANCELLED")
    elif f == "4":
        order_svc.view_orders(filter_status="FAILED")
    elif f == "5":
        oid = input("  Order ID: ").strip().upper()
        order_svc.search_order(oid)


def _return_product(order_svc, user):
    print(f"\n  ╔══ RETURN PRODUCT ══╗")
    oid = input("  Order ID: ").strip().upper()
    pid = input("  Product ID to return: ").strip().upper()
    try:
        qty = int(input("  Quantity to return: ").strip())
        order_svc.return_product(oid, pid, qty, user)
    except ValueError:
        Display.error("Invalid quantity.")


def _switch_user(current_user):
    pass


if __name__ == "__main__":
    main()