from decimal import Decimal
import secrets
from django.conf import settings
from django.db import models, transaction


def generate_reference_number():
    """Generate unguessable order reference in GD-<8 uppercase hex chars> format (e.g. GD-A3F2B91C)."""
    return f"GD-{secrets.token_hex(4).upper()}"


class Order(models.Model):
    # Fulfillment methods
    FULFILLMENT_COURIER = 'courier'
    FULFILLMENT_MEETUP = 'meetup'
    FULFILLMENT_CHOICES = [
        (FULFILLMENT_COURIER, 'Courier'),
        (FULFILLMENT_MEETUP, 'Meetup'),
    ]

    # Order fulfillment statuses
    ORDER_STATUS_PENDING = 'pending'
    ORDER_STATUS_CONFIRMED = 'confirmed'
    ORDER_STATUS_PROCESSING = 'processing'
    ORDER_STATUS_SHIPPED = 'shipped'
    ORDER_STATUS_COMPLETED = 'completed'
    ORDER_STATUS_CANCELLED = 'cancelled'
    ORDER_STATUS_CHOICES = [
        (ORDER_STATUS_PENDING, 'Pending'),
        (ORDER_STATUS_CONFIRMED, 'Confirmed'),
        (ORDER_STATUS_PROCESSING, 'Processing'),
        (ORDER_STATUS_SHIPPED, 'Shipped'),
        (ORDER_STATUS_COMPLETED, 'Completed'),
        (ORDER_STATUS_CANCELLED, 'Cancelled'),
    ]

    # Payment methods
    PAYMENT_METHOD_COD = 'cod'
    PAYMENT_METHOD_GCASH = 'gcash'
    PAYMENT_METHOD_BANK_TRANSFER = 'bank_transfer'
    PAYMENT_METHOD_CHOICES = [
        (PAYMENT_METHOD_COD, 'Cash on Delivery (COD)'),
        (PAYMENT_METHOD_GCASH, 'GCash'),
        (PAYMENT_METHOD_BANK_TRANSFER, 'Bank Transfer'),
    ]

    # Payment statuses
    PAYMENT_STATUS_UNPAID = 'unpaid'
    PAYMENT_STATUS_AWAITING_VERIFICATION = 'awaiting_verification'
    PAYMENT_STATUS_PAID = 'paid'
    PAYMENT_STATUS_FAILED = 'failed'
    PAYMENT_STATUS_REFUNDED = 'refunded'
    PAYMENT_STATUS_CHOICES = [
        (PAYMENT_STATUS_UNPAID, 'Unpaid'),
        (PAYMENT_STATUS_AWAITING_VERIFICATION, 'Awaiting Verification'),
        (PAYMENT_STATUS_PAID, 'Paid'),
        (PAYMENT_STATUS_FAILED, 'Failed'),
        (PAYMENT_STATUS_REFUNDED, 'Refunded'),
    ]

    # Order reference and customer details
    reference_number = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        db_index=True,
        help_text='Unguessable public order reference format GD-<8 hex chars>'
    )
    # Buyer account link (null for guest orders)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
        verbose_name='Buyer Account',
    )
    customer_name = models.CharField(max_length=255, verbose_name='Full Name')
    customer_phone = models.CharField(max_length=20, verbose_name='Phone Number')
    customer_email = models.EmailField(blank=True, default='', verbose_name='Email Address')

    # Delivery address fields (blank=True to support meetup orders)
    street_address = models.CharField(max_length=255, blank=True, default='', verbose_name='Street Address')
    barangay = models.CharField(max_length=100, blank=True, default='', verbose_name='Barangay')
    city = models.CharField(max_length=100, blank=True, default='', verbose_name='City / Municipality')
    province = models.CharField(max_length=100, blank=True, default='', verbose_name='Province')
    zip_code = models.CharField(max_length=10, blank=True, default='', verbose_name='ZIP Code')

    # Fulfillment and payment
    fulfillment_method = models.CharField(
        max_length=20,
        choices=FULFILLMENT_CHOICES,
        default=FULFILLMENT_COURIER,
    )
    courier_name = models.CharField(
        max_length=100,
        blank=True,
        default='',
        verbose_name='Courier',
        help_text='e.g. J&T Express, LBC (filled in by admin when shipped)',
    )
    meetup_details = models.TextField(
        blank=True,
        default='',
        verbose_name='Meetup Details',
        help_text='Agreed meetup location, date, and time for meetup orders.',
    )
    shipping_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )

    # Status tracking (fulfillment vs payment — independent fields)
    order_status = models.CharField(
        max_length=20,
        choices=ORDER_STATUS_CHOICES,
        default=ORDER_STATUS_PENDING,
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
    )
    payment_status = models.CharField(
        max_length=30,
        choices=PAYMENT_STATUS_CHOICES,
        default=PAYMENT_STATUS_UNPAID,
    )
    # Customer-submitted payment reference (GCash ref number or bank transfer ref)
    payment_reference = models.CharField(
        max_length=100,
        blank=True,
        default='',
        verbose_name='Payment Reference',
        help_text='GCash transaction reference or bank transfer reference number submitted by customer.',
    )

    # Fulfillment extras and administration
    tracking_number = models.CharField(max_length=100, blank=True, default='')
    # One-time token from the checkout form; makes double-submits/back-button resubmits idempotent.
    checkout_token = models.CharField(max_length=64, unique=True, null=True, blank=True, editable=False)
    admin_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'

    def __str__(self):
        return self.reference_number

    def save(self, *args, **kwargs):
        # Auto-generate reference number on first save
        if not self.reference_number:
            ref = generate_reference_number()
            while Order.objects.filter(reference_number=ref).exists():
                ref = generate_reference_number()
            self.reference_number = ref

        # Stock is restored (once) when order_status transitions to 'cancelled'.
        # Only applies to updates, not initial creation.
        restore_stock = False
        if self.pk:
            previous = Order.objects.filter(pk=self.pk).values_list('order_status', flat=True).first()
            if (
                previous is not None
                and previous != Order.ORDER_STATUS_CANCELLED
                and self.order_status == Order.ORDER_STATUS_CANCELLED
            ):
                restore_stock = True

        with transaction.atomic():
            if restore_stock:
                from catalog.models import ProductVariant
                for item in self.items.exclude(variant__isnull=True):
                    # Lock the variant row (not joined with items) to avoid lost updates
                    variant = ProductVariant.objects.select_for_update().get(pk=item.variant_id)
                    variant.stock_quantity += item.quantity
                    variant.save(update_fields=['stock_quantity'])
            super().save(*args, **kwargs)

    def get_items_subtotal(self):
        """Calculate and return subtotal of all items in this order."""
        return sum((item.line_total for item in self.items.all()), Decimal('0.00'))


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
    )
    variant = models.ForeignKey(
        'catalog.ProductVariant',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='order_items',
    )
    product_name_snapshot = models.CharField(max_length=255)
    variant_sku_snapshot = models.CharField(max_length=50)
    size_snapshot = models.CharField(max_length=20)
    color_snapshot = models.CharField(max_length=50, blank=True, default='')
    unit_price_snapshot = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['id']
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'

    def __str__(self):
        return self.product_name_snapshot

    def save(self, *args, **kwargs):
        if self.line_total is None and self.unit_price_snapshot is not None and self.quantity is not None:
            self.line_total = self.unit_price_snapshot * self.quantity
        super().save(*args, **kwargs)
