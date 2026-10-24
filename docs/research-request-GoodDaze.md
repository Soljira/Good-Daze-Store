## Deep Research Request: Good Daze E-Commerce Website

<context>
I'm building a custom e-commerce website for "Good Daze," a Filipino clothing brand currently selling manually through Facebook and TikTok DMs. I have intermediate technical knowledge and need research that balances practical guidance with technical depth.

**My Skills:** HTML, CSS, JavaScript, Django, Python, SQL, PostgreSQL
**Learning Preference:** Willing to learn new tools, but prefer familiar stack (Django ecosystem) unless something else is clearly better for this use case
**Budget:** Free only — no monthly hosting/tool costs
**Timeline:** As fast as possible (originally 2 days, but research should clarify realistic MVP timeline)
**AI Scope:** AI-assisted development only — no customer-facing AI features

**Client Context (Philippines-based clothing brand):**
- Currently sells via Facebook/TikTok — customers DM to ask price, size, availability, then order through chat
- Pain points: repetitive inquiries, manual stock tracking, slow response = lost sales, no centralized system
- Client will manage the site themselves — needs beginner-friendly admin
- Payment methods likely: GCash, bank transfer, COD
- Shipping: local couriers (J&T, LBC, etc.) and meetups
- Success = more sales, more completed orders, fewer repetitive inquiries, professional brand image
</context>

<instructions>
### Core Questions:

**Architecture & Stack Decisions:**
1. What is the best Django e-commerce approach for this project? Compare: building from scratch with Django, using django-oscar, using Saleor, using django-shop, or other Django-based e-commerce frameworks. Evaluate setup complexity, customization flexibility, admin UX, and maintenance burden.
2. What is the recommended database setup for a small clothing e-commerce site on PostgreSQL? Schema patterns for products with multiple sizes/variants, inventory tracking, and order management.
3. What frontend approach works best with Django for a modern-looking e-commerce site? Compare: Django templates + HTMX, Django + vanilla JS, Django REST Framework + separate frontend (React/Vue). Consider my skill level and timeline.
4. What is the realistic minimum timeline for an MVP with: product catalog, cart, checkout, order management, and admin panel — for a developer at my skill level using Django?

**Philippines-Specific E-Commerce:**
5. What are the best free or very low-cost payment gateway integrations available in the Philippines? Research: PayMongo, GCash API, Dragonpay, manual payment confirmation workflows. Compare fees, setup complexity, and Django integration availability.
6. How do Philippine clothing e-commerce sites handle shipping integration? Research courier APIs (J&T, LBC, Flash Express), shipping fee calculators, and whether manual shipping coordination is acceptable for MVP.
7. What are common checkout flows for small PH e-commerce businesses? Do most use online payment gateways, or manual payment confirmation (screenshot of GCash payment, etc.)?

**Free Hosting & Deployment:**
8. What are the best free hosting options for a Django + PostgreSQL application in 2026? Compare: Railway free tier, Render free tier, PythonAnywhere, Fly.io, Vercel (with Django), Koyeb, and others. Evaluate: PostgreSQL availability, storage limits, sleep/cold-start behavior, bandwidth, custom domain support, and SSL.
9. What are the best free options for product image hosting/CDN? Research: Cloudinary free tier, ImgBB, S3-compatible free tiers (Backblaze B2, Cloudflare R2), and serving images directly from the hosting platform.
10. What is the simplest deployment pipeline for a solo developer? Git push deploy vs. Docker vs. manual deployment.

**Admin Panel & Client Usability:**
11. How can Django Admin be customized to be beginner-friendly for a non-technical clothing store owner? Research: django-jazzmin, django-grappelli, django-unfold, or building a custom admin dashboard. The client needs to easily: add/edit products and variants (sizes, colors), update stock quantities, view and manage orders, and update prices.
12. Are there any Django admin dashboard templates or packages specifically good for e-commerce order management?

**MVP Feature Prioritization:**
13. For a clothing e-commerce MVP replacing Facebook/TikTok DM sales, what is the absolute minimum feature set vs. nice-to-have features? Consider the client's specific pain points: repetitive inquiries (needs visible product info), stock tracking errors (needs inventory management), lost sales from slow responses (needs self-service ordering).

**Security & Best Practices:**
14. What are the essential security measures for a small Django e-commerce site handling customer data and orders (not storing credit cards directly)?
15. What SEO and performance best practices should be implemented from day one for a Philippine clothing e-commerce site?

