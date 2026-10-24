# Good Daze E-Commerce Website: Research Findings

**Research status: Researched with sources**

**Research date:** 2026-10-24  
**Target:** A small Philippine clothing brand currently selling through Facebook and TikTok direct messages  
**Constraints:** Django + PostgreSQL; $0/month for hosting and tools; client-manageable admin; GCash, bank transfer, COD; local couriers and meetups; no customer-facing AI.

> **Scope and confidence note.** This is a practical research synthesis based on official platform documentation, pricing pages, and publicly accessible store pages checked on 2026-10-24. Pricing, free-tier limits, merchant eligibility, APIs, and product availability change. Verify linked official documentation before implementation. Some courier integration and competitor-platform details cannot be reliably established from public pages alone; those are marked as unverified rather than inferred.

## Executive recommendation

Build a **single Django application using Django templates, a small amount of vanilla JavaScript, and optionally HTMX**, backed by PostgreSQL. Start with Django's built-in admin, add a restrained admin theme only after the workflows work, and avoid a separate React/Vue frontend or a full commerce framework for this first release.

Use a **guest checkout**, a cart, product/variant inventory, an order status workflow, and a simple manual shipping workflow. Begin with **COD, bank transfer, and GCash via manual verification** if the client can operate that workflow safely; then add PayMongo hosted payment links or a PayMongo API integration after merchant onboarding and payment state handling have been tested. Manual payment should never mean trusting a screenshot alone: reconcile the payment against the merchant's actual wallet/bank activity before marking an order paid.

For hosting, **there is no clearly verified free, persistent, production-grade Django + PostgreSQL stack that should be assumed safe for live orders indefinitely**. Render's free Postgres expires after 30 days and has no backups. Railway's Free plan provides only $1 of monthly resource credit. Koyeb's free database is limited to five hours of active time per month according to its current pricing FAQ. These can support demos or prototypes, not a dependable live shop without additional planning. If $0 is a hard limit, treat launch as a pilot and maintain tested backups; do not represent a sleeping or ephemeral free deployment as reliable production infrastructure.

A realistic estimate is **2–4 weeks for a narrow, tested MVP** if working most days and using AI coding assistance carefully; 2 days is plausible only for a visual prototype or catalog landing page, not a safe store with stock control, checkout, order management, deployment, and testing.

---

## 1. Competitor analysis: Philippine clothing stores

The following examples are useful for observing product presentation, brand identity, product information, and customer-service content. They are **not all small brands**, and their public storefronts do not reliably reveal their underlying commerce platform. Platform identification is therefore recorded only where directly confirmed, not guessed from the appearance of the site.

| Store | Public URL | Observations useful to Good Daze | Platform confidence |
|---|---|---|---|
| Daily Grind Store PH | https://dailygrindstore.com/ | Local streetwear positioning; catalog includes apparel and accessories. Its FAQ identifies it as a local streetwear brand from Manila and gives product categories, indicative price ranges, office/contact information, and social links. Product and FAQ information can answer repetitive questions before a customer sends a DM. | Platform not independently verified from the public evidence collected. |
| Team Manila | https://teammanila.com/ | Established Filipino design/lifestyle brand; useful benchmark for visual identity, collections, product merchandising, and brand storytelling. It is larger than the target client and should be treated as a design reference, not a like-for-like competitor. | Platform not independently verified. |
| DBTK | https://dbtkco.com/ | Filipino streetwear brand; useful reference for drop-based merchandising, product imagery, sizing and product-detail presentation. Verify the live site and its current checkout before using it as a functional benchmark. | Platform not independently verified. |
| Straightforward | https://straightforward.com.ph/ | Local fashion retailer with a broad catalog; useful for observing navigation, category organization, and the amount of information customers need to choose a product. It is not a small-brand analogue. | Platform not independently verified. |
| MN+LA | https://mn-la.com/ | Philippine-founded streetwear/fashion brand reference for collection presentation and brand-led product merchandising. Treat it as a higher-scale benchmark. | Platform not independently verified. |

**Source used to substantiate the Daily Grind observations:** its public FAQ, https://dailygrindstore.com/pages/faqs (accessed 2026-10-24). It explicitly describes the brand as local streetwear from Manila and lists apparel/accessory types, prices, contact details, and social links.

### Competitor lessons

1. Put **price, available sizes, color, stock status, material, fit, measurements, shipping policy, payment options, and return/exchange policy** on the product page. These directly address repeated DM questions.
2. Use a strong mobile-first product grid, clear photography, and consistent product names. Most traffic arriving from TikTok/Facebook is likely to be mobile, so test narrow screens first.
3. Link social profiles and provide a visible contact route, but make the product page and checkout the primary path to order.
4. Publish a simple FAQ for delivery areas, shipping fees, payment verification, COD eligibility, meetups, order cancellation, and exchanges.
5. Do not copy large brands' operational complexity. Good Daze's immediate objective is fewer unanswered inquiries and fewer stock errors, not loyalty points, multi-warehouse logistics, or a complex promotions engine.

### Limits of this comparison

A storefront's front-end appearance is not enough to reliably identify Shopify, WooCommerce, a custom stack, or another commerce provider. Platform claims above are intentionally marked unverified unless a source directly substantiated them. These examples demonstrate design patterns, not measured conversion rates or proof that a given feature increases sales.

---

## 2. Django e-commerce framework comparison

| Approach | Setup / learning cost | Customization | Admin experience | Maintenance burden | Fit for Good Daze |
|---|---|---|---|---|---|
| **Custom Django application** | Medium: you implement catalog, variants, cart, checkout, stock, and orders | Highest; models and workflows fit the client's exact needs | Django Admin is included; can be customized and themed | You own business logic and tests, but can keep the scope small | **Recommended.** Best fit for a small, custom, free-to-run first release and existing Django skills. |
| django-oscar | High: mature, modular commerce framework with its own concepts and extension patterns | High, but customization follows Oscar's architecture | Provides a dashboard and commerce-specific concepts | Framework-specific upgrades and customization add learning/maintenance | Strong for richer catalogs, offers, stock, and order workflows; likely excessive for this MVP. |
| Saleor | High: headless commerce API, GraphQL, dashboard, storefront integration | High through API/apps and a separate storefront | Dedicated dashboard | More moving pieces and deployment requirements; not simply a Django template project | Not recommended for a 2–4 week solo MVP. Saleor's official docs frame it as a GraphQL commerce platform; expect to build/connect a storefront. |
| django-shop | Medium–high: framework concepts and integration details must be learned | High, but assess current maintenance and compatibility before choosing | Depends on installed components and customization | Risk depends on current project activity and ecosystem compatibility | Do not select without a fresh maintenance and compatibility audit. It offers no clear advantage over a narrow custom build here. |
| Django + Wagtail / CMS plus commerce code | Medium–high | High for content | Strong CMS editorial experience; commerce still needs implementation | Two conceptual systems and custom commerce integration | Consider only if rich editorial content is a core requirement. |
| Shopify / WooCommerce / hosted store | Low–medium setup, but not a custom Django backend | Platform-dependent | Usually more polished commerce workflows out of the box | Lower custom-code burden; platform fees/hosting, transaction costs, or plugin maintenance apply | Commercially sensible if the custom-build requirement were negotiable; conflicts with the specified Django/custom-build decision and strict $0/month hosting constraint. |

