"""
Audit Logging Service - Task 16
Maintains immutable, timestamped logs of all system events.
"""

from datetime import datetime
from utils.display import Display


class AuditService:
    def __init__(self):
        self._logs = []  # Immutable append-only list

    def log(self, actor: str, message: str):
        """Append a new log entry. Logs are immutable once written."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{timestamp}] {actor} → {message}"
        self._logs.append(entry)

    def view_logs(self):
        Display.header("AUDIT LOGS (Immutable)")
        if not self._logs:
            Display.warn("No logs yet.")
            return
        for i, log in enumerate(self._logs, 1):
            color = "\033[90m" if i % 2 == 0 else "\033[37m"
            print(f"  {color}{log}\033[0m")
        print(f"\n  Total entries: {len(self._logs)}")