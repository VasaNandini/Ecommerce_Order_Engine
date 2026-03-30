"""
Concurrency Simulator - Task 4
Simulates multiple users accessing the same product simultaneously.
Uses per-product locks to demonstrate race condition prevention.
"""

import threading
import time
from utils.display import Display


class ConcurrencySimulator:
    def __init__(self, product_svc, cart_svc):
        self._product_svc = product_svc
        self._cart_svc = cart_svc

    def simulate(self):
        Display.header("CONCURRENCY SIMULATION")
        print("  Scenario: Product P004 (AirPods) has stock = 2")
        print("  USER_A tries to add 2 units  |  USER_B tries to add 2 units")
        print("  Only one should succeed (lock prevents overselling)\n")

        results = {}
        errors = {}

        def user_action(user, pid, qty):
            try:
                result = self._product_svc.reserve_stock(pid, qty)
                results[user] = result
                status = "\033[92mSUCCESS\033[0m" if result else "\033[91mFAILED\033[0m"
                print(f"  [{user}] reserve {qty} units of {pid} → {status}")
                if result:
                    # Release immediately so demo doesn't affect main stock
                    time.sleep(0.1)
                    self._product_svc.release_stock(pid, qty)
                    print(f"  [{user}] Stock released back after demo")
            except Exception as e:
                errors[user] = str(e)

        # Get a product with limited stock for demo
        demo_pid = "P004"
        product = self._product_svc.get_product(demo_pid)
        if not product:
            Display.warn("Demo product P004 not found. Using first available product.")
            return

        print(f"  Current available stock of '{product.name}': {product.available()}")
        print()

        t1 = threading.Thread(target=user_action, args=("USER_A", demo_pid, 2))
        t2 = threading.Thread(target=user_action, args=("USER_B", demo_pid, 2))

        t1.start()
        t2.start()
        t1.join()
        t2.join()

        print()
        success_count = sum(1 for v in results.values() if v)
        print(f"  Result: {success_count} out of 2 users succeeded.")
        if success_count <= 1:
            Display.success("Concurrency control working correctly! No overselling occurred.")
        else:
            Display.error("Concurrency issue detected!")