**References**

- Django ORM and database concepts: https://docs.djangoproject.com/en/5.2/topics/db/ (accessed 2026-10-24)
- Django transaction management: https://docs.djangoproject.com/en/5.2/topics/db/transactions/ (accessed 2026-10-24)
- django-oscar customization and recipes: https://django-oscar.readthedocs.io/en/latest/howto/index.html (accessed 2026-10-24)
- django-oscar offers engine: https://django-oscar.readthedocs.io/en/latest/ref/apps/offer.html (accessed 2026-10-24)
- Saleor official documentation: https://docs.saleor.io/ (accessed 2026-10-24)
- django-shop project/docs should be rechecked before selection: https://django-shop.readthedocs.io/ and https://github.com/awesto/django-shop (accessed 2026-10-24; current maintenance/compatibility not fully verified in this research).

### Decision

Build a **modular monolith**: one Django project with clearly separated apps such as `catalog`, `cart`, `orders`, and `storefront`. A modular monolith is one deployable application whose code is separated by responsibility. It avoids the overhead of a separate API server, frontend deployment, CORS configuration, and duplicated validation.

Do not add Django REST Framework unless a real mobile app, third-party client, or independently deployed frontend needs an API. The browser storefront can use Django views and forms.

---

## 3. Recommended stack and frontend

| Layer | Recommendation | Why | Alternative / trade-off |
|---|---|---|---|
| Backend | Django, current supported stable release | User already knows Django; built-in authentication, forms, ORM, CSRF protection, admin, and migrations reduce implementation work | FastAPI would require rebuilding admin and more web-app functionality |
| Database | PostgreSQL | Relational integrity fits product variants, inventory, order snapshots, and payment records | SQLite is useful for local experiments but PostgreSQL should be used in development if it is the production database |
| Frontend | Django templates + semantic HTML + CSS + vanilla JS | Few dependencies, simple deployment, accessible, and familiar | HTMX can add partial page updates without creating a separate frontend; it is optional |
| Styling | Plain CSS or a free utility/framework such as Bootstrap | Responsive design without paid tooling | A component-heavy frontend library adds learning and build complexity |
| Dynamic UI | Start with normal form submissions; add HTMX for cart quantity changes or filtering if helpful | Progressive enhancement and less JavaScript | Vanilla JS is adequate for small interactions |
| Images | Start with carefully sized product images on a tested image host or static object storage | Product photos are a core storefront cost/performance concern | Do not assume the web host's local filesystem persists across deployments |
| Deployment | Git-based deployment where the provider supports it; environment variables; migrations as a release step | Repeatable deployment and easy rollback to a prior code version | Docker is useful for reproducibility but not required for a narrow first release |
| Tests | Django TestCase / pytest-django if desired | Test stock, order totals, permissions, and payment status transitions | Manual QA alone is too risky for inventory and checkout |
| AI assistance | Use AI for scaffolding, tests, review, and documentation; manually review all generated code | Supports development speed without adding customer-facing AI features | Never paste real customer records, secrets, or production credentials into prompts |

HTMX can be introduced using the `django-htmx` integration. Its official docs describe the Django integration and CSRF considerations: https://django-htmx.readthedocs.io/en/latest/ (accessed 2026-10-24).

### Suggested project structure

```text
gooddaze/
  config/                 # settings, URLs, ASGI/WSGI
  catalog/                # products, categories, variants, product images
  cart/                   # cart and cart items
  orders/                 # orders, order items, payment/shipping states
  storefront/             # homepage, static pages, FAQ, policies
  templates/
  static/
  manage.py
  requirements.txt
```

Keep the first version small. Avoid microservices, Redis, Celery, Elasticsearch, a separate React application, and complex event systems unless a demonstrated requirement emerges.

---

## 4. PostgreSQL schema and inventory design

### Recommended core entities

| Entity | Important fields | Purpose |
|---|---|---|
| `Category` | `name`, `slug`, `is_active` | Browse and filter products |
| `Product` | `name`, `slug`, `description`, `base_price`, `is_published`, `created_at` | Shared product information |
| `ProductVariant` | `product_id`, `sku`, `size`, `color`, `price_override`, `stock_quantity`, `is_active` | A purchasable combination such as a black T-shirt in size M |
| `ProductImage` | `product_id`, `image_url` or storage key, `alt_text`, `sort_order` | One product can have multiple images |
| `Cart` / `CartItem` | session or cart key; variant; quantity | Guest shopping cart |
| `Order` | public order number, contact and delivery details, status, payment method/status, shipping fee, totals, timestamps | Checkout record |
| `OrderItem` | order ID, variant reference (nullable if needed), product name/SKU/size/color snapshot, unit price snapshot, quantity, line total | Preserves what was purchased even if product details later change |
| `InventoryMovement` (recommended) | variant, quantity delta, reason, order reference, actor, timestamp | Audit trail for stock changes |
| `PaymentAttempt` (when online payment is added) | order, provider, provider reference, amount, status, event/reference metadata | Payment reconciliation and duplicate-event handling |

### Design rules

- Use `DecimalField` for peso prices; never use floating-point arithmetic for money.
- Store a price snapshot on each `OrderItem`. Changing a product's current price must not change an existing order.
- Use a `ProductVariant` record for each sellable size/color combination. Put a unique constraint on SKU; also prevent duplicate size/color combinations for the same product where appropriate.
- Represent stock as an integer quantity for simple physical inventory. Avoid maintaining separate manually edited stock fields in multiple places.
- Decide explicitly when stock is deducted. For a simple first release, reserve/deduct stock when an order is accepted or confirmed, and restore it on cancellation using a logged movement. If stock is deducted only at confirmation, prevent two customers from ordering the last unit concurrently.
- Wrap order creation and stock changes in a short `transaction.atomic()` block. Lock relevant variant rows with `select_for_update()` when decrementing stock to prevent overselling under concurrent checkouts.
- Validate stock on the server at checkout. A disabled “Add to cart” button is not a stock-control mechanism.
- Make order creation idempotent where feasible: refreshes or retries must not create duplicate orders or double-deduct inventory.
- Keep payment state separate from fulfillment state. For example, an order may be `confirmed` but `unpaid` under COD, or `paid` but `processing`.
- Store only the customer details needed to fulfill the order. Define a retention/deletion policy for old customer records.

