# Product Requirements Document: Good Daze MVP

## Overview

**Product Name:** Good Daze
**Problem Statement:** Good Daze, a Filipino streetwear/clothing brand, loses sales and burns hours daily answering repetitive DM inquiries on Facebook and TikTok about price, size, and availability — while tracking orders, stock, and payments manually across chat threads. They need their own e-commerce website where customers can browse, check availability, and order independently.
**MVP Goal:** Launch a functional online store that reduces the owner's manual order-processing workload by at least 50% and captures sales that were previously lost to slow DM responses or stock confusion.
**Target Launch:** 2–4 weeks from development start (research-validated estimate for a solo developer with AI assistance)

## Target Users

### Primary User Profile
**Who:** Existing and new Good Daze customers in the Philippines — mostly young adults (18–35) interested in streetwear/local clothing brands. They discover Good Daze through Facebook posts, TikTok videos, and word-of-mouth recommendations.
**Problem:** They want to buy Good Daze products but must DM the brand, wait for a response about price/size/availability, negotiate payment and shipping details, and hope nothing falls through the cracks. Many give up before completing a purchase.
**Current Solution:** Messaging the brand on Facebook Messenger or TikTok, waiting for manual replies, then coordinating payment (GCash screenshot, bank transfer) and shipping through chat.
**Why They'll Switch:** They can see everything — price, sizes, stock, photos, shipping info — on one page and order instantly without waiting for a reply. It's faster and feels more professional.

### User Persona: Maria
- **Demographics:** 24 years old, Metro Manila, office worker, active on social media
- **Tech Level:** Intermediate — comfortable shopping online (Shopee, Lazada) and paying via GCash
- **Goals:** Find a specific Good Daze design in her size, confirm it's available, order it, pay via GCash, and receive it within the week
- **Frustrations:** Sends a DM asking "available pa ba 'to in size M?" and waits hours or a full day for a reply. By then she's either forgotten or bought something else. Sometimes told a size is available, pays, then learns it's actually sold out.

### Secondary User: Good Daze Owner (Admin)
- **Demographics:** The brand owner who currently manages everything manually
- **Tech Level:** Beginner — comfortable with social media but not web development
- **Goals:** Manage products, stock, orders, and payments from one dashboard without technical help
- **Frustrations:** Spends hours daily answering the same questions, manually checking stock, confirming payments, and coordinating shipping. No time left for designing new products or growing the brand.

## User Journey

### The Story

**Discovery → Browse → Order → Receive**

1. Maria sees a Good Daze product photo on TikTok or Facebook
2. She taps the link in the bio/post → lands on the Good Daze website
3. She browses the catalog, finds the design she liked
4. She checks the product page: sees price (₱), available sizes, colors, stock status, measurements, and multiple product photos
5. She selects her size and adds it to cart
6. She proceeds to checkout (no account needed), enters her name, phone, address, and picks a payment method (GCash) and shipping method (J&T)
7. She sees the order total including shipping, confirms the order
8. She receives an order reference number and clear next steps ("Send your GCash payment to this number, include your order reference")
9. She pays via GCash and the owner verifies the payment in the admin panel
10. The owner updates the order status; Maria can check her order status using her order reference number
11. The owner ships the item; Maria receives it

### Key Touchpoints
1. **Discovery:** Social media link → Good Daze website (mobile browser)
2. **First Contact:** Homepage with featured products, clean streetwear aesthetic
3. **Browsing:** Category pages and product detail pages with all info visible
4. **Purchase:** Cart → guest checkout → order confirmation with reference number
5. **Post-Purchase:** Order status lookup page; owner manages everything from Django Admin

## MVP Features

### Core Features (Must Have)

#### 1. Mobile-Responsive Product Catalog with Categories
- **Description:** A browsable catalog organized by categories (e.g., T-shirts, Hoodies, Accessories). Homepage displays featured/new products in a grid layout. Each product shows a thumbnail, name, and price.
- **User Value:** Customers can discover and browse products independently instead of asking "what's available?" via DM
- **Success Criteria:**
  - Products display correctly on mobile screens (320px–428px width)
  - Categories are navigable with clear labels
  - Product grid loads within 3 seconds on a 4G connection
  - Homepage shows at least featured/newest products
