"""
Create (or remove) sample catalog data for development and demos.

    python manage.py seed_sample_products            # create / refresh samples
    python manage.py seed_sample_products --remove   # delete only the samples

Safe to re-run: samples are matched by slug/SKU, so nothing is duplicated.
Refuses to run when DEBUG=False unless --force is given, so demo products
don't end up in the client's live store by accident.

Sample products have no images; the storefront shows the placeholder image.
Upload real photos per product in /admin/ (Product images section).
"""
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Category, Product, ProductVariant

SAMPLE_CATEGORIES = {
    'tees': 'Tees',
    'hoodies': 'Hoodies',
    'bottoms': 'Bottoms',
    'accessories': 'Accessories',
}

STANDARD_SIZES = ['S', 'M', 'L', 'XL']

# (slug, name, category slug, price, description, colors, sizes, stock plan, published)
# stock plan: dict of (size, color) -> qty; missing combos use `default_stock`.
SAMPLE_PRODUCTS = [
    {
        'slug': 'sample-good-daze-logo-tee',
        'material': "100% combed cotton, 240gsm",
        'fit': "Boxy fit. Model is 175 cm wearing M.",
        'name': 'Good Daze Logo Tee',
        'category': 'tees',
        'price': '599.00',
        'description': 'Heavyweight 240gsm cotton tee with the Good Daze chest logo. Boxy fit, pre-washed.',
        'colors': ['Black', 'Off-White'],
        'sizes': STANDARD_SIZES,
        'default_stock': 8,
        'stock': {('S', 'Black'): 2, ('XL', 'Off-White'): 0},  # low stock + sold out
    },
    {
        'slug': 'sample-sunset-graphic-tee',
        'material': "100% cotton, 220gsm",
        'fit': "Oversized fit. Size down for a regular fit.",
        'name': 'Sunset Graphic Tee',
        'category': 'tees',
        'price': '649.00',
        'description': 'Oversized tee with a front-and-back sunset print. Soft-hand screen print that won\'t crack.',
        'colors': ['Washed Gray'],
        'sizes': STANDARD_SIZES,
        'default_stock': 5,
        'stock': {},
    },
    {
        'slug': 'sample-everyday-hoodie',
        'material': "80% cotton / 20% polyester fleece, 330gsm",
        'fit': "Relaxed fit. True to size.",
        'name': 'Everyday Hoodie',
        'category': 'hoodies',
        'price': '1499.00',
        'description': 'Midweight fleece pullover hoodie with embroidered logo and kangaroo pocket.',
        'colors': ['Black', 'Forest Green'],
        'sizes': ['M', 'L', 'XL'],
        'default_stock': 6,
        'stock': {('L', 'Forest Green'): 1},
        # XL costs a little more
        'price_override': {'XL': '1599.00'},
    },
    {
        'slug': 'sample-zip-up-hoodie',
        'material': "Cotton-poly fleece, brushed interior, 380gsm",
        'fit': "Regular fit. Take your usual size.",
        'name': 'Zip-Up Hoodie',
        'category': 'hoodies',
        'price': '1699.00',
        'description': 'Full-zip heavyweight hoodie with brushed interior and metal zipper.',
        'colors': ['Charcoal'],
        'sizes': ['S', 'M', 'L', 'XL'],
        'default_stock': 4,
        'stock': {},
    },
    {
        'slug': 'sample-cargo-shorts',
        'material': "100% cotton twill",
        'fit': "Relaxed fit. Waist sizes in inches.",
        'name': 'Cargo Shorts',
        'category': 'bottoms',
        'price': '999.00',
        'description': 'Relaxed-fit cotton twill cargo shorts with six pockets. Sits just above the knee.',
        'colors': ['Khaki', 'Black'],
        'sizes': ['28', '30', '32', '34'],
        'default_stock': 5,
        'stock': {('34', 'Khaki'): 0},
    },
    {
        'slug': 'sample-sweat-shorts',
        'material': "100% cotton French terry, 320gsm",
        'fit': "Regular fit with drawcord.",
        'name': 'Sweat Shorts',
        'category': 'bottoms',
        'price': '799.00',
        'description': 'Heavy French terry shorts with drawcord waist and side pockets.',
        'colors': ['Gray'],
        'sizes': ['S', 'M', 'L', 'XL'],
        'default_stock': 7,
        'stock': {},
    },
    {
        'slug': 'sample-dad-cap',
        'material': "100% washed cotton",
        'fit': "Adjustable strap, one size fits most.",
        'name': 'Good Daze Dad Cap',
        'category': 'accessories',
        'price': '449.00',
        'description': 'Six-panel washed cotton cap with embroidered logo and adjustable strap.',
        'colors': ['Black', 'Tan', 'Navy'],
        'sizes': ['One Size'],
        'default_stock': 12,
        'stock': {('One Size', 'Navy'): 3},
    },
    {
        'slug': 'sample-tote-bag',
        'material': "12oz natural cotton canvas",
        'fit': "Approx. 38 x 40 cm.",
        'name': 'Canvas Tote Bag',
        'category': 'accessories',
        'price': '349.00',
        'description': 'Sturdy 12oz canvas tote with inside pocket. Fits a laptop and a change of clothes.',
        'colors': ['Natural'],
        'sizes': ['One Size'],
        'default_stock': 15,
        'stock': {},
    },
    {
        # Unpublished: lets you verify drafts stay hidden from the storefront.
        'slug': 'sample-upcoming-drop-jacket',
        'material': "Nylon shell, cotton lining",
        'fit': "Boxy fit.",
        'name': 'Upcoming Drop – Coach Jacket',
        'category': 'hoodies',
        'price': '2199.00',
        'description': 'Draft product. Should NOT appear on the storefront until published.',
        'colors': ['Black'],
        'sizes': ['M', 'L'],
        'default_stock': 10,
        'stock': {},
        'published': False,
    },
]