References: Django models/database docs https://docs.djangoproject.com/en/5.2/topics/db/ and database constraints https://docs.djangoproject.com/en/5.2/ref/models/constraints/ (accessed 2026-10-24); transaction behavior https://docs.djangoproject.com/en/5.2/topics/db/transactions/ (accessed 2026-10-24).

### Example status design

**Order status:** `pending`, `confirmed`, `processing`, `ready_to_ship`, `shipped`, `completed`, `cancelled`.

**Payment status:** `unpaid`, `awaiting_verification`, `paid`, `failed`, `refunded`.

**Fulfillment method:** `courier`, `meetup`, `pickup` (only if pickup is offered).

For COD, payment can remain `unpaid` until collection is confirmed. For GCash/bank transfer, an uploaded receipt should set `awaiting_verification`, not `paid`.

### Minimum order workflow

1. Customer selects a variant and quantity.
2. Server validates that the product is published and stock is sufficient.
3. Checkout collects name, phone, email if required, delivery address, barangay/city/province, fulfillment method, and payment method.
4. Server recalculates item totals and shipping fees; never trust prices or totals submitted by the browser.
5. Create order and order-item snapshots in a database transaction.
6. Show a clear order reference and next steps.
7. Client reviews the order in the admin, verifies payment where applicable, and updates status.
8. Send a basic email or display order confirmation. If email delivery is unreliable or unavailable on free hosting, the order confirmation page remains the source of truth and the client can contact the customer using submitted details.
9. Record cancellation and stock restoration in a controlled, auditable way.

---

## 5. Philippine payments

### Options

| Method | Integration / setup | Published fees | Pros | Cons / recommendation |
|---|---|---|---|---|
| **Manual GCash transfer** | Show merchant's approved payment instructions; customer submits order reference; staff verifies the transaction in the actual GCash account | No payment-gateway fee for the website itself; wallet/account terms may apply | No API work; familiar to customers | Manual reconciliation, delays, and fake screenshots. **Acceptable as an MVP workflow only with real-account verification.** |
| **Manual bank transfer** | Show bank instructions and require order reference; verify credit in the bank account | Bank transfer fees depend on bank and transfer rail | Simple; useful for higher-value orders | Manual matching and delays; do not mark paid based only on a receipt image |
| **Cash on delivery (COD)** | Record COD as payment method and keep payment unpaid until collected | Courier COD charges and eligibility vary by merchant contract | No prepayment barrier | Failed delivery/refusal risk, return shipping costs, and courier onboarding may apply |
| **PayMongo Payment Links** | Merchant creates a link from dashboard or API; link can be sent to customer or connected to an order | PayMongo pricing page lists no setup fee and transaction-based fees. Current listed rates include GCash 2.23%, QR Ph 1.34%, cards 3.125% + ₱13.39; fees are exclusive of VAT. Verify current rates before implementation. | Hosted checkout; provider confirms transaction, reducing screenshot fraud | Payment-link workflow may require order-specific link creation and reconciliation; API automation takes additional work |
| **PayMongo Payments API** | Create payment intent, redirect/authorize payment method, receive and verify provider status/webhook | Standard transaction fees; see official pricing | Best path to a seamless integrated checkout and verified status | More implementation and testing; merchant eligibility and method activation must be confirmed |
| **Direct GCash API** | GCash API Portal onboarding | Not publicly established for general self-service access | Potential direct integration for approved partners | GCash FAQ says API Portal is currently available only to selected partner organizations; do not plan MVP around unapproved direct API access |
| Dragonpay / Xendit | Merchant application and current provider onboarding | Confirm current provider pricing and product availability directly | Potential alternative payment rails | Dragonpay's partner page says merchant applications, pricing, and integration are now managed through Xendit; re-evaluate provider choice and fees rather than relying on old Dragonpay guides |

### Verified official sources

- PayMongo pricing: https://www.paymongo.com/en/pricing (accessed 2026-10-24)
- PayMongo Payment Links overview: https://www.paymongo.com/en-ph/products/accept-payments/payment-links (accessed 2026-10-24)
- PayMongo Payment Links API docs: https://docs.paymongo.com/reference/payment-links (accessed 2026-10-24)
- PayMongo e-wallet integration docs: https://docs.paymongo.com/docs/payment-acceptance-e-wallets (accessed 2026-10-24)
- PayMongo Payments API: https://www.paymongo.com/products/accept-payments/payments-api (accessed 2026-10-24)
- GCash API Portal FAQ: https://gcash.com/business/api-portal-faqs (accessed 2026-10-24)
- Dragonpay partner page: https://www.dragonpay.ph/partners (accessed 2026-10-24)

### Conflicting pricing information

PayMongo's current pricing page lists specific method rates, while other PayMongo marketing pages show rounded or older headline rates (for example, a general FAQ lists 2.5% for e-wallets). Treat the **pricing page and the merchant's signed/activated account terms** as authoritative for budgeting; rates can vary by product, method, or negotiated terms. Fees may be exclusive of VAT. Confirm which payment methods are enabled for the merchant account.

### Payment recommendation for Good Daze

**Phase 1:** Offer COD, manual GCash, and bank transfer if the client can reliably verify receipts against their own transaction history. Store payment status and an internal verification note in the admin. Do not request or store PINs, passwords, or full banking credentials.

**Phase 2:** Integrate PayMongo hosted checkout/API when the merchant account is approved and the client values automatic confirmation enough to justify the transaction fee and implementation effort. Treat a browser redirect as insufficient proof of payment; validate status server-side and handle webhooks idempotently.

**Important:** Customer-uploaded screenshots are supporting information, not proof. Verify the transaction against the provider's dashboard/statement. Never store card numbers or CVV. Use hosted payment flows so payment credentials remain with the payment provider.

---

## 6. Shipping and meetups in the Philippines

### MVP shipping model

Start with **manual courier coordination**. At checkout, collect complete address and contact details; show either a fixed, clearly described shipping fee by area or “shipping fee confirmed before order confirmation.” The latter is less seamless, so clearly state whether the customer must approve a final total before dispatch. Do not promise live rates or automated tracking until a tested integration exists.

