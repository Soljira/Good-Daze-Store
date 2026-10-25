"""Customer-facing order emails (plain text; failures never break checkout)."""
import logging

from django.conf import settings
from django.core.mail import send_mail

from .models import Order

logger = logging.getLogger(__name__)


def _payment_instructions(order):
    d = settings.PAYMENT_DETAILS
    ref = order.reference_number
    if order.payment_method == Order.PAYMENT_METHOD_GCASH:
        return (
            f"Send ₱{order.total_amount} via GCash to {d['gcash_number']} ({d['gcash_account_name']}).\n"
            f"Include your order reference ({ref}) in the message, then submit your GCash "
            f"reference number on the order confirmation page."
        )
    if order.payment_method == Order.PAYMENT_METHOD_BANK_TRANSFER:
        return (
            f"Transfer ₱{order.total_amount} to {d['bank_name']}, account {d['bank_account_number']} "
            f"({d['bank_account_name']}).\nInclude your order reference ({ref}) and submit your "
            f"transfer reference number on the order confirmation page."
        )
    return f"Please prepare ₱{order.total_amount} in cash for when your order is delivered or handed over."


def build_order_confirmation(order, status_url=''):
    lines = [
        f"Hi {order.customer_name},",
        "",
        "Thanks for your order at Good Daze! Here are the details.",
        "",
        f"Order reference: {order.reference_number}",
        "",
        "Items:",
    ]
    for item in order.items.all():
        variant = f"{item.size_snapshot}" + (f" / {item.color_snapshot}" if item.color_snapshot else "")
        lines.append(f"  - {item.product_name_snapshot} ({variant}) x{item.quantity}  ₱{item.line_total}")
    lines += [
        "",
        f"Shipping: ₱{order.shipping_fee} ({order.get_fulfillment_method_display()})",
        f"Total: ₱{order.total_amount}",
        "",
        "Payment:",
        _payment_instructions(order),
        "",
    ]
    if status_url:
        lines += [f"Check your order status anytime (you'll need your reference and phone number): {status_url}", ""]
    lines += ["— Good Daze"]
    return f"Your Good Daze order {order.reference_number}", "\n".join(lines)


def send_order_confirmation(order_id, status_url=''):
    """Send the confirmation email if the customer gave an address. Never raises."""
    try:
        order = Order.objects.prefetch_related('items').get(pk=order_id)
        if not order.customer_email:
            return False
        subject, body = build_order_confirmation(order, status_url)
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [order.customer_email], fail_silently=False)
        return True
    except Exception:  # noqa: BLE001 - an email problem must never lose or block an order
        logger.exception("Could not send order confirmation email for order %s", order_id)
        return False