def _sku(slug, size, color):
    base = slug.replace('sample-', '').upper().replace('-', '')[:14]
    color_part = ''.join(ch for ch in color.upper() if ch.isalnum())[:4] if color else 'NA'
    size_part = ''.join(ch for ch in size.upper() if ch.isalnum())[:5]
    return f'SMP-{base}-{color_part}-{size_part}'


class Command(BaseCommand):
    help = 'Create or remove sample products (development/demo data only).'

    def add_arguments(self, parser):
        parser.add_argument('--remove', action='store_true', help='Delete the sample products instead of creating them.')
        parser.add_argument('--force', action='store_true', help='Allow running when DEBUG=False (not recommended).')

    def handle(self, *args, **options):
        if not settings.DEBUG and not options['force']:
            raise CommandError(
                'DEBUG is False, so this looks like a production environment. '
                'Refusing to add sample products to a live store. Use --force if you really mean it.'
            )
        if options['remove']:
            self._remove()
        else:
            self._create()

    @transaction.atomic
    def _create(self):
        categories = {}
        for slug, name in SAMPLE_CATEGORIES.items():
            cat, _ = Category.objects.get_or_create(slug=slug, defaults={'name': name})
            categories[slug] = cat

        created_products = created_variants = 0
        for spec in SAMPLE_PRODUCTS:
            product, was_created = Product.objects.update_or_create(
                slug=spec['slug'],
                defaults={
                    'name': spec['name'],
                    'category': categories[spec['category']],
                    'description': spec['description'],
                    'base_price': Decimal(spec['price']),
                    'material': spec.get('material', ''),
                    'fit_notes': spec.get('fit', ''),
                    'is_published': spec.get('published', True),
                },
            )
            created_products += was_created
            overrides = spec.get('price_override', {})
            for color in spec['colors']:
                for size in spec['sizes']:
                    override = overrides.get(size)
                    _, v_created = ProductVariant.objects.update_or_create(
                        product=product, size=size, color=color,
                        defaults={
                            'sku': _sku(spec['slug'], size, color),
                            'stock_quantity': spec['stock'].get((size, color), spec['default_stock']),
                            'price_override': Decimal(override) if override else None,
                            'is_active': True,
                        },
                    )
                    created_variants += v_created

        self.stdout.write(self.style.SUCCESS(
            f'Sample data ready: {created_products} new product(s), {created_variants} new variant(s) '
            f'({len(SAMPLE_PRODUCTS)} products total, 1 unpublished). Re-running is safe.'
        ))
        self.stdout.write('No images are attached; add photos in /admin/ or the placeholder is shown.')

    @transaction.atomic
    def _remove(self):
        slugs = [s['slug'] for s in SAMPLE_PRODUCTS]
        # Products that were ordered can't be silently deleted: keep order history intact.
        from orders.models import OrderItem
        ordered = set(
            OrderItem.objects.filter(variant__product__slug__in=slugs)
            .values_list('variant__product__slug', flat=True)
        )
        deletable = [s for s in slugs if s not in ordered]
        deleted, _ = Product.objects.filter(slug__in=deletable).delete()
        # Remove sample categories only if now empty
        for slug in SAMPLE_CATEGORIES:
            Category.objects.filter(slug=slug, products__isnull=True).delete()
        self.stdout.write(self.style.SUCCESS(f'Removed {len(deletable)} sample product(s) ({deleted} rows).'))
        if ordered:
            self.stdout.write(self.style.WARNING(
                f'Kept {len(ordered)} sample product(s) that appear in existing orders: {", ".join(sorted(ordered))}'
            ))