| Option | MVP approach | API status / confidence | Recommendation |
|---|---|---|---|
| J&T Express | Staff books shipment through the courier's merchant process; manually enter shipping fee and tracking number | Public self-serve API availability and terms were not confirmed in this research. Ask J&T sales/merchant support about business account, API access, COD remittance, pickup, and minimum-volume conditions. | Manual booking initially; store courier and tracking number on the order. |
| LBC Express | Staff books through business/merchant channels; tracking number entered into admin | LBC has a public API portal with APIs visible, but access, credentials, commercial terms, and which endpoints are available to this merchant must be confirmed. https://lbcapiservice.lbcapps.com/apis | Manual workflow until an account and API agreement are verified. |
| Flash Express | Staff books shipment and enters tracking details | Public access and commercial API terms were not verified in this research. Confirm directly with the merchant team. | Manual workflow initially. |
| Meetups | Client defines supported areas, dates/availability, and payment rules; order records location/time agreement | No courier API required | Treat as a fulfillment method with clear confirmation and cancellation rules. |
| Shipping aggregator | Evaluate only if it supports the selected courier, pickup location, COD, and Philippine merchant onboarding | Pricing and coverage vary by provider and contract | Consider later if several couriers or high order volume justify it. |

**Useful LBC source:** LBC API portal, https://lbcapiservice.lbcapps.com/apis (accessed 2026-10-24). A third-party LBC API article is not sufficient evidence of public self-serve access or commercial availability. Courier APIs should be treated as **contract-dependent until the courier confirms access in writing**.

### Shipping data model

Store on the order: fulfillment method, recipient, phone, full address, shipping fee, courier, tracking number, dispatch date, delivery status, meetup details where applicable, and COD amount if applicable. Preserve the shipping fee snapshot on the order; changing the default fee should not rewrite existing orders.

### Shipping policy to decide before launch

- Which cities/barangays are served?
- Is shipping fee fixed, zone-based, or quoted after checkout?
- Who pays return-to-sender costs?
- Is COD available for all areas and products?
- What happens if the customer cannot be contacted?
- Are meetups free, prepaid, or COD? What is the meeting window?
- Who is responsible for updating tracking status?

---

## 7. Free hosting comparison (checked 2026-10-24)

**Bottom line:** free hosting is suitable for learning, demos, and a controlled pilot. The specific combination of a public store, persistent PostgreSQL, product images, backups, uptime, and $0 monthly spend is the difficult part. Do not assume an advertised “free tier” includes all of those needs.

| Provider | Django app | PostgreSQL | Free-tier constraints found | Custom domain / SSL | Assessment |
|---|---|---|---|---|---|
| **Render** | Yes, free web services support Python | Yes, but free database expires after 30 days | Free Postgres has 1 GB capacity, expires after 30 days, no backups; free web service has limited hours/resources and ephemeral local filesystem | Check current plan docs; managed HTTPS/custom-domain support may vary by service and configuration | Excellent for preview/testing, **not a sole permanent order database** |
| **Railway** | Yes | PostgreSQL service can be deployed, but resources are usage-metered | Free plan is $0 with $1/month resource credit; service resources limited (current docs list 0.5 GB RAM and 0.5 GB volume for Free) | Verify current plan and domain options | Simple deployment, but sustained use can exceed free credit; not a guaranteed $0 production solution |
| **PythonAnywhere** | Django is a core use case | Current free-account page lists limited resources; newer free accounts may not include a database | Free account lists 100 CPU seconds, 512 MiB disk, one web app, one web worker, and one-month expiry. Older accounts may retain MySQL/scheduled-task access; do not assume new accounts do. PostgreSQL suitability not established for the free tier. | Free-domain and custom-domain restrictions must be checked on current account docs | Easy for small learning apps, poor fit for this PostgreSQL requirement on the current free plan |
| **Koyeb** | Yes, Python web services supported | Free database service exists but is limited | Current pricing FAQ lists one free web service (512 MB RAM, 0.1 vCPU, 2 GB SSD) and one free PostgreSQL DB limited to 5 active hours/month and 1 GB storage; web service scales to zero after inactivity | Verify domain and TLS details in current docs | Useful for demos; five-hour database limit makes it unsuitable as a continuously available store |
| **Fly.io** | Yes, container-based deployment | PostgreSQL can be self-managed or via separate services | Do not assume a permanent free allowance; current pricing must be checked, and self-managed DB operations/backups are your responsibility | Custom domain/TLS supported subject to setup | Flexible, but more operational complexity and likely costs; not the quickest $0 path |
| **Vercel** | Django support is documented; Python runtime is available and Django support was announced in 2026 | External database required | Serverless/usage-based model; not a conventional always-on Django server. Check current execution limits and pricing; no included persistent PostgreSQL assumed | Custom domains and HTTPS are supported within plan terms | Good for frontend/serverless use cases; not first choice for a simple Django monolith with background needs |
| **Cloudflare Pages/Workers** | Not a conventional Django host; Python runtime constraints differ from full Django server deployment | External DB / compatible data service | Not a drop-in full Django + PostgreSQL deployment | Strong edge hosting and SSL features | Not recommended for this Django monolith |
| **Self-hosted homelab** | Yes | Yes | No platform bill if existing hardware/internet/power are treated as sunk costs | Requires domain, HTTPS, network setup | Can avoid hosting fees, but residential ISP uptime, power, security, public IP/CGNAT, backups, and incident response are real costs/risks. Not ideal for a client store. |

### Official pricing and docs

- Render free services and databases: https://render.com/docs/free (accessed 2026-10-24)
- Railway pricing plans: https://docs.railway.com/pricing/plans and https://docs.railway.com/pricing (accessed 2026-10-24)
- PythonAnywhere free account features: https://help.pythonanywhere.com/pages/FreeAccountsFeatures/ and changes announced at https://blog.pythonanywhere.com/221/ (accessed 2026-10-24)
- Koyeb database service: https://www.koyeb.com/docs/databases and pricing FAQ: https://www.koyeb.com/docs/faqs/pricing (accessed 2026-10-24)
- Koyeb instance details: https://www.koyeb.com/docs/reference/instances (accessed 2026-10-24)
- Vercel Python runtime: https://vercel.com/docs/functions/runtimes/python and Django support announcement: https://vercel.com/changelog/zero-configuration-django-support (accessed 2026-10-24)
- Fly.io pricing: https://fly.io/docs/about/pricing/ (accessed 2026-10-24)

### Conflicts and cautions

