# Technical Design Document: GoodDaze MVP

## Executive Summary

**System:** Good Daze E-Commerce Storefront & Order Management System  
**Version:** MVP 1.0  
**Architecture Pattern:** Custom Django Modular Monolith  
**Estimated Effort:** 2–4 weeks (11.5–22 working days for solo developer with AI assistance)[cite: 1, 2]  

---

## Architecture Overview

### High-Level Architecture

```mermaid
graph TB
    A[Mobile / Desktop Web Browsers] --> B[Django Web Application / WSGI]
    B --> C[Django Apps Layer]
    C --> D[PostgreSQL Database]
    C --> E[Cloudinary CDN]

    subgraph "Django Apps Layer"
        C1[storefront: Static pages, FAQ]
        C2[catalog: Products, Variants, Images]
        C3[cart: Session Cart]
        C4[orders: Checkout, Status, Snapshots]
        C5[admin: Customized Django Admin]
    end

    subgraph "Data Layer"
        D1[Primary Database: PostgreSQL]
        D2[Media Storage: Cloudinary Free Tier]
    end
```

### Tech Stack Decision

#### Core Stack
- **Framework:** Django (Current stable release)[cite: 2]
- **Frontend:** Django Templates + Semantic HTML5 + CSS3 + Vanilla JavaScript (Optional HTMX for micro-interactions)[cite: 1, 2]
- **Database:** PostgreSQL[cite: 1, 2]
- **Media Storage:** Cloudinary Free Tier (for product images persistence across redeployments)[cite: 1, 2]
- **Hosting / Runtime:** Free Tier Web Host (e.g., Render / Koyeb / Railway for pilot testing, with local backup workflow)[cite: 1, 2]

#### Why This Stack?
1. **Developer Familiarity:** Direct alignment with existing Python/Django/SQL skills, preventing friction or framework learning curve[cite: 1, 3].
2. **Built-in Security & Admin:** Includes CSRF protection, ORM parameterization, session management, and Django Admin out of the box[cite: 2].
3. **Zero-Cost Pilot:** Leverages free tier services (Cloudinary + free hosting pilot) to achieve a $0/month operational budget for launch[cite: 1, 2].

### Alternative Options Compared

| Layer | Option Recommended | Alternative 1 | Alternative 2 | Trade-offs / Justification |
|---|---|---|---|---|
| **Framework** | Custom Django Monolith | django-oscar | Saleor / React | Custom monolith provides total flexibility without Oscar's complex architecture or Saleor's GraphQL/Headless overhead[cite: 2]. |
| **Frontend** | Django Templates + Vanilla JS | Next.js / React | HTMX-heavy SPA | Avoids API duplication, CORS setup, and extra build pipelines; optimal for a 2–4 week timeline[cite: 2]. |
| **Media** | Cloudinary Free Tier | Host local filesystem | Cloudflare R2 | Ephemeral web host filesystems wipe uploaded images on restart/redeploy; Cloudinary guarantees image persistence[cite: 2]. |

---

## Project Setup Checklist

### Step 1: Account & Service Setup
- [ ] Create Cloudinary account (Free tier) for product image hosting[cite: 1, 2]
- [ ] Set up Git repository on GitHub/GitLab
- [ ] Create hosting account (Render/Koyeb) for staging/pilot deployment[cite: 1, 2]

### Step 2: AI Assistant Setup
- [ ] Configure Cursor / VS Code with AI extension (e.g., Claude Code, Copilot, or Cursor)
- [ ] Add `AGENTS.md` or repository rules defining the project stack (Django + PostgreSQL + vanilla JS)

### Step 3: Local Project Initialization
```bash
# Create project environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install core dependencies
pip install django psycopg2-binary cloudinary django-cloudinary-storage python-decouple

# Initialize Django Modular Monolith
django-admin startproject config .
python manage.py startapp catalog
python manage.py startapp cart
python manage.py startapp orders
python manage.py startapp storefront
```

---

## Database Schema & Data Models

Derived directly from PRD requirements to support variant stock tracking, guest checkout, price snapshots, and independent payment/fulfillment statuses[cite: 1].

