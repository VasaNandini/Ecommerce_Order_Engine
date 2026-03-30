"""
Event Service - Task 14
Event-driven simulation with ordered queue.
Events execute in order; failure stops subsequent events.
"""

import time
from utils.display import Display
from services.audit_service import AuditService


class Event:
    ORDER_CREATED = "ORDER_CREATED"
    PAYMENT_SUCCESS = "PAYMENT_SUCCESS"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    INVENTORY_UPDATED = "INVENTORY_UPDATED"
    ORDER_CANCELLED = "ORDER_CANCELLED"
    ORDER_SHIPPED = "ORDER_SHIPPED"
    ORDER_DELIVERED = "ORDER_DELIVERED"
    STOCK_RESERVED = "STOCK_RESERVED"
    STOCK_RELEASED = "STOCK_RELEASED"
    REFUND_PROCESSED = "REFUND_PROCESSED"


class EventService:
    def __init__(self, audit_svc: AuditService):
        self._audit = audit_svc
        self._event_log = []

    def emit(self, event_type: str, payload: dict, stop_on_failure: bool = True) -> bool:
        """
        Emit an event. Logs it and shows real-time feedback.
        Returns False if the event represents a failure and stop_on_failure=True.
        """
        timestamp = time.strftime("%H:%M:%S")
        entry = {
            "type": event_type,
            "payload": payload,
            "time": timestamp,
        }
        self._event_log.append(entry)

        # Determine color based on event type
        is_failure = "FAILED" in event_type or "CANCELLED" in event_type
        color = "\033[91m" if is_failure else "\033[92m"
        icon = "✗" if is_failure else "✓"

        print(f"  {color}[EVENT {timestamp}] {icon} {event_type}\033[0m  → {payload.get('detail', '')}")
        self._audit.log("EVENT_BUS", f"{event_type} | {payload}")

        if is_failure and stop_on_failure:
            return False
        return True

    def get_event_log(self):
        return self._event_log