- “Free PostgreSQL” can mean a database that expires, sleeps, or only runs for a few hours, not a continuously available production database. Render and Koyeb's official docs demonstrate this distinction.
- Railway's Free tier is a resource-credit model, not unlimited free hosting.
- PythonAnywhere's free-account feature set changed in 2026; older blog posts and tutorials may describe database features that new accounts do not receive.
- Vercel's 2026 Django support is newer than many older tutorials. Its Python runtime does not remove the need to consider execution limits, external database costs, and persistent file storage.
- Hosting terms and pricing change frequently. Recheck before deployment, and set billing alerts/limits where available.

### Practical hosting decision

1. During development, run Django + PostgreSQL locally.
2. For a demo, choose the provider whose free app tier and database behavior you have tested; use synthetic orders.
3. Before taking real orders, confirm that the database persists indefinitely under the selected plan, backups are possible, and the site remains available enough for the client's needs. If no provider meets those requirements at $0, disclose that limitation and negotiate a minimal paid hosting budget or use a deliberately limited pilot.
4. Keep encrypted, tested database backups outside the hosting account. A backup that has never been restored is not a proven recovery plan.

---

## 8. Product image hosting

| Option | Cost model / published information | Advantages | Risks / recommendation |
|---|---|---|---|
| **Cloudinary** | Free plan lists 25 monthly credits for storage, transformations, and bandwidth; no credit card required according to current pricing/docs | Image transformations, CDN delivery, upload API, optimized variants | Credits are shared across usage dimensions; check actual usage and terms. **Good MVP candidate** if product image usage remains within the free quota. |
| **ImgBB** | Free image hosting exists; current API/terms and commercial-use guarantees were not fully verified here | Very easy uploads | Less control over asset lifecycle and application-level storage guarantees; not the preferred canonical store for a business catalog without reviewing terms and deletion/availability risks. |
| **Cloudflare R2** | Standard storage listed at $0.015/GB-month; internet egress free; monthly included usage applies under current pricing | S3-compatible API and no egress fee; good for durable object storage | Storage/operations can become billable; requires configuration and credentials. May remain within included allowance but is not unconditionally free. |
| **Backblaze B2** | Free allowance/pricing should be confirmed on current official pricing | S3-compatible object storage | Check free storage, request/download allowance, lifecycle rules, and egress conditions before depending on it. |
| **Host filesystem** | May appear free as part of app hosting | Simplest local development setup | Many free app hosts use ephemeral filesystems; uploads may disappear on redeploy/restart. **Do not use unless persistence is explicitly guaranteed.** |

Sources:
- Cloudinary pricing: https://cloudinary.com/pricing and https://cloudinary.com/documentation/billing_and_plans (accessed 2026-10-24)
- Cloudflare R2 pricing: https://developers.cloudflare.com/r2/pricing/ (accessed 2026-10-24)
- Backblaze B2 pricing: https://www.backblaze.com/cloud-storage/pricing (accessed 2026-10-24)
- ImgBB API: https://api.imgbb.com/ (accessed 2026-10-24)

**Recommendation:** Cloudinary for the easiest image transformation/CDN workflow, or R2 if the developer is comfortable with S3-compatible storage and wants a more conventional asset-storage model. Before launch, test uploads, image resizing, cache behavior, and what happens if the provider account or free quota is exhausted. Keep original product images backed up locally.

---

## 9. Admin panel strategy

### Start with Django Admin

Django Admin is included and avoids writing a separate CRUD dashboard. Use it first, but customize the forms and list pages around the store owner's daily tasks.

| Tool | What it provides | Pros | Cons / recommendation |
|---|---|---|---|
| Django Admin (built-in) | Model CRUD, search, filters, permissions, forms, inline editing | No extra dashboard framework; robust starting point | Raw model-centric UI can overwhelm a non-technical owner unless carefully configured |
| django-unfold | Admin theme and UI components | Modern admin presentation; can improve perceived polish | Theme alone does not simplify business workflows; verify current compatibility and documentation before installation |
| django-jazzmin | Drop-in admin theme based on AdminLTE/Bootstrap | Familiar dashboard layout, configurable menus, responsive styling | Project status notes maintenance with reduced feature set and a need for contributors; evaluate current issues before relying on it |
| django-grappelli | Alternative Django Admin interface | Mature, admin-focused UI enhancements | Extra dependency and compatibility burden; no strong reason to add it if the built-in admin is adequate |
| Custom dashboard | Task-focused pages such as “Orders awaiting confirmation” and “Low stock” | Best usability for client-specific workflows | More code and testing; build only when admin customizations are insufficient |

Sources:
- Django Admin docs: https://docs.djangoproject.com/en/5.2/ref/contrib/admin/ (accessed 2026-10-24)
- django-unfold: https://unfoldadmin.com/ and https://github.com/unfoldadmin/django-unfold (accessed 2026-10-24; check supported Django versions)
- django-jazzmin: https://github.com/farridav/django-jazzmin and https://pypi.org/project/django-jazzmin/ (accessed 2026-10-24)
- django-grappelli: https://django-grappelli.readthedocs.io/ (accessed 2026-10-24)

### Admin UX checklist

- Use human-readable labels: “Available stock” rather than internal field names.
- On the product form, group product details, images, and variants logically.
- Edit variants inline under a product so the owner can manage S/M/L and colors without navigating many screens.
- On the order list, show order number, date, customer, total, payment status, fulfillment method, and order status.
- Add filters for new orders, awaiting payment verification, COD, meetup, low stock, and cancelled orders.
- Add search by order number, customer name, phone, and SKU.
- Use clear status choices and explicit action buttons; avoid unrestricted bulk actions that can accidentally mark many orders paid or completed.
- Restrict staff permissions to the minimum needed. The client should not be a superuser unless required.
- Add a low-stock report and a “new orders” view.
- Include a short one-page operating guide with screenshots and instructions for adding a product, updating stock, verifying payment, and completing an order.

**Recommendation:** Begin with built-in Django Admin. Try Unfold or Jazzmin only after core workflows are implemented and compatibility is verified. A custom order dashboard is a later enhancement, not a prerequisite for MVP.

---

## 10. Feature matrix and priorities

