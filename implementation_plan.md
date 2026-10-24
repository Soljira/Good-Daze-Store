# Smallest Useful First Feature – Product Catalog List Page

## Goal Description

Implement the **mobile‑responsive product catalog list page** (P0 feature 1 from the PRD). This page displays all products grouped by category in a grid layout, with thumbnail, name, and price. It is the first visible UI a customer sees and validates the core data flow (models → view → template) without involving checkout or stock logic.

## User Review Required

> [!IMPORTANT]
> - Approve the scope: a single catalog list page using the existing `Product` model (no variant selection, no pagination). If you would prefer a different first feature (e.g., admin product creation), let me know.
> - Confirm the UI mockup style (clean, streetwear‑inspired, dark accent on white background) or provide any branding colors you want.

## Open Questions

> [!CAUTION] No open questions for this feature. All required data (model fields, image handling) is defined in the technical design.

## Proposed Changes

---
### Django App Setup
#### [MODIFY] [config/settings.py](file:///home/ruveros/dev/repos/good-daze/config/settings.py)
- Add `catalog` to `INSTALLED_APPS`.
- Configure static files and Cloudinary storage for product images (already in TechDesign).

---
### New App: `catalog`
#### [NEW] [catalog/models.py](file:///home/ruveros/dev/repos/good-daze/catalog/models.py)
- `Category` model (name, slug).
- `Product` model (category FK, name, description, price `DecimalField`, `cloudinary` ImageField, `is_active`).
- `ProductVariant` omitted for now – not needed for the list view.

---
### Views & URLs
#### [NEW] [catalog/views.py](file:///home/ruveros/dev/repos/good-daze/catalog/views.py)
- `product_list` view: queries active products, `select_related('category')`, orders by name.

#### [NEW] [catalog/urls.py](file:///home/ruveros/dev/repos/good-daze/catalog/urls.py)
- URL pattern `^$` → `product_list`.
- Include in project `config/urls.py` under `/`.

---
### Templates
#### [NEW] [templates/catalog/product_list.html](file:///home/ruveros/dev/repos/good-daze/templates/catalog/product_list.html)
- Extends `base.html`.
- Uses CSS custom properties for dark accent and responsive grid (2‑column on 360‑428px, 4‑column on larger screens).
- Shows product thumbnail via Cloudinary URL, name, formatted price `₱{{ product.price }}`.

---
### Static CSS
#### [MODIFY] [static/css/style.css](file:///home/ruveros/dev/repos/good-daze/static/css/style.css)
- Add variables: `--accent: hsl(210, 40%, 20%);` and grid styling.
- Mobile‑first media queries.

---
### Tests
#### [NEW] [catalog/tests.py](file:///home/ruveros/dev/repos/good-daze/catalog/tests.py)
- `ProductListViewTest` verifies:
  1. HTTP 200 response.
  2. Context contains only `is_active=True` products.
  3. Template renders at least one product thumbnail.

---
## Verification Plan

### Automated Tests
- Run `python manage.py test catalog` – expect all tests green.
- Run `python manage.py check --deploy` – ensure no warnings.

### Manual Checks
- Launch dev server (`python manage.py runserver`).
- Open `http://127.0.0.1:8000/` on a mobile viewport (Chrome DevTools → 360 px).
- Verify:
  * Grid displays product cards, images load from Cloudinary.
  * Names and prices are visible and correctly formatted.
  * No console errors, page load < 3 s on simulated 4G.

### Acceptance Criteria
- The catalog page is reachable at `/` and shows active products.
- Tests pass and `check --deploy` reports zero warnings.
- Visual inspection on mobile meets the clean streetwear aesthetic (dark accent, ample whitespace, high‑contrast text).

---
### Post‑implementation Tasks
- Update `MEMORY.md` with the completed step.
- Add entry to `REVIEW-CHECKLIST.md` (Basic Checks → UI changes checked on mobile).

---
**Next step:** Await your approval of this implementation plan before proceeding with code changes.
