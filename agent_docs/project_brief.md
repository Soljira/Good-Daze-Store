# Project Brief — Good Daze

## Product

- **One-line vision:** A custom Django e-commerce website that lets Good Daze customers browse, select, and order streetwear products online — replacing manual Facebook/TikTok DM sales.
- **Target users:**
  - **Customers:** Filipino streetwear buyers (18–35), primarily mobile users arriving from social media (Facebook, TikTok). Comfortable with online shopping (Shopee, Lazada) and GCash payments.
  - **Admin (store owner):** Non-technical clothing brand owner who manages products, stock, and orders daily — needs a simple, well-labeled interface.
- **Primary user outcome (customer):** Find a Good Daze product, see price/size/stock clearly, order it, pay via GCash or COD, and track the order — all without sending a single DM.
- **Primary user outcome (admin):** View new orders, verify payment, update order status, and manage product stock from one dashboard — in under 5 minutes per order.

## Scope

### Must ship (P0 — MVP launch blockers):
  - Mobile-responsive product catalog with categories
  - Product detail pages: photos, sizes/colors, price (₱), stock status per variant
  - Variant-level inventory (size × color combos with individual stock tracking)
  - Session-based guest shopping cart
  - Guest checkout: contact info, delivery address, fulfillment method (courier/meetup), payment method (COD, GCash, bank transfer)
  - Server-side price/stock validation and atomic stock deduction at checkout
  - Order creation with unique unguessable reference number (`GD-<hex>`)
  - Order confirmation page with payment instructions and next steps
  - Order status lookup (reference number + phone)
  - Customized Django Admin: inline variant editing, order management with filters/search, human-readable labels
  - Static pages: FAQ, Shipping & Returns policy, About Good Daze, Contact

### Not in v1:
  - Product search bar or filtering by size/color
  - "New arrivals" / "Latest drop" section
  - PayMongo integrated checkout (deferred to Phase 2 pending merchant account)
  - Customer accounts or order history
  - Discount codes or bundles
  - Courier API / live shipping rate calculator
  - Automated tracking updates
  - Customer-facing AI features (explicitly excluded)
  - Newsletter signup, wishlist, reviews, loyalty program

## Principles

1. Solve the client's pain first — repetitive inquiries and stock errors — before adding polish.
2. Prefer boring, maintainable Django patterns over clever abstractions.
3. Mobile-first: design for a 360px screen before thinking about desktop.
4. Security is non-negotiable for a store handling customer data and payments — `check --deploy` before every launch.
5. The store owner must be able to operate the admin panel without developer help.
6. Keep generated docs short and current; update `MEMORY.md` after meaningful progress.

## AI Position

Not applicable — no AI features in the product. AI is used only to assist development. Never send real customer orders, personal data, or production credentials to AI tool prompts.