| Priority | Feature | Reason / acceptance criteria |
|---|---|---|
| **P0: launch blocker** | Mobile-responsive catalog and categories | Customer can find items from social links on a phone |
| P0 | Product detail pages with price, sizes/colors, measurements, photos, stock status | Answers the repetitive price/size/availability questions |
| P0 | Variant-level inventory | Each size/color has its own SKU and stock quantity |
| P0 | Cart and quantity changes | Customer can review products and quantities before checkout |
| P0 | Guest checkout | No account-creation barrier; collect necessary contact/delivery details |
| P0 | Server-side price, quantity, and stock validation | Prevents stale prices and overselling |
| P0 | Order creation and order reference | Customer and client can refer to the same order |
| P0 | Admin order list and status workflow | Replaces fragmented DM-based tracking |
| P0 | Payment method and payment status | Supports COD, manual GCash, bank transfer without falsely treating screenshots as payment |
| P0 | Shipping/meetup selection and shipping-fee rules | Makes fulfillment terms visible before the order is accepted |
| P0 | Confirmation page and clear next steps | Reduces “Did you receive my order?” inquiries |
| P0 | Privacy notice, terms, shipping/returns policy, contact/FAQ | Sets expectations and handles common questions |
| P0 | Secure deployment, HTTPS, secrets in environment variables, backups | Protects customer data and order history |
| P1 | Order confirmation email | Reduces uncertainty, if deliverability is configured |
| P1 | PayMongo hosted checkout/API | Automatic payment verification and reduced manual reconciliation |
| P1 | Low-stock warning | Reduces stock errors |
| P1 | Order search, date/status filters, export | Makes admin operation faster |
| P1 | Basic analytics: orders, revenue, best sellers | Helps the owner understand whether the store is helping |
| P1 | SEO metadata, sitemap, canonical URLs, Open Graph tags | Improves discoverability and social sharing |
| P2 | Courier API / live shipping calculator | Automates shipping only after courier access is confirmed |
| P2 | Automated tracking updates | Reduces manual customer service |
| P2 | Discount codes / bundles | Useful for campaigns after baseline ordering works |
| P2 | Customer accounts and order history | Not necessary for initial guest checkout |
| P2 | Wishlist, reviews, loyalty program | Nice-to-have; not core pain points |
| P2 | Advanced analytics, recommendation engine, customer-facing AI | Explicitly out of scope or premature |

### MVP should not include

- A separate React/Vue frontend
- Microservices
- Customer-facing AI
- A complicated loyalty/points system
- Multiple warehouse support
- Automatic courier booking before API access is confirmed
- Direct GCash API access before partner eligibility is approved
- An elaborate custom admin if Django Admin can handle the workflows
- Multiple payment providers at once before one path is tested end-to-end

---

## 11. Security, privacy, SEO, and performance

### Essential security measures

1. **Use HTTPS** for all production traffic; redirect HTTP to HTTPS where appropriate.
2. Set `DEBUG = False` in production; keep `SECRET_KEY`, database credentials, payment API keys, and webhook secrets out of source control.
3. Set `ALLOWED_HOSTS` correctly and configure secure session and CSRF cookies after verifying the deployment topology.
4. Run `python manage.py check --deploy` before launch and resolve applicable warnings. Django notes that these checks are not a complete security audit.
5. Keep Django and dependencies on supported versions; update dependencies and test before deployment.
6. Use Django forms and ORM parameterization; do not build SQL queries from untrusted input.
7. Use Django's CSRF protection for state-changing browser requests. Never make order cancellation, payment status changes, or stock changes through GET requests.
8. Require staff authentication; use least-privilege permissions; enable strong, unique passwords and MFA where the platform supports it.
9. Verify payment status on the server. Verify webhook signatures using the provider's documented method; deduplicate webhook events and do not trust a return URL alone.
10. Validate upload types, sizes, and image processing; store user uploads outside executable code paths and prefer a dedicated image/object-storage provider.
11. Rate-limit or otherwise protect sensitive endpoints such as login, checkout, and order lookup. Use unguessable public order references and do not expose sequential IDs as the only authorization.
12. Do not store payment card details, CVV, wallet passwords, or bank credentials.
13. Collect only the personal information needed to fulfill the order. Limit access, define retention/deletion rules, and publish a privacy notice. Confirm applicable Philippine Data Privacy Act obligations with an appropriate professional if needed.
14. Back up PostgreSQL on a schedule, keep copies outside the application host, and periodically test restoring them.
15. Log administrative changes and operational errors without writing passwords, tokens, or unnecessary personal data to logs.

Official Django deployment guidance: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/ (accessed 2026-10-24). Django system checks: https://docs.djangoproject.com/en/5.2/ref/checks/ (accessed 2026-10-24).

### SEO and performance from day one

- Give each product a descriptive title, meta description, readable slug, and unique primary image.
- Use descriptive image `alt` text; resize and compress product images before upload; serve modern formats where practical.
- Set Open Graph/social preview metadata so product links shared in Facebook and messaging apps display a useful image, title, and description.
- Add canonical URLs and an XML sitemap; configure `robots.txt` carefully so public product pages can be crawled but admin/cart/checkout/private order pages are not indexed.
- Use stable URLs and meaningful category structure.
- Ensure product pages render useful HTML on the server rather than relying entirely on JavaScript.
- Add structured product data only when the price, availability, and currency match the visible page; keep it updated when stock changes.
- Avoid loading full-resolution images on every listing page; use thumbnails and lazy loading for below-the-fold images.
- Add database indexes for fields used in frequent searches and filters, such as slug, SKU, order number, status, and creation date.
- Use pagination for catalogs and order lists.
- Measure performance using browser developer tools and Google PageSpeed Insights; optimize real bottlenecks instead of adding Redis prematurely.
- Test mobile checkout on slower connections and low-end devices.

Resources:
- Google Search Central SEO starter guide: https://developers.google.com/search/docs/fundamentals/seo-starter-guide (accessed 2026-10-24)
- PageSpeed Insights: https://pagespeed.web.dev/ (accessed 2026-10-24)
- Google product structured data: https://developers.google.com/search/docs/appearance/structured-data/product (accessed 2026-10-24)

---

## 12. No-code vs low-code vs custom build

| Approach | Time to launch | Ongoing costs | Flexibility | Fit |
|---|---|---|---|---|
| Social DMs + spreadsheet | Already in use | Usually $0, but staff time is substantial | Low | Current baseline; causes repeated inquiries and stock inconsistencies |
| Hosted store builder | Usually fastest | Plan fees, transaction/payment fees, possible domain costs | Moderate | Best if client prioritizes speed and accepts subscription cost |
| WooCommerce | Moderate | Hosting/domain, plugins, payment fees; software core can be free | High | Strong low-cost alternative if the stack decision is negotiable |
| Custom Django | Slowest initially | Can be $0 in a prototype, but reliable hosting/domain/email/storage may cost money | Highest | Matches the agreed technical requirement and allows exact workflow control |

### Why not simply Shopify?