**Competitor & Market Research:**
16. What do successful small Filipino clothing brand websites look like? Find 3-5 examples of small PH clothing brands with their own websites (not just Shopee/Lazada stores). What features do they have? What platforms did they build on?
17. Why do some small PH clothing brands choose custom websites over Shopify/Shopee/Lazada? What are the real trade-offs?

### Research Areas:
- Market validation and competitor analysis (Philippine clothing e-commerce landscape)
- Technical approach recommendations (Django e-commerce stack)
- MVP development strategy with AI-assisted development
- No-code vs low-code vs full-code trade-offs (specifically: why not just use Shopify?)
- Free hosting and deployment options for Django
- Philippine payment and shipping integration
- Admin panel usability for non-technical users
- Learning resources for required technologies

### Specific Focus:
- Implementation complexity with each approach
- Time to market with different tools
- Cost comparison (development and running costs — must be free or near-free)
- Skill requirements and learning curves relative to HTML/CSS/JS/Django/Python/SQL knowledge

### Required Deliverables:
1. **Competitor Analysis** — 3-5 small PH clothing brand websites with features, platform, and UX observations
2. **Django E-Commerce Framework Comparison** — Table comparing django-oscar, Saleor, building from scratch, etc.
3. **Tech Stack Recommendation** — Recommended stack with alternatives, justified for this specific project
4. **Feature Matrix** — MVP must-haves vs. nice-to-haves vs. future features, prioritized against client pain points
5. **PH Payment & Shipping Guide** — Payment gateways and shipping options available in the Philippines, with fees and Django integration info
6. **Free Hosting Comparison** — Table comparing free hosting options for Django + PostgreSQL
7. **Development Roadmap** — Realistic timeline with phases, considering developer skill level
8. **Admin Panel Strategy** — How to make Django admin client-friendly
9. **Budget Breakdown** — All costs (should be $0/month for MVP, note any unavoidable costs)
10. **Learning Resources** — Prioritized tutorials, docs, and references for the specific tools recommended
</instructions>

<output_format>
- Assume basic-to-intermediate programming knowledge; explain advanced Django or e-commerce concepts when introduced
- **Include source URLs with access dates** for all recommendations, tools, pricing, and platform comparisons
- Use tables for comparisons (frameworks, hosting, payment gateways, etc.)
- **Note any conflicting information** between sources — especially around free tier limits, payment gateway availability in PH, and framework maturity
- Provide pros/cons for every major decision point
- Clearly distinguish between "verified from official docs" and "community/anecdotal information"
- For pricing, free tier limits, and API availability — say "verify current docs" and provide the URL to check
- Produce findings as `research-GoodDaze.md` (final project path: `docs/research-GoodDaze.md`), separate from this research request.
- Begin the findings with **Research status: Researched with sources / Partial research / Not researched — unverified hypotheses**, choosing the status that reflects work actually performed.
- If browsing is unavailable, say so. Offer clearly labeled hypotheses and unanswered questions; do not invent citations, access dates, current prices, or research results. Record any decisions still requiring sourced research.
- End the findings with this filled Handoff Context so Part 2 works in a fresh chat. Preserve user-provided constraints and distinguish agreed decisions from research recommendations.
- After the saved findings, outside the document, tell the user: "Save research-GoodDaze.md. Next, paste the complete part2-prd-mvp.md prompt into a chat and attach these findings. You may use a new chat; no earlier conversation is required."

Use this Handoff Context at the end of the findings:

```
## Handoff Context
<!-- Machine-readable summary for the next workflow step. Do not delete; the next prompt in the workflow reads this block. -->
- Stage: research
- App name: GoodDaze
- User level: C (in-between — knows HTML/CSS/JS, Django, Python, SQL, PostgreSQL)
- Target platform: web
- Budget: free only — $0/month for hosting and tools
- Timeline: as fast as possible (research to clarify realistic MVP timeline)
- AI in product scope: no (AI-assisted development only)
- Research status: [actual research status and limitations]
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
  - Frontend approach: [research recommendation]
  - E-commerce framework: [research recommendation]
  - Hosting provider: [research recommendation]
  - Payment integration: [research recommendation]
  - Admin panel approach: [research recommendation]
- Open questions: [unresolved questions from research, or none]
- Source files: research-request-GoodDaze.md → docs/research-GoodDaze.md
```
</output_format>
