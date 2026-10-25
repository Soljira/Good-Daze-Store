"""
The order workflow for the Manage Store screens.

Each action is a single, explicit button on the order page (no bulk actions), and each has rules about
when it is allowed so an order can't be pushed into a nonsensical state. Cancelling goes through
Order.save(), which returns the stock exactly once.
"""
from orders.models import Order

O, P = Order, Order

OPEN_STATUSES = (O.ORDER_STATUS_PENDING, O.ORDER_STATUS_CONFIRMED, O.ORDER_STATUS_PROCESSING)
UNSETTLED_PAYMENT = (O.PAYMENT_STATUS_UNPAID, O.PAYMENT_STATUS_AWAITING_VERIFICATION, O.PAYMENT_STATUS_FAILED)


def _not_closed(o):
    return o.order_status not in (O.ORDER_STATUS_CANCELLED, O.ORDER_STATUS_COMPLETED)


# key: (button label, css modifier, confirm text or '', allowed(order), field, new value, success message)
ACTIONS = {
    'mark_paid': ('Mark as Paid', 'success',
                  'Only continue if you have checked the actual GCash / bank / cash payment for this order.',
                  lambda o: o.order_status != O.ORDER_STATUS_CANCELLED and o.payment_status in UNSETTLED_PAYMENT,
                  'payment_status', O.PAYMENT_STATUS_PAID, 'marked as paid'),
    'mark_failed': ('Payment failed', 'secondary', 'Mark this payment as failed?',
                    lambda o: o.payment_status in (O.PAYMENT_STATUS_UNPAID, O.PAYMENT_STATUS_AWAITING_VERIFICATION),
                    'payment_status', O.PAYMENT_STATUS_FAILED, 'payment marked as failed'),
    'confirm': ('Confirm order', 'primary', '',
                lambda o: o.order_status == O.ORDER_STATUS_PENDING,
                'order_status', O.ORDER_STATUS_CONFIRMED, 'confirmed'),
    'processing': ('Start processing', 'secondary', '',
                   lambda o: o.order_status in (O.ORDER_STATUS_PENDING, O.ORDER_STATUS_CONFIRMED),
                   'order_status', O.ORDER_STATUS_PROCESSING, 'set to processing'),
    'ship': ('Mark as Shipped', 'info', '',
             lambda o: o.order_status in OPEN_STATUSES,
             'order_status', O.ORDER_STATUS_SHIPPED, 'marked as shipped'),
    'complete': ('Mark as Completed', 'success', '',
                 lambda o: _not_closed(o) and o.order_status != O.ORDER_STATUS_PENDING,
                 'order_status', O.ORDER_STATUS_COMPLETED, 'marked as completed'),
    'cancel': ('Cancel order', 'danger',
               'Cancel this order? The items go back into stock. This cannot be undone.',
               _not_closed, 'order_status', O.ORDER_STATUS_CANCELLED, 'cancelled and the stock was returned'),
    'refund': ('Mark as Refunded', 'danger',
               'Only continue once the money has actually been sent back to the customer.',
               lambda o: o.payment_status == O.PAYMENT_STATUS_PAID,
               'payment_status', O.PAYMENT_STATUS_REFUNDED, 'marked as refunded'),
}


def available_actions(order):
    """Buttons to show for this order right now: [(key, label, css, confirm_text)]."""
    return [(key, label, css, confirm) for key, (label, css, confirm, allowed, *_rest) in ACTIONS.items()
            if allowed(order)]


def apply_action(order, key):
    """Run one action. Returns (ok, message). Never changes anything if the action isn't allowed."""
    spec = ACTIONS.get(key)
    if spec is None:
        return False, 'Unknown action.'
    label, _css, _confirm, allowed, field, value, done = spec
    if not allowed(order):
        return False, f'{order.reference_number}: "{label}" is not available for this order right now.'
    setattr(order, field, value)
    order.save(update_fields=[field, 'updated_at'])
    return True, f'{order.reference_number} {done}.'