```mermaid
erDiagram
    Category ||--o{ Product : contains
    Product ||--o{ ProductVariant : HAS
    Product ||--o{ ProductImage : HAS
    ProductVariant ||--o{ OrderItem : SNAPSHOTTED_IN
    Order ||--o{ OrderItem : CONTAINS

    Category {
        int id
        string name
        string slug
        boolean is_active
    }

    Product {
        int id
        string name
        string slug
        text description
        decimal base_price
        boolean is_published
        datetime created_at
    }

    ProductVariant {
        int id
        string sku
        string size
        string color
        decimal price_override
        int stock_quantity
        boolean is_active
    }

    ProductImage {
        int id
        string image_url
        string alt_text
        int sort_order
    }

    Order {
        int id
        string reference_number
        string customer_name
        string customer_phone
        string customer_email
        text delivery_address
        string fulfillment_method
        decimal shipping_fee
        decimal total_amount
        string order_status
        string payment_method
        string payment_status
        string tracking_number
        datetime created_at
    }

    OrderItem {
        int id
        string product_name_snapshot
        string variant_sku_snapshot
        string size_snapshot
        string color_snapshot
        decimal unit_price_snapshot
        int quantity
        decimal line_total
    }
```

### Key Database Models (Python Definition)

```python
# catalog/models.py
from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    base_price = models.DecimalField(max_digits=10, decimal_places=2) # Peso pricing
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    sku = models.CharField(max_length=50, unique=True)
    size = models.CharField(max_length=20)
    color = models.CharField(max_length=50, blank=True, default='')
    price_override = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('product', 'size', 'color')

    @property
    def price(self):
        return self.price_override if self.price_override is not None else self.product.base_price

# orders/models.py
import uuid
from django.db import models

class Order(models.Model):
    ORDER_STATUS = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    PAYMENT_STATUS = (
        ('unpaid', 'Unpaid'),
        ('awaiting_verification', 'Awaiting Verification'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )
    
    reference_number = models.CharField(max_length=32, unique=True, editable=False)
    customer_name = models.CharField(max_length=255)
    customer_phone = models.CharField(max_length=50)
    customer_email = models.EmailField(blank=True, default='')
    delivery_address = models.TextField()
    fulfillment_method = models.CharField(max_length=50) # 'courier' or 'meetup'
    shipping_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    order_status = models.CharField(max_length=30, choices=ORDER_STATUS, default='pending')
    payment_method = models.CharField(max_length=50) # 'cod', 'gcash', 'bank_transfer'
    payment_status = models.CharField(max_length=30, choices=PAYMENT_STATUS, default='unpaid')
    tracking_number = models.CharField(max_length=100, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"GD-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
```

---

## Feature Implementation Strategy

### 1. Catalog & Detail Pages (P0)
- **View:** Server-side rendered Django views (`ListView`, `DetailView`).
- **Optimization:** Prefetch variants and images using `prefetch_related('variants', 'images')` to eliminate N+1 database queries.
- **Variant Selector:** Vanilla JavaScript updates stock status UI dynamically based on the selected size/color combination.

### 2. Session Shopping Cart (P0)
- **Storage:** Session-based dictionary (`request.session['cart']`), mapping `variant_id` to `quantity`. No database record required for guest cart.
- **Validation:** On cart view render and checkout submit, re-query DB to verify `variant.stock_quantity >= cart_quantity`.

### 3. Atomic Guest Checkout & Stock Race Condition Prevention (P0)

To prevent two users from buying the last available stock simultaneously, order creation uses `select_for_update()` inside a `transaction.atomic()` block[cite: 1, 2]:

```python
# orders/services.py
from django.db import transaction
from catalog.models import ProductVariant
from orders.models import Order, OrderItem

def process_checkout(cart_data, customer_info):
    with transaction.atomic():
        # Lock variant rows for update to prevent overselling
        variant_ids = list(cart_data.keys())
        variants = ProductVariant.objects.select_for_update().filter(id__in=variant_ids)
        
        variant_map = {v.id: v for v in variants}
        order_items_to_create = []
        subtotal = 0

        for variant_id, qty in cart_data.items():
            variant = variant_map.get(int(variant_id))
            if not variant or variant.stock_quantity < qty:
                raise ValueError(f"Stock conflict for {variant.product.name} ({variant.size})")
            
            # Deduct stock immediately
            variant.stock_quantity -= qty
            variant.save()

            item_price = variant.price
            line_total = item_price * qty
            subtotal += line_total

            order_items_to_create.append({
                'variant': variant,
                'name': variant.product.name,
                'sku': variant.sku,
                'size': variant.size,
                'color': variant.color,
                'price': item_price,
                'qty': qty,
                'line_total': line_total
            })

        # Calculate final total
        shipping_fee = customer_info['shipping_fee']
        total_amount = subtotal + shipping_fee

        # Create Order
        order = Order.objects.create(
            customer_name=customer_info['name'],
            customer_phone=customer_info['phone'],
            delivery_address=customer_info['address'],
            fulfillment_method=customer_info['fulfillment_method'],
            shipping_fee=shipping_fee,
            total_amount=total_amount,
            payment_method=customer_info['payment_method'],
            payment_status='awaiting_verification' if customer_info['payment_method'] != 'cod' else 'unpaid'
        )

        # Create Order Items (Snapshots)
        for item in order_items_to_create:
            OrderItem.objects.create(
                order=order,
                variant=item['variant'],
                product_name_snapshot=item['name'],
                variant_sku_snapshot=item['sku'],
                size_snapshot=item['size'],
                color_snapshot=item['color'],
                unit_price_snapshot=item['price'],
                quantity=item['qty'],
                line_total=item['line_total']
            )

        return order
```

### 4. Admin Customization for Non-Technical Client (P0)
- **Inline Variants:** Edit variants (Sizes, Colors, Stock) directly under each Product page using `admin.StackedInline` or `TabularInline`.
- **Search & Filter:** Search orders by reference number, phone, or name. Filter by `payment_status`, `order_status`, and `fulfillment_method`.
- **Human Labels:** Custom action buttons for "Mark as Paid" and "Mark as Shipped" to avoid direct SQL manipulation.

---

## Security & Compliance Implementation

1. **HTTPS & Cookie Security:** Enforce `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`, and `SECURE_SSL_REDIRECT = True` in production[cite: 2].
2. **Environment Variables:** All secrets (`SECRET_KEY`, `DATABASE_URL`, Cloudinary credentials) loaded via `python-decouple` from `.env`. Zero secrets committed to Git[cite: 1, 2].
3. **Price Manipulation Defense:** Browser-submitted totals/prices are completely ignored. All totals and shipping fees are calculated server-side during checkout[cite: 1, 2].
4. **Order Status Privacy:** Order lookup route (`/order-status/`) requires exact `reference_number` + matching `customer_phone` to prevent enumeration attacks[cite: 1, 2].
5. **Data Protection:** No credit card numbers, CVVs, or payment PINs stored. Only delivery address and contact info retained for fulfillment[cite: 1, 2].

---

## AI Assistance Strategy

| Workflow Task | Tool Pattern | Example Prompt / Technique |
|---|---|---|
| Django Model & Migration Generation | AI Code Editor (Cursor / Copilot) | "Generate Django models for catalog and orders matching the schema in TechDesign, including unit tests for transaction handling." |
| Responsive Layout & UI Styling | AI UI Generator / v0 / Claude | "Design a mobile-first HTML/CSS product page using CSS variables, bold typography, and a streetwear aesthetic." |
| Test Case Generation | AI Agent | "Write Django TestCase covering concurrent checkout stock deduction and variant price snapshots." |

---

## Deployment & Production Plan

