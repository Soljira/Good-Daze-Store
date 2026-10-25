# Tech Stack — Good Daze

Last verified: 2026-10

## Stack

| Area | Choice | Notes |
|------|--------|-------|
| Backend framework | Django (current stable) | Developer already knows Django; built-in ORM, admin, CSRF, sessions |
| Language | Python 3.11+ | Match the version available on the chosen hosting provider |
| Database | PostgreSQL | Relational integrity for variants, inventory, order snapshots |
| Frontend | Django Templates + HTML5/CSS3 + Vanilla JS | No separate build pipeline; HTMX optional for micro-interactions only |
| Styling | Plain CSS with custom properties (CSS variables) | No Tailwind or Bootstrap required; mobile-first |
| Media / Images | Local disk (`MEDIA_ROOT`) + Pillow | No third-party service. Uploads resized to WebP. Production needs a persistent volume (Railway Volumes) because the app folder is wiped on redeploy |
| Config / Secrets | python-decouple + `.env` file | Never hardcode secrets; `.env` must be in `.gitignore` |
| Hosting | Free tier: Render or Koyeb (pilot) | Acknowledged free-tier limitations — verify persistence/backup before live orders |
| Database hosting | Free tier PostgreSQL (Render/Koyeb) | Render free DB expires after 30 days; verify current provider limits before use |
| Version control | Git (main branch, simple commits) | Solo developer; no feature branch workflow required |
| AI coding tool | Antigravity (Gemini-based agent IDE) | AI writes code; developer reviews and tests |

## Core Dependencies

```
django
psycopg2-binary        # PostgreSQL adapter
Pillow                 # image validation + resizing for product photos
python-decouple        # .env-based config management
```

Install with:
```bash
pip install django psycopg2-binary Pillow python-decouple
pip freeze > requirements.txt
```

## Commands

- **Setup (first time):**
  ```bash
  python -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
  cp .env.example .env        # then fill in real values
  python manage.py migrate
  python manage.py createsuperuser
  ```
- **Dev server:** `python manage.py runserver`
- **Run all tests:** `python manage.py test`
- **Run single app tests:** `python manage.py test catalog`
- **Typecheck:** Not applicable (Python; use Django's system checks instead)
- **Lint/format:** `flake8 .` and `black .` (install separately if desired)
- **Migrations:** `python manage.py makemigrations && python manage.py migrate`
- **Deployment check:** `python manage.py check --deploy` (resolve all warnings before every deploy)
- **Static files:** `python manage.py collectstatic --noinput`
- **Database backup:** `pg_dump -U [user] -h [host] -d [dbname] > backup_$(date +%Y%m%d).sql`
- **Browser/device check:** Manual — open Chrome DevTools mobile simulation (360px) and test checkout end-to-end

## Project Structure

```
gooddaze/                      ← repository root
├── config/                    ← Django project settings, URLs, WSGI/ASGI
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── catalog/                   ← Products, categories, variants, images
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── tests.py
├── cart/                      ← Session-based guest cart
│   ├── cart.py                ← Cart class (session dict wrapper)
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── orders/                    ← Checkout, order creation, status lookup
│   ├── models.py
│   ├── services.py            ← process_checkout() with select_for_update()
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── tests.py
├── storefront/                ← Homepage, static pages, FAQ
│   ├── views.py
│   └── urls.py
├── templates/                 ← HTML templates (shared across apps)
│   ├── base.html
│   ├── catalog/
│   ├── cart/
│   ├── orders/
│   └── storefront/
├── static/                    ← CSS, JS, images
│   ├── css/
│   └── js/
├── docs/                      ← PRD, Tech Design, Research
├── agent_docs/                ← Agent instruction files
├── AGENTS.md
├── MEMORY.md
├── REVIEW-CHECKLIST.md
├── manage.py
├── requirements.txt
├── .env                       ← NOT committed to Git
├── .env.example               ← Committed; shows required keys without values
└── .gitignore
```

## Environment Variables

`.env.example` (commit this; the real `.env` must NOT be committed):
```env
DEBUG=True
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgres://user:password@localhost:5432/gooddaze
MEDIA_ROOT=/data/media   # path on the persistent volume (production)
```

Production additions:
```env
DEBUG=False
ALLOWED_HOSTS=gooddaze.onrender.com,yourdomain.com
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_SSL_REDIRECT=True
```

## Important Patterns

- **Data fetching:** Django ORM with `select_related`/`prefetch_related` — avoid N+1 queries on catalog list views
- **State management:** Django sessions for cart (`request.session['cart']`); no client-side state library
- **Forms and validation:** Django `ModelForm` and `Form` classes with server-side validation; never trust client-submitted prices or totals
- **Error handling:** Raise `ValueError` for stock conflicts in `process_checkout()`; catch in view and return user-safe error message
- **Money arithmetic:** Always `Decimal`, never `float`
- **Transactions:** `transaction.atomic()` + `select_for_update()` for stock deduction in `orders/services.py`
- **Logging:** Django's logging framework — log order creation, status changes, and stock movements; never log passwords, tokens, or customer payment data

## AI Runtime

Not applicable — no AI features in the product. AI assists development only.
