# AGENTS.md — Good Daze

## Project

- **What this is:** Custom Django e-commerce website for Good Daze, a Filipino streetwear brand replacing Facebook/TikTok DM-based sales with self-service online ordering.
- **Who it is for:** Filipino streetwear customers (18–35) on mobile, plus the non-technical store owner who manages products/orders via Django Admin.

## Commands

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt

# Run local dev server
python manage.py runserver

# Apply database migrations
python manage.py migrate

# Run tests
python manage.py test

# Django deployment check (run before every deploy)
python manage.py check --deploy

# Create a database backup (run daily on production)
pg_dump -U [user] -h [host] -d [dbname] > backup_$(date +%Y%m%d).sql

# Collect static files (required for production)
python manage.py collectstatic --noinput
```

## Read first — when relevant

- Product scope and acceptance criteria: `docs/PRD-GoodDaze-MVP.md`
- Architecture, schema, and integration choices: `docs/TechDesign-GoodDaze-MVP.md`
- Non-obvious product constraints: `agent_docs/project_brief.md`
- Stack-specific setup and commands: `agent_docs/tech_stack.md`
- Testing approach and user flows to verify: `agent_docs/testing.md`

## Gotchas

**Money math — use DecimalField, never float.**
All peso prices, totals, shipping fees, and line totals must use `DecimalField` with `max_digits=10, decimal_places=2`. Floating-point arithmetic silently corrupts money values.

**Atomic checkout — always `select_for_update()` inside `transaction.atomic()`.**
Stock deduction in `orders/services.py::process_checkout()` uses `select_for_update()` to lock variant rows. Never deduct stock outside this block. Two concurrent checkouts for the last item must not both succeed.

**Price snapshots are sacred — never trust browser-submitted totals.**
`OrderItem` stores `unit_price_snapshot` at the moment of purchase. A product's current price must never change a historical order total. All prices and totals are recalculated server-side at checkout; browser-submitted prices are ignored entirely.

**Order references are unguessable by design.**
`Order.reference_number` is generated as `GD-<8 random hex chars>` (e.g., `GD-A3F2B91C`). The order status lookup view verifies both `reference_number` AND `customer_phone`. Never expose sequential integer PKs as the public order identifier.

**Payment status ≠ order status — they are independent fields.**
`payment_status` (`unpaid`, `awaiting_verification`, `paid`, `failed`) tracks money. `order_status` (`pending`, `confirmed`, `processing`, `shipped`, `completed`, `cancelled`) tracks fulfillment. A COD order is `confirmed` but `unpaid` until delivery. Never conflate them.

**Payment screenshots are not proof.**
The admin must verify GCash/bank transfers against actual transaction history in the provider account before marking `payment_status = 'paid'`. The site stores the screenshot reference only; it never auto-confirms payment.

**Product images are stored on our own server — which needs a persistent volume in production.**
There is no third-party image service (Cloudinary was removed by the owner's decision). Uploads are resized to WebP and written under `MEDIA_ROOT`. Hosts like Railway wipe the app folder on every redeploy, so in production attach a persistent volume (e.g. mounted at `/data`) and set `MEDIA_ROOT=/data/media`. `manage.py check --deploy` raises `gooddaze.W002` while `MEDIA_ROOT` is still inside the app folder. Back up the media folder together with the database (`scripts/backup_db.sh` does both).

**`DEBUG = False` in production — enforce before every deploy.**
Run `python manage.py check --deploy` and resolve all warnings. `SECRET_KEY`, `DATABASE_URL`, and `MEDIA_ROOT` must come from environment variables via `python-decouple`, never hardcoded.

**Free-tier PostgreSQL has no guaranteed persistence.**
The Render free-tier database expires after 30 days. Railway's free plan has a $1/month resource credit ceiling. Take and verify off-host database backups before taking real orders. Never represent a free-tier deployment as production-grade without confirming current provider limits.

**Django Admin is the client's only interface — keep it simple.**
The store owner is non-technical. Use human-readable labels, `TabularInline` for variants under products, and clear filter/search options on the order list. Never grant the client superuser access. Restrict staff permissions to the minimum needed.

**No GET requests for state changes.**
Order cancellation, payment status updates, stock changes, and order status transitions must use POST/form submissions with CSRF tokens. Never use a GET request for these actions.

**Session cart — validate stock server-side at checkout, not only in the cart view.**
A "disabled Add to Cart button" is not a stock-control mechanism. Re-validate stock on the server when the checkout form is submitted.

## Protected areas

Keep `SECRET_KEY`, `DATABASE_URL`, and any future API keys out of Git. Use `.env` (via `python-decouple`) and add `.env` to `.gitignore`.

Within authorized scope, continue through local implementation, affected tests, and fixes without repeated approval. Changes to Django Admin permissions, database migrations, or production environment variables are distinct from applying them to a live system. Before a production deploy, database migration on live data, or any destructive data operation, confirm the action and target are covered by the user's authorization.

No tests are considered isolated until their database transactions are explicitly rolled back or the test runner confirms it (Django's `TestCase` wraps each test in a transaction by default — rely on that, not on manual teardown).

## AI features

Not applicable — no customer-facing AI features exist in this product. AI is used only for development assistance. Never send real customer data, order records, or production credentials to any AI coding tool prompt.

## Done means

Complete the requested behavior, run `python manage.py test` and `python manage.py check --deploy`, and fix failures caused by the change. For checkout, stock, and payment features, exercise the relevant user flow manually in the browser. Report the outcome, actual checks performed, and any known limitations. Update `MEMORY.md` after significant progress.
