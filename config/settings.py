import os
from decimal import Decimal
from pathlib import Path
from decouple import config, Csv

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='unsafe-secret-key-change-in-production')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='*', cast=Csv())

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sitemaps',
    # Third‑party apps
    'cloudinary',
    'cloudinary_storage',
    # Local apps
    'catalog',
    'cart',
    'orders',
    'storefront',
    'accounts',
    'staffpanel',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # serve static files in production
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'cart.context_processors.cart_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database
# In production set DATABASE_URL env var (e.g. postgresql://user:pass@host/db).
# Falls back to SQLite for local development.
_database_url = config('DATABASE_URL', default='')
if _database_url:
    import dj_database_url
    DATABASES = {
        'default': dj_database_url.parse(_database_url, conn_max_age=600),
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': str(BASE_DIR / 'db.sqlite3'),
            'OPTIONS': {
                # WAL mode: allows concurrent reads during writes — eliminates
                # "database is locked" errors when runserver and test runner
                # overlap, or when Django Admin and the shell share the same file.
                'init_command': 'PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;',
            },
        }
    }

AUTHENTICATION_BACKENDS = [
    # Try email first, fall back to username — works for Admin and storefront
    'accounts.backends.EmailOrUsernameBackend',
    # Keep the default so existing username-based accounts still work
    'django.contrib.auth.backends.ModelBackend',
]

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Manila'
USE_I18N = True
USE_TZ = True

# Static files — WhiteNoise serves them in production (DEBUG=False)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
STORAGES = {
    'staticfiles': {
        # In production (DEBUG=False), WhiteNoise serves compressed+hashed static files.
        # In dev/test, use the default so collectstatic isn't required.
        'BACKEND': (
            'whitenoise.storage.CompressedManifestStaticFilesStorage'
            if not DEBUG
            else 'django.contrib.staticfiles.storage.StaticFilesStorage'
        ),
    },
    'default': {
        'BACKEND': 'cloudinary_storage.storage.MediaCloudinaryStorage',
    },
}

# Media / Cloudinary configuration
# Accepts either individual keys OR a CLOUDINARY_URL string (cloudinary://key:secret@cloud)
_cloudinary_url = config('CLOUDINARY_URL', default='')
if _cloudinary_url:
    import cloudinary
    cloudinary.config(cloudinary_url=_cloudinary_url)
    _cloud_name = cloudinary.config().cloud_name
    _api_key = cloudinary.config().api_key
    _api_secret = cloudinary.config().api_secret
else:
    _cloud_name = config('CLOUDINARY_CLOUD_NAME', default='')
    _api_key = config('CLOUDINARY_API_KEY', default='')
    _api_secret = config('CLOUDINARY_API_SECRET', default='')

CLOUDINARY_STORAGE = {
    'CLOUD_NAME': _cloud_name,
    'API_KEY': _api_key,
    'API_SECRET': _api_secret,
}
MEDIA_URL = '/media/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Session configuration
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# Authentication
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:dashboard'
LOGOUT_REDIRECT_URL = 'storefront:home'

# Email — console backend for local dev; swap for real SMTP in production
EMAIL_BACKEND = config(
    'EMAIL_BACKEND',
    default='django.core.mail.backends.console.EmailBackend',
)
EMAIL_HOST = config('EMAIL_HOST', default='')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='Good Daze <noreply@gooddaze.com>')

# Production security settings (only enforced when DEBUG=False)
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000          # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_BROWSER_XSS_FILTER = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_CONTENT_TYPE_NOSNIFF = True


# Store configuration — set these via environment variables before launch.
SHIPPING_FEE_COURIER = config('SHIPPING_FEE_COURIER', default='150.00', cast=Decimal)
SHIPPING_FEE_MEETUP = Decimal('0.00')

PAYMENT_DETAILS = {
    'gcash_number': config('GCASH_NUMBER', default='0917 123 4567'),
    'gcash_account_name': config('GCASH_ACCOUNT_NAME', default='Good Daze Clothing'),
    'bank_name': config('BANK_NAME', default='BDO Unibank'),
    'bank_account_number': config('BANK_ACCOUNT_NUMBER', default='1234-5678-9012'),
    'bank_account_name': config('BANK_ACCOUNT_NAME', default='Good Daze Clothing'),
}

# Order-status lookup abuse protection (per client IP)
ORDER_LOOKUP_MAX_ATTEMPTS = config('ORDER_LOOKUP_MAX_ATTEMPTS', default=10, cast=int)
ORDER_LOOKUP_WINDOW_SECONDS = config('ORDER_LOOKUP_WINDOW_SECONDS', default=900, cast=int)

# Stock level at or below which a variant is shown as "low stock" (storefront + admin)
LOW_STOCK_THRESHOLD = config('LOW_STOCK_THRESHOLD', default=3, cast=int)

# Public contact details shown on the Contact page
CONTACT_EMAIL = config('CONTACT_EMAIL', default='gooddaze@email.com')
CONTACT_PHONE = config('CONTACT_PHONE', default='+63 917 123 4567')

# Dummy values shipped in the repo; `manage.py check --deploy` warns if any are still in use.
STORE_PLACEHOLDER_VALUES = {
    '0917 123 4567', '1234-5678-9012', 'gooddaze@email.com', '+63 917 123 4567',
}

# Name of the limited-permission group for the store owner/staff (created on migrate).
STORE_STAFF_GROUP = 'Store Staff'
