from django.shortcuts import render, get_object_or_404
from .models import Category, Product, ProductVariant


def product_list(request):
    """All published products, optionally filtered by category."""
    categories = Category.objects.filter(is_active=True).exclude(slug='')
    products = (
        Product.objects
        .filter(is_published=True)
        .exclude(slug='')
        .select_related("category")
        .prefetch_related("images", "variants")
        .order_by("-created_at")
    )
    return render(request, "catalog/product_list.html", {
        "products": products,
        "categories": categories,
        "current_category": None,
    })


def product_by_category(request, slug):
    """Products filtered by a single category."""
    category = get_object_or_404(Category, slug=slug, is_active=True)
    categories = Category.objects.filter(is_active=True).exclude(slug='')
    products = (
        Product.objects
        .filter(is_published=True, category=category)
        .exclude(slug='')
        .select_related("category")
        .prefetch_related("images", "variants")
        .order_by("-created_at")
    )
    return render(request, "catalog/product_list.html", {
        "products": products,
        "categories": categories,
        "current_category": category,
    })


def product_detail(request, slug):
    """Single product page with variants grouped by size for the color selector."""
    product = get_object_or_404(
        Product.objects
        .select_related('category')
        .prefetch_related('images', 'variants'),
        slug=slug,
        is_published=True,
    )
    variants = product.variants.filter(is_active=True).order_by('size', 'color')
    images = product.images.order_by('sort_order')

    # Group variants by size -> list of color variants
    # Used by the template for the size/color selector UI
    from collections import defaultdict
    sizes = defaultdict(list)
    for v in variants:
        sizes[v.size].append(v)
    # Convert to ordered list of (size, [variants]) tuples
    sizes_list = sorted(sizes.items())  # sorted alphabetically by size label

    # Serialize variant data to JSON for JavaScript
    import json
    variants_json = json.dumps([
        {
            'id': v.id,
            'size': v.size,
            'color': v.color or '',
            'price': str(v.price),
            'stock': v.stock_quantity,
            'stock_status': v.stock_status,
            'sku': v.sku,
        }
        for v in variants
    ])

    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'variants': variants,
        'images': images,
        'sizes_list': sizes_list,
        'variants_json': variants_json,
        'variant_label': product.variant_label or 'Size',
    })
