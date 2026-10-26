# Memory

Update this after major decisions, completed phases, or bugs that future agents need to know about. Keep it short. This shared project handoff is separate from a coding tool's private automatic memory.

## Current State

- Current task: MVP feature-complete — all P0 features implemented, P1 nice-to-haves (SEO, sitemap, low-stock admin) added
- Current phase: Phase 1 MVP — ready for production deployment and client testing
- Next step: Deploy to hosting, load real product data, run 3–5 end-to-end test orders with client
- Blocked by: None (all 179 tests pass; `manage.py check --deploy` clean for production with proper env vars)

## Decisions

- 2026-10-24 Custom Django modular monolith chosen over django-oscar/Saleor — avoids framework overhead for a 2–4 week MVP
- 2026-10-24 Django templates + vanilla JS frontend — no React/Vue; avoids build pipeline complexity for solo developer
- 2026-10-24 Cloudinary free tier for product image hosting — host filesystems are ephemeral on free-tier providers
- 2026-10-25 **Cloudinary removed (owner's decision)** — photos are stored on the server's own disk under `MEDIA_ROOT`, resized to WebP (max 1600px). Production MUST mount a persistent volume and set `MEDIA_ROOT` (e.g. Railway Volume at /data → `MEDIA_ROOT=/data/media`); `check --deploy` warns `gooddaze.W002` otherwise. Back up media with the DB.
- 2026-10-24 Manual payment verification (COD, GCash, bank transfer) for Phase 1 — PayMongo integration deferred to Phase 2 after merchant account approval
- 2026-10-24 `select_for_update()` inside `transaction.atomic()` for stock deduction — prevents overselling under concurrent checkouts
- 2026-10-24 Order references: `GD-<8 random hex>` format — unguessable, human-readable
- 2026-10-24 Django Admin (built-in) with customization — no third-party admin theme until core workflows are working
- 2026-10-25 Buyer accounts added (email-based login, UserProfile with saved address) — guest checkout still works for non-registered buyers
- 2026-10-25 Upgraded from Django 4.2 to 5.2 LTS — required for Python 3.14 compatibility (template context `__copy__` bug in 4.2)
- 2026-10-25 Store owner account: standard Django Admin staff user via `createsuperuser` — no separate admin portal
- 2026-10-25 WhiteNoise for production static file serving — no reverse proxy needed for free-tier hosting
- 2026-10-25 dj-database-url for DATABASE_URL parsing — SQLite for dev, PostgreSQL via env var for production
- 2026-10-24 AI coding tool: Antigravity (Gemini-based agent IDE)
- 2026-10-26 `Product.variant_label` (default `Size`) renames the option buttons on the product page — the Perfume category sets it to `Scent`. Blank falls back to `Size`.
- 2026-10-26 `Category.image` (migration `catalog 0007`) powers a "Shop by Category" tile grid on the home page. Uploaded/edited in `/manage/categories/` via `CategoryForm`; the home chips were replaced by this grid (product_list keeps its chips). Placeholder tiles were generated and attached; the owner replaces them with real photos in the staff panel.

## AI / Tooling Decisions

- 2026-10-24 AI scope: development assistance only — no customer-facing AI features
- 2026-10-24 Never paste real customer data, order records, or production credentials into AI tool prompts

## Known Issues / Gotchas

- **All admin tasks live on the site under /manage/** (orders workflow, products, categories, customers, team). No page links to Django admin; /admin/ still exists for the developer. Order buttons are explicit per-order POSTs defined in `staffpanel/order_actions.py` (no bulk actions).
- Team page + staff-account toggling is **superuser-only**; customers page uses `orders.view_order`/`change_order`. Never give the Store Staff group `auth.*` permissions (admin privilege escalation).
- **Blank slugs:** `Product`/`Category.save()` generate a slug when empty (`catalog/slugs.py`); migration `catalog 0004` repaired legacy rows. Don't reintroduce `slug=''`.
- `python manage.py create_test_buyer` makes/reset a demo customer (buyer@example.com / testbuyer123) — DEBUG only. Matches by email first so no duplicate emails.

- **Roles:** staff (`is_staff`, incl. superusers) can NOT shop — `accounts.roles.buyers_only` guards cart/checkout/My Account (redirects to /manage/) and `process_checkout` raises for staff. Buyers can't enter /manage/ (403).
- **/manage/ (`staffpanel` app)** = in-site product management (dashboard, product list, add/edit product + variants + photos in one form). Orders stay in Django admin. Permission-gated via `staff_required(perms)`.
- Photo uploads: `ProcessedImageField` (`staffpanel/forms.py`) → `catalog.images.process_product_image` validates (extension, 5 MB, real image via Pillow, 50 MP cap), applies EXIF rotation, downsizes to 1600px, saves WebP with a random name. Old files are deleted on commit when a photo is replaced/removed (signals at bottom of `catalog/models.py`, now also covers `Category.image`). Tests use a temp `MEDIA_ROOT`. Category photo files live under `media/categories/%Y/%m/`.
- `cart/tests.py` has its own ROOT_URLCONF: any new namespace linked from base.html (now `staffpanel`) must be added there.
- `python manage.py create_store_owner` makes a staff (non-superuser) account in the Store Staff group.

- **Sign Out is a POST form in the nav** (Django 5 LogoutView rejects GET). Staff/admin sessions end on browser close (`accounts/signals.py`); buyers stay logged in. Admin and storefront share one session cookie by design.
- **Checkout is idempotent via `Order.checkout_token`** (hidden form field). Never remove it from `checkout.html`.
- **Store Staff group** (`accounts/staff_group.py`) is rebuilt after every `migrate`; give the client Staff + this group, never Superuser.
- Order confirmation email is sent via `transaction.on_commit`; failures are logged, never raised. Tests need `captureOnCommitCallbacks(execute=True)`.
- `manage.py check --deploy` now warns (`gooddaze.W001`) while placeholder GCash/bank/contact values are still configured.
- Low-stock threshold: `LOW_STOCK_THRESHOLD` env var (default 3).

- **Cancel restores stock via `Order.save()` only** — never restore stock manually in admin actions/views (an earlier admin action did both and double-restored). Covered by `CancelRestoresStockOnceTests`.
- Shipping fee and GCash/bank details now come from settings/env (`SHIPPING_FEE_COURIER`, `GCASH_NUMBER`, `GCASH_ACCOUNT_NAME`, `BANK_NAME`, `BANK_ACCOUNT_NUMBER`, `BANK_ACCOUNT_NAME`) — set real values before launch.
- Order-status lookup is throttled per IP (`ORDER_LOOKUP_MAX_ATTEMPTS` / `ORDER_LOOKUP_WINDOW_SECONDS`); uses the default cache (per-process LocMem unless a shared cache is configured).

- **Cart tests use `@override_settings(ROOT_URLCONF='cart.tests')`** — any new URL namespace added to `base.html` must also be added to the `urlpatterns` list at the top of `cart/tests.py` or cart view tests will fail with `NoReverseMatch`.
- Empty slug bug: On fresh DB with migration defaults, some products/categories may have `slug=''`. Views filter `.exclude(slug='')` to prevent `NoReverseMatch`. Fix: always set slug on product/category creation.
- Free-tier PostgreSQL (Render: expires 30 days, Koyeb: 5 active hours/month) — must verify current provider limits before taking live orders; maintain off-host backups
- Custom domain not yet decided — provider subdomain acceptable for pilot
- PayMongo merchant account eligibility not yet verified — Phase 1 uses manual payment only
- Courier API access (J&T, LBC) not verified — manual booking and tracking number entry for MVP
- **Placeholder payment details**: GCash number (`0917 123 4567`) and bank account (`BDO 1234-5678-9012`) in `orders/views.py` are dummy values — client must replace with real accounts before launch

## Open Questions (from PRD)

- Exact product/variant count and client's current stock tracking method
- Serviceable delivery areas and shipping fee structure (fixed vs. zone-based)
- Meetup location and payment policy details
- Returns/exchange policy details for FAQ/policy pages
- Client's data retention preferences for customer records

## Completed

- [x] Client interview and problem discovery
- [x] Research (docs/research-GoodDaze.md)
- [x] PRD (docs/PRD-GoodDaze-MVP.md)
- [x] Technical Design (docs/TechDesign-GoodDaze-MVP.md)
- [x] Agent setup files (AGENTS.md, MEMORY.md, REVIEW-CHECKLIST.md, agent_docs/)
- [x] Django project scaffold (config/, catalog/, cart/, orders/, storefront/, accounts/)
- [x] Database models and migrations (including courier_name, meetup_details, payment_reference)
- [x] Product catalog views and templates
- [x] Product detail page (size/color selector, quantity input, stock badges, image gallery)
- [x] Session cart (add, update, remove, stock validation)
- [x] Atomic checkout with `select_for_update()` stock locking
- [x] Checkout meetup support (address hidden for meetup, meetup_details field)
- [x] Order confirmation page (COD/GCash/bank instructions + payment reference submission)
- [x] Order status public lookup (reference + phone)
- [x] Django Admin customization (OrderAdmin with color badges, ProductVariantAdmin with low-stock filter)
- [x] Stock restoration on individual order cancellation (save() override)
- [x] Static content pages (FAQ, About, Contact, Shipping & Returns, Privacy Policy)
- [x] Password reset templates (6 templates)
- [x] Production error pages (404.html, 500.html)
- [x] Placeholder product image (static/img/placeholder.png)
- [x] Buyer accounts (register, login, logout, dashboard, saved address)
- [x] Email-or-username login (EmailOrUsernameBackend)
- [x] Store owner account via Django Admin (`/admin/`)
- [x] Nav shows Login/Register for guests, My Account for buyers, Admin Panel for staff
- [x] Checkout pre-fills from saved buyer profile
- [x] Orders linked to buyer account (nullable FK — guest orders unaffected)
- [x] SEO: Open Graph + Twitter Card meta tags on all pages
- [x] Sitemap.xml (products, categories, static pages)
- [x] robots.txt (blocks admin/cart/checkout from indexing)
- [x] Security hardening (password validators, production SSL/HSTS/cookie settings)
- [x] WhiteNoise for production static files
- [x] dj-database-url for PostgreSQL in production
- [x] Product photos on local disk (Cloudinary removed): Pillow validation, WebP resize, EXIF rotation, file cleanup on replace/delete, served at /media/ with long cache headers
- [x] Full test coverage: 179 tests (accounts, cart, catalog, orders, storefront)
- [x] `manage.py check --deploy` clean (all warnings resolved in production config)
- [x] Sign Out in nav; staff sessions end on browser close
- [x] Product material/fit fields + display; category breadcrumb
- [x] Renameable variant label (`variant_label`) + Perfume category (3 scent options: BACCARAT ROUGE 540, GOOD GIRL, THE MOST WANTED)
- [x] Idempotent checkout; order confirmation email; configurable low-stock threshold
- [x] Explicit Mark as Paid / Mark as Shipped buttons on the order page (bulk mark-paid removed)
- [x] Least-privilege "Store Staff" group; placeholder deploy check; admin guide (docs/ADMIN-GUIDE.md); backup script
- [ ] Deploy to free-tier hosting
- [ ] Load real product data (images, descriptions, prices)
- [ ] End-to-end test orders (3–5 with client)
- [ ] Client admin walkthrough and operating guide
