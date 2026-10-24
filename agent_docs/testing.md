# Testing — Good Daze

## Required Before Completion

- [ ] `python manage.py test` — all tests pass.
- [ ] `python manage.py check --deploy` — no unresolved warnings (pre-launch).
- [ ] User-visible changes verified in a browser with mobile viewport (360px–428px).
- [ ] No tests were skipped or weakened without explicit user approval.
- [ ] Evidence (test output, browser check result) reported in the final response.

## Commands

- **All tests:** `python manage.py test`
- **Single app:** `python manage.py test catalog` (replace with `cart`, `orders`, `storefront`)
- **Single test case:** `python manage.py test orders.tests.CheckoutAtomicityTest`
- **Typecheck:** Not applicable — use Django system checks: `python manage.py check`
- **Deployment check:** `python manage.py check --deploy`
- **Lint:** `flake8 .` (if installed)
- **Format:** `black .` (if installed)
- **Build:** Not applicable — Django serves directly; `python manage.py collectstatic --noinput` for static assets
- **Browser/device check:** Manual — Chrome DevTools → mobile simulation → 360px width → test the relevant user flow end-to-end

## What To Test

| Change type | Minimum check |
|-------------|---------------|
| Django model change | `makemigrations`, `migrate`, then run affected model tests |
| Pure business logic (e.g., price calculation) | Unit test with `TestCase` |
| View / form logic | Integration test using Django `TestClient` |
| Checkout flow | Atomic checkout test + browser walkthrough |
| Admin customization | Manual admin login and walkthrough |
| Stock deduction | Concurrent checkout test (see critical tests below) |
| Payment status change | Manual admin action test + view that prevents auto-payment |
| Deployment settings | `python manage.py check --deploy` |

## Critical Test Scenarios

These must pass before taking any real orders:

### 1. Checkout: cannot order more than available stock
```
- Set variant stock_quantity = 2
- Add 3 units to cart
- Submit checkout
- Expected: checkout rejected with a user-friendly error; stock unchanged; no order created
```

### 2. Concurrent checkout: last item cannot be oversold
```
- Set variant stock_quantity = 1
- Simulate two near-simultaneous checkout submissions for the same variant (quantity 1 each)
- Expected: exactly one order created; one checkout fails gracefully; stock_quantity ends at 0
- Implementation: use Django TestCase with threading or two sequential select_for_update() calls
```

### 3. Duplicate order prevention: page refresh doesn't create two orders
```
- Submit checkout form successfully
- Reload the confirmation page (or re-submit via back button)
- Expected: only one order in the database; no duplicate stock deduction
```

### 4. Price snapshot integrity: changing product price doesn't change historical orders
```
- Create an order with variant price ₱500
- Update the variant's price to ₱600
- Query the order's OrderItem
- Expected: unit_price_snapshot remains ₱500
```

### 5. Stock restoration on cancellation: exactly once
```
- Create an order (stock deducted)
- Cancel the order via admin
- Expected: stock_quantity restored by exactly the ordered quantity
- Cancel again (or attempt double-cancel)
- Expected: stock_quantity does NOT change a second time
```

### 6. Payment status independence: screenshot doesn't auto-confirm payment
```
- Create a GCash order → should start as payment_status='awaiting_verification'
- Confirm only an admin action can change it to payment_status='paid'
- Expected: no view or form available to customers sets payment_status='paid' directly
```

### 7. COD orders start unpaid
```
- Create an order with payment_method='cod'
- Expected: payment_status='unpaid' until admin marks collected
```

### 8. Order status lookup: requires reference + phone
```
- Look up an order with correct reference_number + wrong phone → no result
- Look up with wrong reference_number + correct phone → no result
- Look up with correct reference_number + correct phone → order details shown
```

### 9. Out-of-stock variant: cannot be added to cart
```
- Set variant stock_quantity = 0
- Attempt to add to cart via POST
- Expected: rejected server-side; cart unchanged
```

### 10. Server-side price validation: browser-submitted price ignored
```
- Modify checkout POST request to submit a manipulated total (e.g., ₱1 instead of ₱500)
- Expected: order total calculated server-side; manipulated total ignored
```

## Manual Browser Verification Flow (Pre-Launch)

Run this full flow on a real mobile device or Chrome DevTools at 360px:

1. Land on homepage → products visible and readable
2. Navigate to a category → product grid loads
3. Open a product detail page → see photos, sizes, price, stock status
4. Select a size → add to cart → cart count updates
5. View cart → correct item, size, price, quantity shown
6. Proceed to checkout → fill all fields → select GCash → place order
7. See order confirmation page with `GD-XXXXXXXX` reference number and GCash instructions
8. Open order status lookup → enter reference + phone → see order details
9. Log into Django Admin → see the order → change payment status → add tracking number
10. Reload order status lookup → tracking number now visible

## AI Checks

Not applicable — no AI features in the product.
