import uuid

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_POST

from accounts.roles import buyers_only
from .forms import CheckoutForm, OrderStatusLookupForm, PaymentReferenceForm
from .models import Order
from .services import process_checkout

try:
    from cart.cart import Cart
except ImportError:
    from .services import Cart


def get_cart_url():
    """Resolve the shopping cart URL with fallback to /cart/."""
    for url_name in ('cart:cart_detail', 'cart:cart', 'cart:detail'):
        try:
            return reverse(url_name)
        except NoReverseMatch:
            continue
    return '/cart/'


@buyers_only
def checkout(request):
    """
    Handle checkout view:
    - If cart is empty, redirect to cart page
    - GET: Render checkout form and order summary
    - POST: Process checkout, deduct stock atomically, redirect to confirmation
    - Catches stock/validation ValueError and displays error message
    """
    # Resubmitted form (back button / double tap) whose order already exists: show that order.
    if request.method == 'POST':
        submitted_token = (request.POST.get('checkout_token') or '').strip()
        if submitted_token:
            existing = Order.objects.filter(checkout_token=submitted_token).first()
            if existing:
                return redirect('orders:order_confirmation', reference_number=existing.reference_number)

    cart = Cart(request)
    if len(cart) == 0:
        messages.warning(request, "Your cart is empty. Please add items before checking out.")
        return redirect(get_cart_url())

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                order = process_checkout(request, form_data=form.cleaned_data)
                return redirect('orders:order_confirmation', reference_number=order.reference_number)
            except ValueError as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Please correct the highlighted errors below.")
    else:
        # Pre-fill from saved profile if logged in
        initial = {}
        if request.user.is_authenticated:
            try:
                initial = request.user.profile.as_checkout_initial()
            except Exception:
                pass
        initial['checkout_token'] = uuid.uuid4().hex
        form = CheckoutForm(initial=initial)

    context = {
        'form': form,
        'cart': cart,
        'cart_items': list(cart),
        'subtotal': cart.get_subtotal(),
        'shipping_fee_courier': settings.SHIPPING_FEE_COURIER,
        'shipping_fee_meetup': settings.SHIPPING_FEE_MEETUP,
    }
    return render(request, 'orders/checkout.html', context)


def order_confirmation(request, reference_number):
    """
    Display order confirmation with order summary and payment-specific instructions.
    Shows GCash details, Bank Transfer details, or COD instructions based on payment method.
    """
    ref = reference_number.strip().upper()
    order = get_object_or_404(
        Order.objects.prefetch_related('items'),
        reference_number=ref
    )

    payment_ref_form = None
    if order.payment_method in (Order.PAYMENT_METHOD_GCASH, Order.PAYMENT_METHOD_BANK_TRANSFER):
        payment_ref_form = PaymentReferenceForm()

    context = {
        'order': order,
        'items': order.items.all(),
        'payment_ref_form': payment_ref_form,
        **settings.PAYMENT_DETAILS,
    }
    return render(request, 'orders/order_confirmation.html', context)


@require_POST
def submit_payment_reference(request, reference_number):
    """
    Customer submits their GCash or bank transfer reference number after paying.
    Only allowed for GCash and bank transfer orders that are awaiting verification.
    """
    ref = reference_number.strip().upper()
    order = get_object_or_404(Order, reference_number=ref)

    # Only allow reference submission for non-COD orders
    if order.payment_method == Order.PAYMENT_METHOD_COD:
        messages.error(request, "Payment reference is not applicable for COD orders.")
        return redirect('orders:order_confirmation', reference_number=ref)

    form = PaymentReferenceForm(request.POST)
    if form.is_valid():
        payment_ref = form.cleaned_data['payment_reference']
        order.payment_reference = payment_ref
        # Update status if still unpaid/pending
        if order.payment_status == Order.PAYMENT_STATUS_UNPAID:
            order.payment_status = Order.PAYMENT_STATUS_AWAITING_VERIFICATION
        order.save(update_fields=['payment_reference', 'payment_status', 'updated_at'])
        messages.success(
            request,
            f"Payment reference '{payment_ref}' submitted. "
            "The store owner will verify your payment shortly."
        )
    else:
        messages.error(request, "Please enter a valid payment reference number.")

    return redirect('orders:order_confirmation', reference_number=ref)


def _lookup_throttle_key(request):
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    return f'order-lookup-attempts:{ip}'


def order_status_lookup(request):
    """
    Allow customers to check their order status by providing:
    - Unguessable reference number (GD-XXXXXXXX)
    - Phone number used during checkout
    """
    order = None
    searched = False

    if request.method == 'POST':
        key = _lookup_throttle_key(request)
        attempts = cache.get(key, 0)
        if attempts >= settings.ORDER_LOOKUP_MAX_ATTEMPTS:
            messages.error(request, "Too many lookup attempts. Please wait a few minutes and try again.")
            return render(request, 'orders/order_status.html', {
                'form': OrderStatusLookupForm(),
                'order': None,
                'searched': False,
            }, status=429)

        form = OrderStatusLookupForm(request.POST)
        if form.is_valid():
            searched = True
            ref = form.cleaned_data['reference_number']
            phone = form.cleaned_data['customer_phone']
            raw_phone = request.POST.get('customer_phone', '').strip()

            order = Order.objects.prefetch_related('items').filter(
                reference_number=ref
            ).filter(
                Q(customer_phone=phone) | Q(customer_phone=raw_phone)
            ).first()

            if not order:
                # Count only failed lookups toward the limit
                cache.set(key, attempts + 1, settings.ORDER_LOOKUP_WINDOW_SECONDS)
                messages.error(
                    request,
                    "No order found matching the provided reference number and phone number. "
                    "Please verify your details and try again."
                )
    else:
        form = OrderStatusLookupForm()

    return render(request, 'orders/order_status.html', {
        'form': form,
        'order': order,
        'searched': searched,
    })