- **Priority:** Critical (P0)

#### 2. Product Detail Pages
- **Description:** Each product has a dedicated page showing: multiple product photos, name, description, price (₱), available sizes and colors, stock status per variant (in stock / low stock / out of stock), and material/fit information.
- **User Value:** Answers 90% of the repetitive DM questions (price, size, availability) without the customer needing to message anyone
- **Success Criteria:**
  - All product information is visible without scrolling past the fold on desktop; organized clearly on mobile
  - Out-of-stock variants show as unavailable and cannot be added to cart
  - Product photos can be viewed at a reasonable size
  - Price displays in Philippine Peso (₱)
- **Priority:** Critical (P0)

#### 3. Variant-Level Inventory Management
- **Description:** Each product has variants (size × color combinations), each with its own SKU, stock quantity, and optional price override. Stock is tracked per variant and enforced at checkout.
- **User Value:** Prevents the "I paid but it's actually sold out" scenario that frustrates customers
- **Success Criteria:**
  - Each size/color combo has independent stock tracking
  - Stock quantity decreases when an order is confirmed
  - Stock is restored when an order is cancelled
  - Two simultaneous checkouts for the last item cannot both succeed (race condition handled via `select_for_update()`)
  - Server-side validation prevents ordering more than available stock
- **Priority:** Critical (P0)

#### 4. Shopping Cart
- **Description:** A guest cart (session-based, no account required) where customers can add items, adjust quantities, remove items, and see a running subtotal before proceeding to checkout.
- **User Value:** Customers can review their selections and total before committing, just like any modern online store they're used to (Shopee, Lazada)
- **Success Criteria:**
  - Users can add, update quantity, and remove items
  - Cart persists during the browser session
  - Cart displays item name, variant (size/color), quantity, unit price, and line total
  - Cart validates stock availability before proceeding to checkout
- **Priority:** Critical (P0)

#### 5. Guest Checkout
- **Description:** A checkout flow that collects: customer name, phone number, email (optional), complete delivery address (street, barangay, city/municipality, province, zip code), fulfillment method (courier or meetup), and payment method (COD, GCash manual transfer, bank transfer). No account registration required.
- **User Value:** Zero friction — customers can order without creating an account, just like sending a DM but faster and more organized
- **Success Criteria:**
  - Checkout completes without requiring account creation
  - All required fields are validated server-side
  - Server recalculates prices and totals (never trusts browser-submitted prices)
  - Shipping fee is displayed before order submission
  - Order creation and stock deduction happen in a database transaction
  - Refreshing or resubmitting does not create duplicate orders
- **Priority:** Critical (P0)

#### 6. Order Creation & Confirmation
- **Description:** After successful checkout, the system creates an order with a unique, human-readable reference number (e.g., GD-20261024-001) and displays a confirmation page with: order reference, items ordered, total, payment instructions, and clear next steps.
- **User Value:** Replaces the "did you receive my order?" uncertainty. Both customer and owner can refer to the same order number.
- **Success Criteria:**
  - Unique order reference number generated for every order
  - Confirmation page displays complete order summary
  - Payment instructions are clear and specific to the chosen payment method
  - Order items store price snapshots (changing a product's price later doesn't affect existing orders)
- **Priority:** Critical (P0)

