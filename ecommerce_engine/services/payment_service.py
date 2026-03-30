"""
Payment Service - Tasks 6 & 18
Simulates payment processing with random failures, failure injection mode,
and recovery mechanisms.
"""

import random
from utils.display import Display
from services.audit_service import AuditService


class PaymentService:
    FAILURE_RATE = 0.25  # 25% chance of random failure

    def __init__(self, audit_svc: AuditService):
        self._audit = audit_svc
        self._failure_mode = False  # Task 18: injectable failure

    def toggle_failure_mode(self):
        """Task 18: Toggle forced failure injection."""
        self._failure_mode = not self._failure_mode
        status = "\033[91mON (all payments will FAIL)\033[0m" if self._failure_mode else "\033[92mOFF (normal operation)\033[0m"
        Display.header("FAILURE INJECTION MODE")
        print(f"  Failure Mode: {status}")
        self._audit.log("ADMIN", f"Failure injection mode set to {self._failure_mode}")

    def process_payment(self, order_id: str, amount: float, user: str) -> bool:
        """
        Simulate payment processing.
        Task 6: Random failures. Task 18: Injected failures.
        Returns True on success, False on failure.
        """
        print(f"\n  💳 Processing payment of ₹{amount:,.2f} for {order_id}...")

        # Task 18: Forced failure
        if self._failure_mode:
            Display.error("PAYMENT FAILED — Failure injection mode active.")
            self._audit.log(user, f"Payment FAILED (injected) for {order_id} amount ₹{amount:.2f}")
            return False

        # Task 6: Random failure simulation
        if random.random() < self.FAILURE_RATE:
            Display.error("PAYMENT FAILED — Simulated random payment gateway error.")
            self._audit.log(user, f"Payment FAILED (random) for {order_id} amount ₹{amount:.2f}")
            return False

        Display.success(f"Payment of ₹{amount:,.2f} SUCCESS ✓")
        self._audit.log(user, f"Payment SUCCESS for {order_id} amount ₹{amount:.2f}")
        return True