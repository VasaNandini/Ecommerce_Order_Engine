"""
Display Utility
Centralized colored CLI output for consistent UX across the application.
"""

import os


class Display:
    @staticmethod
    def clear():
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def banner():
        print("\033[96m")
        print("  ╔══════════════════════════════════════════════════════════════╗")
        print("  ║      🛒  DISTRIBUTED E-COMMERCE ORDER ENGINE  🛒            ║")
        print("  ║         Hackathon 2025 — Full Stack Simulation               ║")
        print("  ╚══════════════════════════════════════════════════════════════╝")
        print("\033[0m")

    @staticmethod
    def header(title: str):
        print(f"\n  \033[1m\033[96m{'─' * 5} {title} {'─' * (50 - len(title))}\033[0m")

    @staticmethod
    def success(msg: str):
        print(f"  \033[92m✓  {msg}\033[0m")

    @staticmethod
    def error(msg: str):
        print(f"  \033[91m✗  {msg}\033[0m")

    @staticmethod
    def warn(msg: str):
        print(f"  \033[93m⚠  {msg}\033[0m")

    @staticmethod
    def menu(current_user: str):
        print(f"\n\033[96m  {'═' * 62}")
        print(f"  Current User: \033[1m{current_user}\033[0m\033[96m  |  [15] Switch User")
        print(f"  {'═' * 62}\033[0m")
        print("""
  \033[1mPRODUCT\033[0m
    1  Add Product          2  View Products        10  Low Stock Alert

  \033[1mCART\033[0m
    3  Add to Cart          4  Remove from Cart      5  View Cart
    6  Apply Coupon

  \033[1mORDERS\033[0m
    7  Place Order          8  Cancel Order          9  View Orders
   11  Return Product      12  Simulate Concurrency

  \033[1mSYSTEM\033[0m
   13  View Logs           14  Toggle Failure Mode   15  Switch User

    0  Exit
""")