Shopify or a hosted commerce product can reduce development time and provide more complete commerce workflows. The trade-off is recurring subscription cost, platform constraints, and less direct control over implementation. For a business whose highest priority is selling reliably rather than owning the stack, a hosted store may be the better commercial choice. Here, custom Django is an agreed constraint, so this research treats it as the chosen direction rather than claiming it is inherently cheaper or faster.

**Opportunity cost:** time spent building carts, checkout, admin, payment states, and deployment is time not spent validating the brand's products and marketing. The owner should confirm that a custom site is valuable enough to justify custom maintenance.

---

## 13. Development roadmap and realistic timeline

Assumption: one developer with HTML/CSS/JS, Python, Django, SQL, and PostgreSQL knowledge, using AI-assisted development, working most days. This is an estimate, not a guarantee.

| Phase | Estimated duration | Deliverable |
|---|---:|---|
| 0. Confirm requirements and policies | 0.5–1 day | Product/variant list, shipping rules, payment rules, order statuses, returns policy, and admin workflow agreed with client |
| 1. Project setup and schema | 1–2 days | Django project, PostgreSQL, models, migrations, admin login, seed data |
| 2. Catalog and product pages | 2–3 days | Responsive homepage, category/product pages, images, size/color selection, visible stock |
| 3. Cart and checkout | 2–4 days | Guest cart, server-side validation, address and fulfillment forms, order creation |
| 4. Order and inventory workflow | 2–3 days | Admin order list, stock deduction/restore rules, payment and fulfillment status, auditability |
| 5. Policies, SEO, and UI polish | 1–2 days | FAQ, shipping/returns/privacy pages, social previews, mobile polish |
| 6. Testing and security | 2–4 days | Checkout/stock tests, permissions, failure cases, deployment checklist, backup/restore test |
| 7. Deploy and client handover | 1–3 days | Deployment, domain decision, sample orders, client walkthrough, runbook |
| **Total** | **11.5–22 working days** | **Roughly 2–4 weeks** |

Add time for merchant account approval, custom domain setup, real payment integration, courier onboarding, and client feedback. Those dependencies are outside pure coding time.

### Can it be done in two days?

A two-day build could produce a prototype with a landing page, product cards, and a contact/DM call-to-action. A safe e-commerce MVP with persistent data, correct variant stock, checkout, admin operations, security, and real deployment is not a credible two-day commitment for a solo developer.

### Testing checklist before taking real orders

- A customer cannot order a quantity greater than available stock.
- Two near-simultaneous checkouts for the last item do not oversell.
- Refreshing checkout does not create duplicate orders.
- Product price changes do not change historical order totals.
- Cancelled orders restore stock exactly once.
- A GCash screenshot alone cannot mark payment as paid.
- COD orders remain unpaid until collection is confirmed.
- Staff users cannot access functions outside their permissions.
- The app still works after a deployment/restart.
- Database backup can be restored.
- Product images remain available after redeploy.
- Mobile checkout works with invalid/incomplete inputs and a slow connection.

---

## 14. Budget breakdown

### Strict $0/month target

| Item | MVP cost target | Caveat |
|---|---:|---|
| Django, PostgreSQL, Python | $0 | Open-source software |
| Code editor, Git, AI-assisted development tool already available | $0 incremental | Depends on existing account/subscription; paid AI tools are not assumed |
| Local development | $0 | Uses the developer's existing machine |
| Hosting | $0 for prototype/pilot only | Free tiers may sleep, expire, meter usage, or lack backups; production suitability is not guaranteed |
| Database | $0 for local development | Free hosted PostgreSQL limitations can make live use unsafe |
| Product images | $0 within a free quota | Monitor usage and keep originals |
| Payment gateway setup | Usually no setup fee for PayMongo standard payments | Transaction fees apply to successful payments; confirm current account terms |
| Manual GCash / bank transfer / COD | No website integration fee | Manual labor and courier/COD fees remain |
| Shipping | Paid by business/customer per chosen policy | Courier rates depend on destination, weight, contract, and COD arrangements |
| Custom domain | **Not guaranteed $0** | Domain registration normally costs money; use a provider subdomain if $0 is absolute |
| Email delivery | $0 only if an appropriate free service/quota is available | Check sending limits, domain verification, deliverability, and provider terms |
| Backups | Can be $0 if stored on existing local/other storage | Must be off-host and tested; local-only backups can be lost |
| **Total recurring software/hosting target** | **$0 for prototype; production reliability unconfirmed** | A reliable live store may require a small paid hosting/domain budget |

Do not state “production costs $0” until the selected provider's current limits, storage persistence, backup process, and availability have been tested. Payment processing and shipping fees are transaction costs even when the web application itself is free.

---

## 15. Learning resources, in priority order

1. **Django official tutorial and topics:** https://docs.djangoproject.com/en/5.2/ (accessed 2026-10-24). Focus on models, forms, views, templates, authentication, admin, tests, and deployment.
2. **Django models and database queries:** https://docs.djangoproject.com/en/5.2/topics/db/ (accessed 2026-10-24). Use for model relationships, queries, constraints, and indexes.
3. **Django transactions:** https://docs.djangoproject.com/en/5.2/topics/db/transactions/ (accessed 2026-10-24). Essential for safe stock deduction and order creation.
4. **Django Admin:** https://docs.djangoproject.com/en/5.2/ref/contrib/admin/ (accessed 2026-10-24). Learn `ModelAdmin`, `list_display`, `search_fields`, `list_filter`, inlines, and permissions.
5. **Django deployment checklist:** https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/ (accessed 2026-10-24). Use before launch.
6. **django-htmx:** https://django-htmx.readthedocs.io/en/latest/ (accessed 2026-10-24). Optional; use for small dynamic interactions after ordinary forms work.
7. **PayMongo docs:** https://docs.paymongo.com/ (accessed 2026-10-24). Read Payment Links, Payment Intents, e-wallet redirects, webhooks, and test/live API keys before coding payment integration.
8. **Cloudinary docs/pricing:** https://cloudinary.com/documentation and https://cloudinary.com/pricing (accessed 2026-10-24). Learn uploads, transformations, delivery URLs, and usage limits.
9. **PostgreSQL official documentation:** https://www.postgresql.org/docs/ (accessed 2026-10-24). Prioritize constraints, transactions, indexes, and backup/restore.
10. **Google Search Central:** https://developers.google.com/search/docs/fundamentals/seo-starter-guide (accessed 2026-10-24). Use for product metadata and indexability.
11. **PageSpeed Insights:** https://pagespeed.web.dev/ (accessed 2026-10-24). Measure real pages on mobile.
12. **Git basics:** https://git-scm.com/docs/gittutorial (accessed 2026-10-24). Use branches/commits and keep `.env` and secrets out of version control.

