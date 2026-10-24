from decimal import Decimal
from django.db import transaction
from catalog.models import ProductVariant
from .models import Order, OrderItem
from .forms import CheckoutForm

try:
    from cart.cart import Cart
except ImportError:
    # Stand-in Cart implementation if cart app is not yet available
    class Cart:
        def __init__(self, request):
            self.session = request.session
            cart = self.session.get('cart')
            if not cart:
                cart = self.session['cart'] = {}
            self.cart = cart

        def __iter__(self):
            variant_ids = [int(k) for k in self.cart.keys()]
            variants = ProductVariant.objects.filter(id__in=variant_ids)
            for variant in variants:
                qty = self.cart.get(str(variant.id), self.cart.get(variant.id, 0))
                price = variant.price
                yield {
                    'variant': variant,
                    'product': variant.product,
                    'quantity': qty,
                    'price': price,
                    'total': price * qty,
                }

        def __len__(self):
            return sum(int(v) for v in self.cart.values())

        def get_subtotal(self):
            return sum((item['total'] for item in self), Decimal('0.00'))

        def clear(self):
            if 'cart' in self.session:
                del self.session['cart']
                self.session.modified = True


SHIPPING_FEE_COURIER = Decimal('150.00')
SHIPPING_FEE_MEETUP = Decimal('0.00')


def process_checkout(request, form_data=None):
    """
    Execute atomic checkout:
    1. Lock variant rows with select_for_update()
    2. Validate stock quantities
    3. Deduct stock atomically
    4. Calculate shipping fee and totals server-side
    5. Create Order and OrderItems with price snapshots
    6. Clear the session cart
    7. Return the created Order
    """
    cart = Cart(request)
    if len(cart) == 0:
        raise ValueError("Cannot process checkout: your cart is empty.")

    if form_data is None:
        form = CheckoutForm(request.POST)
        if not form.is_valid():
            error_details = "; ".join(
                f"{field}: {', '.join(errs)}" for field, errs in form.errors.items()
            )
            raise ValueError(f"Invalid checkout form: {error_details}")
        form_data = form.cleaned_data

    # Shipping fee calculation (₱150 for courier, ₱0 for meetup)
    fulfillment_method = form_data.get('fulfillment_method', Order.FULFILLMENT_COURIER)
    if fulfillment_method == Order.FULFILLMENT_COURIER:
        shipping_fee = SHIPPING_FEE_COURIER
    elif fulfillment_method == Order.FULFILLMENT_MEETUP:
        shipping_fee = SHIPPING_FEE_MEETUP
    else:
        shipping_fee = SHIPPING_FEE_COURIER

    # Initial payment status based on payment method
    payment_method = form_data.get('payment_method')
    if payment_method == Order.PAYMENT_METHOD_COD:
        initial_payment_status = Order.PAYMENT_STATUS_UNPAID
    else:
        initial_payment_status = Order.PAYMENT_STATUS_AWAITING_VERIFICATION

    # Extract variant quantities from session cart or cart iterator
    session_cart = request.session.get('cart', {})
    if session_cart:
        variant_quantities = {
            int(k): int(v) for k, v in session_cart.items() if int(v) > 0
        }
    else:
        variant_quantities = {
            item['variant'].id: int(item['quantity'])
            for item in cart if int(item['quantity']) > 0
        }

    if not variant_quantities:
        raise ValueError("Cannot process checkout: no items to purchase.")

    with transaction.atomic():
        # Lock variants with select_for_update() to prevent race conditions
        variant_ids = list(variant_quantities.keys())
        locked_variants = list(
            ProductVariant.objects.select_for_update()
            .select_related('product')
            .filter(id__in=variant_ids)
        )
        variant_map = {v.id: v for v in locked_variants}

        # Validate stock for all items before modifying anything
        for vid, qty in variant_quantities.items():
            if vid not in variant_map:
                raise ValueError(f"Product variant (ID {vid}) is no longer available.")

            variant = variant_map[vid]
            if not variant.is_active or not variant.product.is_published:
                raise ValueError(f"'{variant.product.name}' is currently unavailable.")

            if variant.stock_quantity < qty:
                raise ValueError(
                    f"Insufficient stock for '{variant.product.name} ({variant.size})'. "
                    f"Available: {variant.stock_quantity}, requested: {qty}."
                )

        # Deduct stock
        for vid, qty in variant_quantities.items():
            variant = variant_map[vid]
            variant.stock_quantity -= qty
            variant.save(update_fields=['stock_quantity'])

        # Create Order
        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            customer_name=form_data['customer_name'],
            customer_phone=form_data['customer_phone'],
            customer_email=form_data.get('customer_email', '') or '',
            street_address=form_data['street_address'],
            barangay=form_data['barangay'],
            city=form_data['city'],
            province=form_data['province'],
            zip_code=form_data['zip_code'],
            fulfillment_method=fulfillment_method,
            shipping_fee=shipping_fee,
            total_amount=Decimal('0.00'),  # updated below with line totals
            order_status=Order.ORDER_STATUS_PENDING,
            payment_method=payment_method,
            payment_status=initial_payment_status,
        )

        # Create OrderItems with price snapshots using variant.price property
        order_items = []
        items_subtotal = Decimal('0.00')
        for vid, qty in variant_quantities.items():
            variant = variant_map[vid]
            unit_price = Decimal(str(variant.price))
            line_total = unit_price * qty
            items_subtotal += line_total

            order_items.append(
                OrderItem(
                    order=order,
                    variant=variant,
                    product_name_snapshot=variant.product.name,
                    variant_sku_snapshot=variant.sku,
                    size_snapshot=variant.size,
                    color_snapshot=variant.color or '',
                    unit_price_snapshot=unit_price,
                    quantity=qty,
                    line_total=line_total,
                )
            )

        OrderItem.objects.bulk_create(order_items)

        # Recalculate total_amount server-side (sum of line_totals + shipping_fee)
        order.total_amount = items_subtotal + shipping_fee
        order.save(update_fields=['total_amount'])

        # Clear session cart
        cart.clear()
        if 'cart' in request.session:
            del request.session['cart']
            request.session.modified = True

        return order
