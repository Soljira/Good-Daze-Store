# Review Checklist — Good Daze

Do not mark work complete until the relevant checks pass.

## Basic Checks

- [ ] Diff is focused on the requested task — no unrelated files rewritten.
- [ ] No secrets, API keys, database credentials, or customer data were committed or exposed.
- [ ] Protected actions (production migrations, deployment, destructive data ops) were authorized by the user before execution.
- [ ] `python manage.py test` passes — all tests green.
- [ ] `python manage.py check --deploy` passes — no unresolved warnings.
- [ ] UI changes checked in a real mobile browser (simulate 360px–428px viewport).

## Django-Specific Checks

- [ ] All money values use `DecimalField` — no `float` used anywhere for prices, totals, or fees.
- [ ] All state-changing actions (order creation, status updates, stock changes) use POST with CSRF token — no GET used for mutations.
- [ ] New migrations were generated and reviewed (`python manage.py makemigrations` then inspect the file).
- [ ] New migrations are backward-safe (no dropping columns with live data without a plan).
- [ ] `DEBUG` is not hardcoded — uses `python-decouple` from `.env`.
- [ ] No secrets hardcoded in settings — `SECRET_KEY`, `DATABASE_URL`, `MEDIA_ROOT` come from environment.
- [ ] `.env` is in `.gitignore` — not committed.

## Checkout & Inventory Checks

- [ ] Stock deduction happens inside `transaction.atomic()` with `select_for_update()`.
- [ ] Server recalculates all prices and totals — browser-submitted prices are ignored.
- [ ] Refreshing the checkout page does not create a duplicate order.
- [ ] Adding more to cart than available stock is rejected server-side (not just in the UI).
- [ ] Out-of-stock variants show as unavailable and cannot be added to cart.
- [ ] Cancelled orders restore stock exactly once — no double-restore.

## Payment & Order Checks

- [ ] COD orders start with `payment_status = 'unpaid'`.
- [ ] GCash/bank transfer orders start with `payment_status = 'awaiting_verification'`, not `'paid'`.
- [ ] `payment_status` and `order_status` are updated independently.
- [ ] Order reference uses the `GD-<hex>` format — not a sequential integer.
- [ ] Order status lookup requires both `reference_number` AND `customer_phone` — not reference alone.
- [ ] No credit card numbers, CVV, wallet passwords, or PINs are stored anywhere.

## Security Checks

- [ ] `ALLOWED_HOSTS` is set correctly for the deployment environment.
- [ ] `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, and `SECURE_SSL_REDIRECT` are `True` in production settings.
- [ ] Admin login is accessible only to authorized staff — no public superuser creation.
- [ ] Staff permissions are restricted to minimum needed (not full superuser access for the client).
- [ ] Login, checkout, and order lookup endpoints have reasonable abuse protection considered (rate limiting or similar).
- [ ] User-uploaded images validated for type, size and real image content; resized to WebP; stored under `MEDIA_ROOT` on a persistent volume in production.

## Admin Usability Checks (before client handover)

- [ ] Variant editing is inline under each product — no need to navigate to a separate screen.
- [ ] Order list shows: reference number, date, customer name, total, payment status, fulfillment method, order status.
- [ ] Order list can be filtered by: status, payment status, fulfillment method.
- [ ] Order search works by: reference number, customer name, phone number.
- [ ] "Mark as Paid" and "Mark as Shipped" actions are explicit buttons — no bulk-action accidents.
- [ ] Human-readable field labels throughout — not internal field names.

## Pre-Launch Checks (before taking real orders)

- [ ] `python manage.py check --deploy` — all warnings resolved.
- [ ] HTTPS is active and HTTP redirects to HTTPS.
- [ ] Product images persist after a simulated redeployment (volume mounted, `MEDIA_ROOT` points at it, `check --deploy` shows no `gooddaze.W002`).
- [ ] Off-host database backup taken and restore tested.
- [ ] 3–5 test orders placed end-to-end: add to cart → checkout → payment instruction → admin verification → status update.
- [ ] Mobile checkout tested on a real device on a 4G or throttled connection.
- [ ] All static pages (FAQ, Shipping & Returns, About, Contact, Privacy) contain real content — no placeholder text.
- [ ] One-page client admin operating guide created with screenshots.

## Final Evidence to Report

The final response after completing any significant task should include:

- Files changed (list)
- Commands run and their output
- Test results (`python manage.py test` output)
- Browser/device check result
- Any known remaining risks or open decisions
