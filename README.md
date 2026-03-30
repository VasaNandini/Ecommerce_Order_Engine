# 🛒 Distributed E-Commerce Order Engine

>  A robust, scalable backend engine simulating real-world e-commerce systems like Amazon, Flipkart, and Meesho.

---

## 📋 Project Overview

This is a **menu-driven CLI application** that simulates the complex backend systems powering modern e-commerce platforms. It handles product management, multi-user carts, concurrent inventory access, order lifecycle management, payment simulation, fraud detection, and event-driven workflows — all in a clean Python microservice-style architecture.

---

## ✅ Features Implemented (All 20 Tasks)

| Task | Feature | Status |
|------|---------|--------|
| 1 | Product Management (add, update, view) | ✅ |
| 2 | Multi-User Cart System | ✅ |
| 3 | Real-Time Stock Reservation | ✅ |
| 4 | Concurrency Simulation with Locks | ✅ |
| 5 | Atomic Order Placement Engine | ✅ |
| 6 | Payment Simulation (success/random failure) | ✅ |
| 7 | Transaction Rollback System | ✅ |
| 8 | Order State Machine | ✅ |
| 9 | Discount & Coupon Engine | ✅ |
| 10 | Inventory Alert System | ✅ |
| 11 | Order Management (view, search, filter) | ✅ |
| 12 | Order Cancellation Engine | ✅ |
| 13 | Return & Refund System (partial) | ✅ |
| 14 | Event-Driven System | ✅ |
| 15 | Inventory Reservation Expiry | ✅ |
| 16 | Audit Logging System (immutable) | ✅ |
| 17 | Fraud Detection System | ✅ |
| 18 | Failure Injection System | ✅ |
| 19 | Idempotency Handling | ✅ |
| 20 | Microservice Simulation (modular) | ✅ |

---

## 🏗️ Design Approach

### Architecture — Microservice Simulation (Task 20)

The application is divided into independent, loosely-coupled services:

```
ecommerce_engine/
├── main.py                    # CLI entry point & orchestration
├── services/
│   ├── product_service.py     # Product & inventory management
│   ├── cart_service.py        # Multi-user cart + reservations
│   ├── order_service.py       # Order lifecycle & state machine
│   ├── payment_service.py     # Payment processing simulation
│   ├── event_service.py       # Event-driven queue
│   ├── audit_service.py       # Immutable audit logs
│   └── fraud_service.py       # Fraud detection
└── utils/
    ├── concurrency.py         # Concurrency simulation
    └── display.py             # CLI display helpers
```

### Key Design Decisions

**1. Per-Product Locking (Task 4)**
Each `Product` object has its own `threading.Lock()`. When multiple users try to reserve the same product simultaneously, only one succeeds — preventing overselling without a global lock bottleneck.

**2. Two-Phase Stock Management (Task 3 & 5)**
- `reserve_stock()` — called when item added to cart (holds stock, prevents overselling)
- `commit_stock()` — called on successful order (deducts from actual inventory)
- `release_stock()` — called on cart removal, order failure, or expiry

**3. Atomic Transactions with Rollback (Task 7)**
Order placement follows a strict sequence. If payment fails, the system automatically:
- Restores all reserved stock
- Marks order as FAILED
- Emits rollback events
- Logs every step in the audit trail

**4. Order State Machine (Task 8)**
```
CREATED → PENDING_PAYMENT → PAID → SHIPPED → DELIVERED
                         ↘ FAILED
CREATED/PAID → CANCELLED
```
Invalid transitions are blocked at the code level. No order can jump states illegally.

**5. Event-Driven Architecture (Task 14)**
Every significant action emits a typed event to the `EventService`. Events are ordered, logged, and displayed in real-time. A failure event halts the pipeline.

---

## 📐 Assumptions

1. **Single-session persistence**: Data is in-memory; restarting clears all data. 8 demo products are pre-loaded on startup.
2. **Payment failure rate**: Set to 25% by default to demonstrate rollback behavior.
3. **Reservation expiry**: 5 minutes (300 seconds). The background thread checks every 30 seconds.
4. **Fraud threshold**: 3+ orders in 60 seconds flags a user.
5. **High-value threshold**: Orders above ₹1,00,000 trigger a warning.
6. **Idempotency window**: Duplicate orders within a 10-second window are blocked.
7. **Coupon limit**: Only one coupon per cart; `SAVE10` (10% off) and `FLAT200` (₹200 flat off).
8. **Discount stacking**: Quantity discount (5% for qty > 3) + bulk discount (10% for total > ₹1000) stack, but coupon applies last on the final amount.

---

## 🚀 How to Run

### Requirements
- Python 3.8+
- No external dependencies — uses only the standard library

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YourName/YourName_Ecommerce_Order_Engine_Hackathon.git

# 2. Navigate into the project
cd YourName_Ecommerce_Order_Engine_Hackathon

# 3. Run the application
python main.py
```

### Demo Walkthrough

```
1. View Products       → See 8 pre-loaded products
2. Add to Cart         → e.g., P001 qty 2
3. Apply Coupon        → SAVE10 or FLAT200
4. View Cart           → See totals with discounts
5. Place Order         → Atomic transaction (may randomly fail to demo rollback)
6. View Orders         → See order history
7. Simulate Concurrency→ Race condition demo with threading
8. Toggle Failure Mode → Force all payments to fail
9. View Logs           → Immutable audit trail
10. Low Stock Alert    → Highlight products below threshold
```

---

## 🧪 Sample CLI Interaction

```
  ─── PLACING ORDER — USER_1 ────────────────────────────────────
  Step 1: Validating cart...
  Step 2: Calculating total with discounts...
          Subtotal: ₹1,79,998.00 | Discount: -₹18,000.00 | Coupon: -₹16,200.00 | Total: ₹1,45,798.00
  Step 3: Locking stock...
  [EVENT 14:32:01] ✓ STOCK_RESERVED  → Stock locked for USER_1
  Step 4: Creating order record...
  [EVENT 14:32:01] ✓ ORDER_CREATED  → ORD-A3F2B1C4 created for USER_1
  Step 5: Processing payment...
  💳 Processing payment of ₹1,45,798.00...
  ✓  Payment of ₹1,45,798.00 SUCCESS ✓
  [EVENT 14:32:01] ✓ PAYMENT_SUCCESS  → ₹1,45,798.00 received for ORD-A3F2B1C4
  ✅ ORDER ORD-A3F2B1C4 PLACED SUCCESSFULLY! Total: ₹1,45,798.00
```

---

## 👨‍💻 Author

**Vasa Nandini** 
Hackathon 2025 — Distributed E-Commerce Order Engine Challenge
