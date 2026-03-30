"""
Fraud Detection Service - Task 17
Detects suspicious order patterns:
- 3+ orders in 1 minute → flag user
- High-value orders → suspicious
"""

import time
from utils.display import Display
from services.audit_service import AuditService


HIGH_VALUE_THRESHOLD = 100000  # ₹1,00,000
ORDER_RATE_LIMIT = 3           # 3 orders per minute


class FraudService:
    def __init__(self, audit_svc: AuditService):
        self._audit = audit_svc
        self._order_timestamps: dict[str, list] = {}  # user → [timestamps]
        self._flagged_users: set = set()

    def record_order(self, user: str, amount: float):
        """Called after successful order placement."""
        now = time.time()
        if user not in self._order_timestamps:
            self._order_timestamps[user] = []
        self._order_timestamps[user].append((now, amount))

        # Check high-value
        if amount > HIGH_VALUE_THRESHOLD:
            Display.warn(f"⚠️  HIGH-VALUE ORDER ALERT: {user} placed order worth ₹{amount:,.2f}")
            self._audit.log("FRAUD_SYSTEM", f"High-value order alert: {user} ₹{amount:.2f}")

    def check_fraud(self, user: str) -> bool:
        """Returns True if user should be blocked (fraudulent activity)."""
        if user in self._flagged_users:
            return True

        now = time.time()
        window = 60  # 1 minute
        timestamps = self._order_timestamps.get(user, [])

        # Only keep timestamps within the window
        recent = [ts for ts, _ in timestamps if now - ts <= window]

        if len(recent) >= ORDER_RATE_LIMIT:
            self._flagged_users.add(user)
            self._audit.log("FRAUD_SYSTEM", f"User {user} FLAGGED: {len(recent)} orders in 60 seconds")
            Display.warn(f"⚠️  FRAUD DETECTED: {user} has placed {len(recent)} orders in the last minute.")
            return True

        return False