#### 7. Payment Method Support (Phase 1: Manual)
- **Description:** Support three payment methods: Cash on Delivery (COD), manual GCash transfer (customer sends to merchant's GCash, includes order reference), and bank transfer. Payment status is tracked separately from order status: `unpaid`, `awaiting_verification`, `paid`, `failed`, `refunded`.
- **User Value:** Customers can pay using the methods they already know and trust
- **Success Criteria:**
  - Checkout shows appropriate instructions per payment method
  - COD orders remain `unpaid` until collection is confirmed by admin
  - GCash/bank transfer orders can be set to `awaiting_verification` when customer claims payment
  - Admin verifies payment against actual GCash/bank transaction history (not just a screenshot)
  - Payment status and order/fulfillment status are independent
- **Priority:** Critical (P0)

#### 8. Shipping & Meetup Selection
- **Description:** At checkout, customers select a fulfillment method: courier delivery (with area-based or fixed shipping fee) or meetup (with agreed location details). Shipping fee is calculated and shown before order submission.
- **User Value:** Customers know the total cost upfront, including shipping — no surprise fees after ordering
- **Success Criteria:**
  - Fulfillment method selection is part of checkout
  - Shipping fee displays before order confirmation
  - Order stores: fulfillment method, shipping fee, courier name, tracking number (added by admin later), and meetup details if applicable
  - Shipping fee is preserved as a snapshot on the order
- **Priority:** Critical (P0)

#### 9. Order Status Lookup
- **Description:** A public page where customers can enter their order reference number (and phone number or email for basic verification) to check their order's current status, payment status, and tracking number if available.
- **User Value:** Eliminates "where's my order?" DMs — customers can self-serve
- **Success Criteria:**
  - Lookup works with order reference number
  - Displays: order status, payment status, items, total, tracking number (if available)
  - Does not expose sensitive information or allow enumeration of other orders
  - Uses unguessable order references (not sequential integers)
- **Priority:** Critical (P0)

#### 10. Admin Panel (Django Admin, Customized)
- **Description:** A customized Django Admin interface where the owner can: add/edit products and variants (with inline size/color/stock editing), view and manage orders (filter by status, payment, date), update payment and fulfillment status, add tracking numbers, and see low-stock warnings.
- **User Value:** The owner's single dashboard replacing fragmented DM/spreadsheet management
- **Success Criteria:**
  - Owner can add a new product with variants in under 5 minutes
  - Owner can update stock quantities without technical assistance
  - Order list shows: order number, date, customer name, total, payment status, fulfillment method, order status
  - Orders can be filtered by: status, payment status, fulfillment method, date range
  - Search works by: order number, customer name, phone number
  - Variant editing is inline under each product
  - Human-readable labels (not internal field names)
  - Staff permissions are restricted to minimum needed (not superuser)
- **Priority:** Critical (P0)

#### 11. Static Content Pages
- **Description:** Informational pages: FAQ (shipping times, payment methods, order process, size info), Shipping & Returns policy, About Good Daze (brand story), and Contact page.
- **User Value:** Answers common pre-purchase and post-purchase questions, reducing DM volume and building brand trust
- **Success Criteria:**
  - All policy pages are accessible from the site navigation/footer
  - Content is accurate and reflects actual business policies (determined with client)
  - FAQ addresses the most common DM questions identified in the client interview
  - Contact page provides at least one way to reach the brand
- **Priority:** Critical (P0)

### Nice to Have (If Time Allows)
- **Order confirmation email:** Reduces uncertainty if email delivery is reliable on the hosting platform
- **Low-stock warning in admin:** Alert when variant stock drops below a configurable threshold
- **Basic SEO metadata:** Title tags, meta descriptions, Open Graph tags for social sharing
- **XML sitemap and robots.txt:** For search engine discoverability

## Out of Scope (Not in MVP)

| Feature | Why Wait | Planned For |
|---------|----------|-------------|
| Product search bar | Catalog is small enough to browse initially | Version 2 |
| Product filtering (size, color, category) | Categories handle basic organization for now | Version 2 |
| "New arrivals" / "Latest drop" section | Can be approximated with a featured category initially | Version 2 |
| Social media links | Can be added to footer/header easily later | Version 2 |
| Size guide / measurement chart | Product descriptions can include basic sizing info for now | Version 2 |
| Related products / recommendations | Not a core pain point; requires more products | Version 2 |
| Newsletter signup | No email marketing infrastructure at $0 budget | Version 2 |
| PayMongo integrated checkout | Requires merchant account approval and webhook implementation | Phase 2 |
| Customer accounts & order history | Guest checkout is sufficient for launch | Version 2 |
| Discount codes / bundles | Not needed until baseline ordering works | Version 2 |
| Courier API / live shipping rates | Requires courier contract and API access verification | Version 2 |
| Automated tracking updates | Requires courier API integration | Version 2 |
| Customer-facing AI features | Explicitly excluded from scope | Not planned |
| Wishlist / reviews / loyalty program | Nice-to-have, not core pain points | Version 3+ |

*Why we're waiting: Keeps MVP focused on solving the core problem — moving from DM-based sales to self-service ordering — in 2–4 weeks.*

## Success Metrics

### Primary Metrics
1. **Completed orders per week:** Target 5+ orders/week through the website within the first month
   - How to measure: Admin order count by status `completed`
   - Why it matters: Proves the site converts visitors into buyers

2. **Reduction in repetitive DM inquiries:** Target 50% reduction in "what's the price / available ba?" messages within 2 weeks of launch
   - How to measure: Client's qualitative assessment and DM volume comparison
   - Why it matters: This is the client's biggest daily pain point

### Secondary Metrics
- **Client time saved:** Fewer hours spent on manual order coordination (qualitative)
- **Order completion rate:** Orders that reach `completed` status vs. total orders created
- **Revenue through website:** Total sales value processed through the site
- **Zero stock errors:** No overselling incidents in the first month

## UI/UX Direction

**Design Feel:** Clean, professional, streetwear-inspired

**Visual Principles:**
1. **Clean and minimal:** White/light backgrounds with bold typography — let the product photos be the hero. No visual clutter.
2. **Streetwear identity:** Dark accent colors, strong typographic hierarchy, urban-modern aesthetic that matches the Good Daze brand personality.
3. **Mobile-first confidence:** Large tap targets, clear CTAs, fast-loading product images. The experience should feel as smooth as Shopee or Lazada on a phone.

**Key Screens:**

1. **Homepage**
   - Purpose: First impression and product discovery
   - Key Elements: Hero banner/brand statement, featured products grid, category navigation, footer with links to policies/about/contact
   - User Actions: Browse featured items, navigate to categories, tap a product

2. **Category Page**
   - Purpose: Browse products within a collection
   - Key Elements: Category name, product grid (thumbnail, name, price), breadcrumb navigation
   - User Actions: Browse products, tap to view details

3. **Product Detail Page**
   - Purpose: Full product information and purchase decision
   - Key Elements: Product photos, name, price (₱), size/color selector, stock status, description, material/fit info, "Add to Cart" button
   - User Actions: Select variant, add to cart

4. **Shopping Cart**
   - Purpose: Review selections before checkout
   - Key Elements: Item list with variants, quantities, line totals, subtotal, "Proceed to Checkout" button
   - User Actions: Adjust quantities, remove items, proceed to checkout

5. **Checkout Page**
   - Purpose: Complete the order
   - Key Elements: Contact info form, delivery address form, fulfillment method selector, payment method selector, order summary with shipping fee, total, "Place Order" button
   - User Actions: Fill in details, select options, confirm order

6. **Order Confirmation Page**
   - Purpose: Confirm order success and provide next steps
   - Key Elements: Order reference number, order summary, payment instructions specific to chosen method, "Check Order Status" link
   - User Actions: Note order reference, follow payment instructions

7. **Order Status Lookup Page**
   - Purpose: Self-service order tracking
   - Key Elements: Order reference input, order details display (status, payment, items, tracking number)
   - User Actions: Enter order reference, view status

8. **FAQ / Policies / About / Contact Pages**
   - Purpose: Answer common questions and build brand trust
   - Key Elements: Organized Q&A, policy details, brand story, contact information
   - User Actions: Read information, use contact details

### Design Principles
- **Mobile-first:** Design for 360px–428px screens first, then scale up to desktop
- **Product photos are king:** Large, high-quality images; everything else supports the product
- **Clarity over cleverness:** Clear labels, obvious buttons, straightforward navigation
- **Consistent spacing and typography:** Use a design token system for consistent visual rhythm
- **Fast and lightweight:** Optimize images, minimize JS, prioritize perceived performance

## Technical Considerations

**Platform:** Web (Django monolith)
**Responsive:** Yes, mobile-first
**Performance Goals:**
- Page load: < 3 seconds on 4G mobile
- Server response: < 500ms for product pages
- Product images: optimized and lazy-loaded
- Works on 3-year-old Android devices

**Browser/Device Support:**
- Chrome, Safari, Firefox, Samsung Internet (latest 2 versions)
- iOS 14+, Android 10+
- Primary target: mobile browsers (70%+ of expected traffic)

**Security/Privacy:**
- HTTPS required for all production traffic
- `DEBUG = False` in production; secrets in environment variables
- CSRF protection on all state-changing forms
- Server-side validation for all prices, quantities, and stock
- No storage of card numbers, CVV, wallet passwords, or bank credentials
- Payment verification against actual provider transaction history, not screenshots alone
- Unguessable order references (not sequential IDs)
- Staff authentication with least-privilege permissions
- `manage.py check --deploy` before launch
- Privacy notice disclosing data collected and retention
- Database backups stored off-host and tested

**Scalability:** Low initial volume expected (5–20 orders/week). Architecture should handle 10x growth without rearchitecting, but premature optimization (Redis, Celery, microservices) is excluded.

## AI / Automation Scope

**Product AI:** None — no customer-facing AI features in the product.
**Development AI:** AI tools assist the developer with code generation, testing, review, and documentation. No customer data is sent to AI services. No real credentials or production data used in AI prompts.

## Quality Standards

**Code Quality:**
- Use Django's type hints where practical
- Handle errors explicitly — especially in checkout, payment status, and stock operations
- Test critical paths: checkout flow, stock deduction/restore, concurrent access, payment status transitions
- Use Django's ORM and form validation; no raw SQL from untrusted input

**Design Quality:**
- Consistent colors, spacing, and typography via CSS custom properties / design tokens
- Test on iPhone SE (small screen) and a mid-range Android device
- Check contrast ratios for text readability (WCAG 2.1 AA minimum)
- No placeholder content ("Lorem ipsum", sample images) in production

**What This Project Will NOT Accept:**
- Placeholder content at launch — all product info must be real
- Broken features — everything listed works end-to-end or isn't included
- Skipping mobile testing (this is a mobile-first store)
- Trusting client-side validation alone for prices, stock, or totals
- Treating uploaded payment screenshots as proof of payment

## Budget & Constraints

**Development Budget:** $0 — developer's own time + existing tools
**Monthly Operating:** $0 target for pilot; reliable production hosting may require a small paid budget (research found no free tier that guarantees persistent PostgreSQL + backups indefinitely)
**Unavoidable Costs:**
- Custom domain registration (if required; provider subdomain is free alternative)
- Payment gateway transaction fees (on successful transactions only)
- Courier shipping fees (paid per shipment by business/customer)

**Timeline:** 2–4 weeks (11.5–22 working days per research estimate)
**Team:** Solo developer with AI-assisted development

## Constraints & Requirements

### Constraints
- **Budget:** $0/month for hosting and tools (transaction-based payment/shipping costs accepted)
- **Timeline:** 2–4 weeks to functional MVP
- **Resources:** Solo developer (HTML/CSS/JS, Django, Python, SQL, PostgreSQL)
- **Technical:** Django + PostgreSQL required; no separate frontend framework; Django templates + vanilla JS
- **Hosting:** Free tier for pilot/demo; acknowledge reliability limitations; maintain off-host backups
- **Payment:** Phase 1 is manual (COD, GCash manual, bank transfer); PayMongo integration deferred to Phase 2
- **Shipping:** Manual courier coordination; no courier API integration in MVP
- **Admin user:** Non-technical — admin interface must be simple and well-labeled

### Assumptions
- The client has 10–50 active products with 3–6 size variants each
- Most customers are in Metro Manila and nearby provinces
- Order volume will start low (5–20 orders/week) and grow gradually
- The client can verify GCash/bank payments against their actual transaction records
- Product photography already exists (the client currently posts product photos on social media)
- The client is willing to learn basic admin operations with a one-page guide

### Open Questions (To Resolve with Client Before Finalizing)
- Exact product/variant count and current stock tracking method
- Whether the client has or can get a PayMongo merchant account
- Existing courier account (J&T, LBC) and COD terms
- Serviceable delivery areas and exact shipping fee structure (fixed, zone-based, or quoted)
- Meetup locations, schedule, and payment rules
- Whether a custom domain is required or a provider subdomain is acceptable
- Whether the client accepts free-hosting risks for a pilot or needs guaranteed uptime
- Returns/exchange policy details
- Expected order volume and acceptable downtime tolerance
- Privacy notice and data retention preferences

### Dependencies
- Client provides: product photos, descriptions, prices, size info, shipping policy, payment details
- Client confirms: shipping areas, courier terms, meetup rules, return policy
- Free hosting provider: must be selected and tested before launch
- Image hosting: Cloudinary free tier (recommended by research) must be set up

## Risk Mitigation

| Risk | Impact | Mitigation Strategy |
|------|--------|-------------------|
| Free hosting goes down or data is lost | High | Maintain tested off-host database backups; document migration path to paid hosting |
| Client can't manage admin panel | High | Create a one-page visual operating guide; simplify admin with clear labels and filters; provide initial training session |
| Overselling (stock race condition) | High | Use `select_for_update()` and database transactions; server-side stock validation; test concurrent checkout |
| Payment fraud (fake GCash screenshots) | Medium | Admin verifies against actual GCash/bank transaction history; never mark paid from screenshot alone |
| Slow page load on mobile | Medium | Optimize images (Cloudinary transforms), lazy loading, minimal JS, test on 4G |
| Timeline overrun | Medium | Strict MVP scope; cut nice-to-haves aggressively; ship working subset if needed |
| Low adoption by customers | Medium | Client promotes website link on all social media; website URL in bio/posts; clear value prop vs. DM ordering |

## MVP Completion Checklist

### Development Complete
- [ ] All 11 core features (P0) are functional
- [ ] Basic error handling for all user-facing forms
- [ ] Responsive on mobile (360px+) and desktop
- [ ] Tested on Chrome and Safari mobile

### Quality Verified
- [ ] Cannot order more than available stock
- [ ] Concurrent checkout for last item doesn't oversell
- [ ] Refreshing checkout doesn't create duplicate orders
- [ ] Price changes don't affect historical orders
- [ ] Cancelled orders restore stock exactly once
- [ ] Payment screenshot alone cannot mark order as paid
- [ ] COD orders remain unpaid until confirmed
- [ ] Staff permissions are restricted appropriately

### Launch Ready
- [ ] `DEBUG = False`, `SECRET_KEY` secured, `ALLOWED_HOSTS` set
- [ ] `manage.py check --deploy` warnings resolved
- [ ] HTTPS enabled
- [ ] Database backup taken and restore tested
- [ ] Product images persist across redeployment
- [ ] Real product data loaded (no placeholder content)
- [ ] Policy pages (FAQ, shipping, returns, privacy) have real content
- [ ] One-page admin operating guide created for client

### Go-Live
- [ ] Client walkthrough completed (add product, update stock, process order)
- [ ] 3–5 test orders placed end-to-end (including payment verification)
- [ ] Mobile checkout tested on a real phone with a slow connection
- [ ] Social media updated with website link

## Next Steps

1. **Immediate:** Review and approve this PRD
2. **Next:** Create Technical Design Document (Part 3)
3. **Then:** Set up development environment (Django project, PostgreSQL, Git)
4. **Build:** Implement MVP features with AI-assisted development
5. **Test:** End-to-end testing with client, 3–5 test orders
6. **Launch:** Deploy, client training, go live with social media promotion

---
*Created: 2026-10-24*
*Status: Draft — Ready for Technical Design*

---
## Handoff Context
<!-- Machine-readable summary for the next workflow step. Do not delete; the next prompt in the workflow reads this block. -->
- Stage: prd
- App name: GoodDaze
- User level: C (in-between — knows HTML/CSS/JS, Django, Python, SQL, PostgreSQL)
- Target platform: web
- Budget: free only — $0/month for hosting and tools
- Timeline: 2–4 weeks (research-validated MVP estimate)
- AI in product scope: no (AI-assisted development only)
- Research status: Researched with sources; official documentation and pricing pages checked on 2026-10-24; no live integration tests performed
- Constraints:
  - Must use Django + PostgreSQL (agreed decision)
  - Must be free to host and run — pilot with acknowledged free-tier limitations (agreed decision)
  - Admin panel must be usable by non-technical client (agreed decision)
  - Payment: COD, manual GCash, bank transfer for Phase 1; PayMongo deferred to Phase 2 (agreed decision)
  - Shipping: manual courier coordination (J&T, LBC) and meetups; no courier API in MVP (agreed decision)
  - No customer-facing AI features (agreed decision)
  - Mobile-first responsive design (agreed decision)
  - Guest checkout only — no customer accounts in MVP (agreed decision)
  - Design vibe: clean, professional, streetwear-inspired (agreed decision)
- Decisions:
  - Custom Django modular monolith (catalog, cart, orders, storefront apps) (agreed decision)
  - Django + PostgreSQL + HTML/CSS/JS + Django templates + vanilla JS (agreed decision)
  - Frontend: Django templates + vanilla JS; HTMX optional for small interactions (research recommendation, accepted)
  - Hosting: free tier for pilot; reliability limitations disclosed; off-host backups required (agreed decision)
  - Image hosting: Cloudinary free tier (research recommendation)
  - Admin: Django Admin with inline variants, filters, human-readable labels, staff permissions (research recommendation, accepted)
  - Payment statuses separate from order statuses (research recommendation, accepted)
  - Order references: unguessable, human-readable format (agreed decision)
- Open questions:
  - Product/variant count and current stock tracking method
  - PayMongo merchant account eligibility
  - Existing courier account and COD terms
  - Serviceable delivery areas and shipping fee structure
  - Meetup policy details
  - Custom domain vs. provider subdomain
  - Free-hosting pilot acceptance vs. paid hosting requirement
  - Returns/exchange policy specifics
  - Expected order volume and acceptable downtime
  - Privacy notice and data retention preferences
- Source files: docs/research-GoodDaze.md → docs/PRD-GoodDaze-MVP.md
---

```json
{
  "schemaVersion": 1,
  "documentType": "prd",
  "appName": "GoodDaze",
  "oneLiner": "E-commerce website for a Filipino streetwear brand replacing manual Facebook/TikTok DM sales with self-service online ordering",
  "targetUsers": "Filipino streetwear customers (18-35) discovering Good Daze through social media, plus the brand owner as admin",
  "phase": "Foundation",
  "mustHave": [
    "Mobile-responsive product catalog with categories",
    "Product detail pages with photos, sizes, colors, price, stock status",
    "Variant-level inventory management (size × color with stock tracking)",
    "Guest shopping cart",
    "Guest checkout with address, fulfillment, and payment method selection",
    "Order creation with unique reference number and confirmation page",
    "Payment support: COD, manual GCash, bank transfer with separate payment status tracking",
    "Shipping and meetup selection with fee display",
    "Order status lookup by reference number",
    "Customized Django Admin for product, stock, and order management",
    "Static pages: FAQ, Shipping and Returns, About, Contact"
  ],
  "niceToHave": [
    "Order confirmation email",
    "Low-stock warning in admin",
    "Basic SEO metadata and Open Graph tags",
    "XML sitemap and robots.txt"
  ],
  "notInMvp": [
    "Product search bar",
    "Product filtering by size, color, category",
    "New arrivals / Latest drop section",
    "Social media links integration",
    "Size guide / measurement chart page",
    "Related products / recommendations",
    "Newsletter signup",
    "PayMongo integrated checkout",
    "Customer accounts and order history",
    "Discount codes and bundles",
    "Courier API and live shipping rates",
    "Automated tracking updates",
    "Customer-facing AI features",
    "Wishlist, reviews, loyalty program"
  ],
  "successMetrics": [
    "5+ completed orders per week through website within first month",
    "50% reduction in repetitive DM inquiries within 2 weeks of launch",
    "Zero overselling incidents in first month",
    "Client reports meaningful time savings on order management"
  ]
}
```
