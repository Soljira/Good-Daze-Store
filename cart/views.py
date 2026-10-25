from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from catalog.models import ProductVariant
from accounts.roles import buyers_only
from .cart import Cart


def _redirect_back_or_cart(request):
    """Redirect to referring page if safe, otherwise to cart detail."""
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect('cart:cart_detail')


@require_GET
@buyers_only
def cart_detail(request):
    """
    Render cart items with quantities, prices, subtotals.
    Re-check live stock for each item and show warnings if stock changed.
    """
    cart = Cart(request)
    cart_items = []
    ghost_variant_ids = []

    for item in cart:
        variant = item['variant']
        stock = variant.stock_quantity
        qty = item['quantity']

        if not variant.is_active or not variant.product.is_published:
            item['stock_warning'] = f"'{variant.product.name}' is currently unavailable."
            messages.warning(request, item['stock_warning'])
        elif stock == 0:
            item['stock_warning'] = f"'{variant.product.name} ({variant.size})' is currently out of stock."
            messages.warning(request, item['stock_warning'])
        elif qty > stock:
            item['stock_warning'] = (
                f"Only {stock} available for '{variant.product.name} ({variant.size})'. "
                f"You have {qty} in your cart."
            )
            messages.warning(request, item['stock_warning'])
        else:
            item['stock_warning'] = None

        cart_items.append(item)

    # Clean up any variant IDs in session that no longer exist in the database
    db_variant_ids = {item['variant'].id for item in cart_items}
    for vid in cart.get_variant_ids():
        if vid not in db_variant_ids:
            ghost_variant_ids.append(vid)

    for vid in ghost_variant_ids:
        cart.remove(vid)
        messages.warning(
            request,
            "An item previously in your cart is no longer available and was removed."
        )

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'subtotal': cart.get_subtotal(),
    }
    return render(request, 'cart/cart_detail.html', context)


@require_POST
@buyers_only
def cart_add(request, variant_id):
    """
    Validate that variant exists, is active, and has sufficient stock.
    Add to cart and redirect to referring page or cart.
    """
    cart = Cart(request)
    variant = get_object_or_404(
        ProductVariant.objects.select_related('product'),
        id=variant_id,
    )

    if not variant.is_active or not variant.product.is_published:
        messages.error(request, f"'{variant.product.name}' is currently unavailable.")
        return _redirect_back_or_cart(request)

    if variant.stock_quantity <= 0:
        messages.error(
            request,
            f"Sorry, '{variant.product.name} ({variant.size})' is out of stock."
        )
        return _redirect_back_or_cart(request)

    try:
        quantity = int(request.POST.get('quantity', 1))
        if quantity <= 0:
            quantity = 1
    except (ValueError, TypeError):
        quantity = 1

    current_qty = cart.cart.get(str(variant_id), 0)
    total_requested = current_qty + quantity

    if total_requested > variant.stock_quantity:
        available_to_add = variant.stock_quantity - current_qty
        if available_to_add <= 0:
            messages.error(
                request,
                f"Cannot add more '{variant.product.name} ({variant.size})'. "
                f"You already have the maximum available stock ({variant.stock_quantity}) in your cart."
            )
        else:
            messages.error(
                request,
                f"Cannot add {quantity} item(s). Only {available_to_add} more can be added "
                f"(stock: {variant.stock_quantity}, in cart: {current_qty})."
            )
        return _redirect_back_or_cart(request)

    cart.add(variant_id=variant.id, quantity=quantity)
    messages.success(
        request,
        f"Added {quantity} × '{variant.product.name} ({variant.size})' to your cart."
    )
    return _redirect_back_or_cart(request)


@require_POST
@buyers_only
def cart_update(request, variant_id):
    """
    Get new quantity from POST data, validate stock, update cart,
    and redirect to cart detail.
    """
    cart = Cart(request)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    if quantity <= 0:
        cart.remove(variant_id)
        messages.success(request, "Item removed from your cart.")
        return redirect('cart:cart_detail')

    try:
        variant = ProductVariant.objects.select_related('product').get(id=variant_id)
    except ProductVariant.DoesNotExist:
        cart.remove(variant_id)
        messages.error(
            request,
            "This item is no longer available and was removed from your cart."
        )
        return redirect('cart:cart_detail')

    if not variant.is_active or not variant.product.is_published:
        cart.remove(variant_id)
        messages.error(
            request,
            f"'{variant.product.name}' is currently unavailable and was removed from your cart."
        )
        return redirect('cart:cart_detail')

    if variant.stock_quantity == 0:
        cart.remove(variant_id)
        messages.error(
            request,
            f"'{variant.product.name} ({variant.size})' is out of stock and was removed from your cart."
        )
        return redirect('cart:cart_detail')

    if quantity > variant.stock_quantity:
        cart.update(variant_id=variant.id, quantity=variant.stock_quantity)
        messages.warning(
            request,
            f"Only {variant.stock_quantity} available for '{variant.product.name} ({variant.size})'. "
            f"Quantity updated to {variant.stock_quantity}."
        )
    else:
        cart.update(variant_id=variant.id, quantity=quantity)
        messages.success(
            request,
            f"Updated quantity for '{variant.product.name} ({variant.size})' to {quantity}."
        )

    return redirect('cart:cart_detail')


@require_POST
@buyers_only
def cart_remove(request, variant_id):
    """
    Remove item from cart and redirect to cart detail.
    """
    cart = Cart(request)
    cart.remove(variant_id)
    messages.success(request, "Item removed from your cart.")
    return redirect('cart:cart_detail')