### Step 1: Managed Deployment Pipeline
1. Push code to GitHub (`main` branch).
2. Connect repository to hosting provider (Render/Koyeb).
3. Set build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput`.
4. Set release/migration command: `python manage.py migrate`.

### Step 2: Environment Variables
```env
DEBUG=False
SECRET_KEY=production-crypto-random-key
ALLOWED_HOSTS=gooddaze.onrender.com,gooddaze.ph
DATABASE_URL=postgres://user:password@host:5432/dbname
CLOUDINARY_URL=cloudinary://api_key:api_secret@cloud_name
```

### Step 3: Off-Host Backup Routine
Because free-tier PostgreSQL databases carry persistence risks, run a daily local backup script:
```bash
pg_dump -U [user] -h [host] -d [dbname] > backup_$(date +%Y%m%d).sql
```

---

## Real Cost Breakdown (Verified 2026-10)

| Service | Development | Pilot / Launch | Notes |
|---|---|---|---|
| **Django + Python** | $0 | $0 | Open-source[cite: 2] |
| **Hosting (Render/Koyeb)** | $0 | $0 | Free tier pilot (with documented backup protocol)[cite: 1, 2] |
| **PostgreSQL Database** | $0 | $0 | Free tier allocation[cite: 2] |
| **Cloudinary Media Storage** | $0 | $0 | Free 25 credits/month for product images[cite: 2] |
| **Custom Domain (.ph or .com)** | $0 | ~$10 - $35/yr | *Optional:* Free provider subdomain can be used initially[cite: 1, 2] |
| **Total Monthly Spend** | **$0.00** | **$0.00** | **100% within specified budget constraint**[cite: 1, 2] |

---

## Definition of Technical Success

The technical implementation is considered successful when:
1. A customer can browse products, select a size, add to cart, and complete checkout on a mobile device in under 2 minutes without errors[cite: 1].
2. Concurrent checkouts for the last item in stock never result in negative inventory[cite: 1, 2].
3. The store owner can log into Django Admin, view new orders, filter by unpaid status, verify payment, and update tracking numbers without developer intervention[cite: 1, 2].
4. Page load speed remains under 3 seconds on a 4G mobile connection in Metro Manila[cite: 1].
5. Monthly hosting and operational software costs remain exactly $0[cite: 1, 2].

---

## Final Artifact Instructions & Save Guidance

* **File Name:** `TechDesign-GoodDaze-MVP.md`
* **Target Path:** `docs/TechDesign-GoodDaze-MVP.md`

### Next Steps for Implementation (Part 4)
Save this document as `TechDesign-GoodDaze-MVP.md`. You are now ready to begin building your MVP! Open your coding workspace (e.g., Cursor, VS Code with Copilot, or CLI agent) and initialize the Django application using the setup commands provided above[cite: 1].

---

## Handoff Context
<!-- Machine-readable summary for the next workflow step. Do not delete; the next prompt in the workflow reads this block. -->
- Stage: tech_design
- App name: GoodDaze
- User level: C (in-between — knows HTML/CSS/JS, Django, Python, SQL, PostgreSQL)
- Target platform: web
- Budget: free only — $0/month for hosting and tools
- Timeline: 2–4 weeks
- AI in product scope: no (AI-assisted development only)
- Design status: Complete and aligned with PRD-GoodDaze-MVP.md and research-GoodDaze.md
- Constraints:
  - Custom Django Monolith stack (agreed decision)
  - PostgreSQL database (agreed decision)
  - Cloudinary for product image persistence (agreed decision)
  - Guest checkout with server-side price recalculation (agreed decision)
  - Atomic stock updates via `select_for_update()` (agreed decision)
- Decisions:
  - Architecture: Django templates + vanilla JS frontend + modular backend apps (catalog, cart, orders, storefront)
  - Security: CSRF protection, secure cookies, env var configuration, privacy-first order tracking
  - Backup: Daily off-host PostgreSQL dump script to mitigate free-tier database risks
- Source files: docs/PRD-GoodDaze-MVP.md → docs/TechDesign-GoodDaze-MVP.md
---

```json
{
  "schemaVersion": 1,
  "documentType": "tech_design",
  "appName": "GoodDaze",
  "oneLiner": "Technical Design for Good Daze custom Django e-commerce monolith",
  "targetUsers": "Filipino streetwear customers (18-35) and non-technical store admin",
  "phase": "Foundation",
  "stack": {
    "frontend": "Django Templates + Vanilla JavaScript + CSS3",
    "backend": "Django Monolith",
    "database": "PostgreSQL",
    "media": "Cloudinary Free Tier",
    "hosting": "Free Tier Web Host (Render/Koyeb pilot)"
  },
  "keyFeatures": [
    "Variant-level inventory control with atomic lock (select_for_update)",
    "Session-based guest cart and checkout",
    "Server-side price recalculation & snapshot storage",
    "Customized Django Admin with inline variant management",
    "Order status lookup with reference + phone verification"
  ],
  "estimatedTimeline": "2-4 weeks",
  "estimatedCost": "$0/month"
}
```