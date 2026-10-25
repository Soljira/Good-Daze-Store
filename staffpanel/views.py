from django.conf import settings
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Product, ProductVariant
from orders.models import Order

from .decorators import staff_required
from .forms import ProductForm, generate_sku, image_formset_class, variant_formset_class


@staff_required()
def dashboard(request):
    threshold = settings.LOW_STOCK_THRESHOLD
    active_variants = ProductVariant.objects.filter(is_active=True, product__is_published=True)
    context = {
        'pending_orders': Order.objects.filter(order_status=Order.ORDER_STATUS_PENDING).count(),
        'awaiting_payment': Order.objects.filter(
            payment_status=Order.PAYMENT_STATUS_AWAITING_VERIFICATION).count(),
        'low_stock': active_variants.filter(stock_quantity__gt=0, stock_quantity__lte=threshold).count(),
        'out_of_stock': active_variants.filter(stock_quantity=0).count(),
        'published_products': Product.objects.filter(is_published=True).count(),
        'draft_products': Product.objects.filter(is_published=False).count(),
        'recent_orders': Order.objects.order_by('-created_at')[:8],
        'low_stock_threshold': threshold,
    }
    return render(request, 'staffpanel/dashboard.html', context)


@staff_required('catalog.view_product')
def product_list(request):
    q = request.GET.get('q', '').strip()
    products = (
        Product.objects.select_related('category')
        .annotate(variant_count=Count('variants', distinct=True), total_stock=Sum('variants__stock_quantity'))
        .order_by('name')
    )
    if q:
        products = products.filter(Q(name__icontains=q) | Q(category__name__icontains=q))
    return render(request, 'staffpanel/product_list.html', {'products': products, 'q': q})


@staff_required('catalog.add_product')
def product_create(request):
    return _product_form(request, None)


@staff_required('catalog.change_product')
def product_edit(request, pk):
    return _product_form(request, get_object_or_404(Product, pk=pk))


def _product_form(request, product):
    creating = product is None
    instance = Product() if creating else product
    existing_variants = 0 if creating else instance.variants.count()
    existing_images = 0 if creating else instance.images.count()
    VariantFormSet = variant_formset_class(extra=3 if existing_variants == 0 else 1)
    ImageFormSet = image_formset_class(extra=2 if existing_images == 0 else 1)

    if request.method == 'POST':
        form = ProductForm(request.POST, instance=instance)
        variants = VariantFormSet(request.POST, instance=instance, prefix='variants')
        images = ImageFormSet(request.POST, request.FILES, instance=instance, prefix='images')
        if form.is_valid() and variants.is_valid() and images.is_valid():
            try:
                with transaction.atomic():
                    saved = form.save()
                    for variant in variants.save(commit=False):
                        if not variant.sku:
                            variant.sku = generate_sku(variant)
                        variant.save()
                    for variant in variants.deleted_objects:
                        variant.delete()
                    images.save()  # writes new photos to the server's disk
            except IntegrityError:
                form.add_error(None, 'Two variants share the same SKU or the same size and color. '
                                     'Each size/color combination can only be listed once.')
            except OSError as exc:
                form.add_error(None, f'The photo could not be saved on the server ({exc.strerror or exc}). '
                                     'Nothing was saved; please try again or contact your developer.')
            else:
                _post_save_notices(request, saved, created=creating)
                return redirect('staffpanel:product_edit', pk=saved.pk)
        else:
            messages.error(request, 'Please fix the highlighted problems below. Nothing was saved.')
    else:
        form = ProductForm(instance=instance)
        variants = VariantFormSet(instance=instance, prefix='variants')
        images = ImageFormSet(instance=instance, prefix='images')

    return render(request, 'staffpanel/product_form.html', {
        'form': form, 'variants': variants, 'images': images,
        'product': None if creating else instance, 'creating': creating,
    })


def _post_save_notices(request, product, created):
    messages.success(request, f'"{product.name}" was {"created" if created else "saved"}.')
    sellable = product.variants.filter(is_active=True, stock_quantity__gt=0).exists()
    if product.is_published and not sellable:
        messages.warning(request, 'This product is published but has no variant in stock, '
                                  'so customers cannot buy it yet.')
    if not product.images.exists():
        messages.info(request, 'No photos yet — customers will see a placeholder until you add one.')


@require_POST
@staff_required('catalog.delete_product')
def product_delete(request, pk):
    """Permanently remove a product. Past orders keep their own copy of what was bought."""
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    messages.success(request, f'"{name}" was deleted. (Tip: untick "Show in the shop" next time to just hide a product.)')
    return redirect('staffpanel:product_list')