---

## 16. Unresolved questions to answer with the client

These questions materially affect implementation and should be resolved before the checkout is finalized.

1. How many active products and variants (sizes/colors) exist today? How frequently do new drops arrive?
2. Is stock tracked in a spreadsheet, notebook, platform, or only in DMs? Who updates it?
3. Is the owner comfortable verifying GCash/bank transfers manually during the first phase?
4. Does the client already have a registered business/merchant account eligible for PayMongo or other gateways?
5. Is COD already available through a courier account? What are the COD and return-to-sender terms?
6. Which provinces/cities/barangays are in scope? Does the client know actual courier rates by parcel weight and destination?
7. How are meetup locations and time slots determined?
8. Is a custom domain mandatory, or is a provider subdomain acceptable while the budget is zero?
9. Can the client accept a pilot with documented free-hosting risks, or is reliable uptime and persistent backups a launch requirement?
10. What is the order volume expected per day/week, and what happens operationally if the site is down?
11. What are the return/exchange rules, privacy notice, and customer-data retention requirements?
12. Does the client want orders to be accepted immediately or only after stock/payment confirmation?

---

## 17. Source register and verification notes

The main sources used in this report are official product/documentation pages unless otherwise marked. All were accessed on **2026-10-24**.

### Frameworks and development
- Django database docs: https://docs.djangoproject.com/en/5.2/topics/db/
- Django transactions: https://docs.djangoproject.com/en/5.2/topics/db/transactions/
- Django constraints: https://docs.djangoproject.com/en/5.2/ref/models/constraints/
- Django admin: https://docs.djangoproject.com/en/5.2/ref/contrib/admin/
- Django deployment checklist: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
- django-oscar recipes: https://django-oscar.readthedocs.io/en/latest/howto/index.html
- Saleor: https://docs.saleor.io/
- django-shop: https://django-shop.readthedocs.io/
- django-htmx: https://django-htmx.readthedocs.io/en/latest/

### Payments
- PayMongo pricing: https://www.paymongo.com/en/pricing
- PayMongo Payment Links: https://www.paymongo.com/en-ph/products/accept-payments/payment-links
- PayMongo API: https://docs.paymongo.com/
- GCash API Portal FAQ: https://gcash.com/business/api-portal-faqs
- Dragonpay partner page / transition to Xendit: https://www.dragonpay.ph/partners

### Hosting and media
- Render free tier: https://render.com/docs/free
- Railway pricing: https://docs.railway.com/pricing
- PythonAnywhere free account: https://help.pythonanywhere.com/pages/FreeAccountsFeatures/
- Koyeb pricing FAQ: https://www.koyeb.com/docs/faqs/pricing
- Vercel Python runtime: https://vercel.com/docs/functions/runtimes/python
- Vercel Django announcement: https://vercel.com/changelog/zero-configuration-django-support
- Cloudinary pricing: https://cloudinary.com/pricing
- Cloudflare R2 pricing: https://developers.cloudflare.com/r2/pricing/
- Backblaze B2 pricing: https://www.backblaze.com/cloud-storage/pricing
- ImgBB API: https://api.imgbb.com/

### Competitor examples and SEO
- Daily Grind FAQ: https://dailygrindstore.com/pages/faqs
- Team Manila: https://teammanila.com/
- DBTK: https://dbtkco.com/
- Straightforward: https://straightforward.com.ph/
- MN+LA: https://mn-la.com/
- Google SEO starter guide: https://developers.google.com/search/docs/fundamentals/seo-starter-guide
- Google product structured data: https://developers.google.com/search/docs/appearance/structured-data/product
- PageSpeed Insights: https://pagespeed.web.dev/

**Verification limitation:** this report does not claim to have tested a live checkout, created merchant accounts, obtained courier API credentials, or load-tested the hosting providers. Exact free-tier usage, transaction rates, merchant eligibility, and courier API access must be reconfirmed immediately before implementation. Competitor platform technologies are not asserted where they could not be verified from authoritative evidence.

---

## Handoff Context
<!-- Machine-readable summary for the next workflow step. Do not delete; the next prompt in the workflow reads this block. -->
- Stage: research
- App name: GoodDaze
- User level: C (in-between — knows HTML/CSS/JS, Django, Python, SQL, PostgreSQL)
- Target platform: web
- Budget: free only — $0/month for hosting and tools
- Timeline: as fast as possible (research to clarify realistic MVP timeline)
- AI in product scope: no (AI-assisted development only)
- Research status: Researched with sources; official documentation and pricing pages checked on 2026-10-24; no live integration tests, merchant onboarding, courier credential checks, or hosting reliability tests performed.
- Constraints:
  - Must use Django + PostgreSQL (agreed decision)
  - Must be free to host and run (agreed decision)
  - Admin panel must be usable by non-technical client (agreed decision)
  - Payment must support Philippine methods: GCash, bank transfer, COD (agreed decision)
  - Shipping: local PH couriers (J&T, LBC) and meetups (agreed decision)
  - No customer-facing AI features (agreed decision)
  - Client interview data available (see research request context)
- Decisions:
  - Custom Django build over Shopify/platforms (agreed decision)
  - Django + PostgreSQL + HTML/CSS/JS stack (agreed decision)
  - Frontend approach: Django templates + vanilla JS; add HTMX only for small dynamic interactions if needed (research recommendation)
  - E-commerce framework: custom modular Django application, not django-oscar/Saleor for the narrow MVP (research recommendation)
  - Hosting provider: no free provider verified as a safe permanent production choice for this exact combination; use a free tier for a demo/pilot only after persistence/backups are tested; negotiate paid hosting if reliability is required (research recommendation)
  - Payment integration: manual GCash/bank verification and COD for phase 1; PayMongo hosted links/API after merchant approval and server-side verification/webhook testing (research recommendation)
  - Admin panel approach: Django Admin with focused list displays, filters, inline variants, permissions, and optional theme after workflow testing (research recommendation)
- Open questions:
  - Product/variant count and stock update process
  - Merchant eligibility and willingness to use PayMongo
  - Existing COD/courier account and terms
  - Serviceable delivery areas and shipping fee policy
  - Meetup policy
  - Whether custom domain is required
  - Whether the client accepts a free-hosting pilot or requires production reliability/backups
  - Returns/exchanges and privacy/retention policy
  - Expected order volume and acceptable downtime
- Source files: research-request-GoodDaze.md → docs/research-GoodDaze.md
