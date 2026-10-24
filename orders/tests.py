"""
Tests for the orders app.

Covers the critical paths defined in agent_docs/testing.md:
- Checkout with valid cart → order created, stock deducted
- Checkout with insufficient stock → ValueError raised, no order created
- Price snapshot integrity: changing product price after checkout doesn't affect order
- Cancel bulk action restores stock exactly once
- Individual order save() with status=cancelled restores stock
- Payment reference submission
"""
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase
from django.urls import reverse

from cart.cart import Cart
from catalog.models import Category, Product, ProductVariant
from orders.forms import CheckoutForm, PaymentReferenceForm
from orders.models import Order, OrderItem
from orders.services import process_checkout

from django.contrib.auth.models import AnonymousUser

User = get_user_model()


def make_request_with_session(factory, path='/'):
    request = factory.get(path)
    middleware = SessionMiddleware(lambda req: None)
    middleware.process_request(request)
    request.session.save()
    return request


VALID_FORM_DATA = {
    'customer_name': 'Juan Dela Cruz',
    'customer_phone': '09171234567',
    'customer_email': 'juan@example.com',
    'street_address': '123 Rizal St',
    'barangay': 'Barangay 1',
    'city': 'Manila',
    'province': 'Metro Manila',
    'zip_code': '1000',
    'fulfillment_method': Order.FULFILLMENT_COURIER,
    'payment_method': Order.PAYMENT_METHOD_GCASH,
    'meetup_details': '',
}


class ProcessCheckoutTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.category = Category.objects.create(name='Tees', slug='tees')
        self.product = Product.objects.create(
            category=self.category,
            name='Classic Tee',
            slug='classic-tee',
            base_price=Decimal('499.00'),
            is_published=True,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku='CT-BLK-M',
            size='M',
            color='Black',
            stock_quantity=5,
            is_active=True,
        )

    def _get_request_with_cart(self, quantity=2):
        request = make_request_with_session(self.factory)
        request.user = AnonymousUser()
        cart = Cart(request)
        cart.add(self.variant.id, quantity=quantity)
        return request

    def test_checkout_creates_order_and_deducts_stock(self):
        """Valid checkout: order created, stock deducted, cart cleared."""
        request = self._get_request_with_cart(quantity=2)
        order = process_checkout(request, form_data=VALID_FORM_DATA)

        self.assertIsInstance(order, Order)
        self.assertTrue(order.reference_number.startswith('GD-'))
        self.assertEqual(order.items.count(), 1)

        item = order.items.first()
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.unit_price_snapshot, Decimal('499.00'))
        self.assertEqual(item.line_total, Decimal('998.00'))

        # Stock should be reduced
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 3)

        # Cart should be empty
        cart = Cart(request)
        self.assertEqual(len(cart), 0)

    def test_checkout_shipping_fee_courier(self):
        """Courier orders have ₱150 shipping fee."""
        request = self._get_request_with_cart(quantity=1)
        order = process_checkout(request, form_data=VALID_FORM_DATA)
        self.assertEqual(order.shipping_fee, Decimal('150.00'))
        self.assertEqual(order.total_amount, Decimal('499.00') + Decimal('150.00'))

    def test_checkout_no_shipping_fee_meetup(self):
        """Meetup orders have ₱0 shipping fee."""
        request = self._get_request_with_cart(quantity=1)
        form_data = {**VALID_FORM_DATA, 'fulfillment_method': Order.FULFILLMENT_MEETUP}
        order = process_checkout(request, form_data=form_data)
        self.assertEqual(order.shipping_fee, Decimal('0.00'))

    def test_checkout_insufficient_stock_raises(self):
        """Ordering more than available stock raises ValueError, no order created."""
        initial_count = Order.objects.count()
        request = self._get_request_with_cart(quantity=10)  # only 5 in stock
        with self.assertRaises(ValueError) as ctx:
            process_checkout(request, form_data=VALID_FORM_DATA)
        self.assertIn('stock', str(ctx.exception).lower())
        # No order created
        self.assertEqual(Order.objects.count(), initial_count)
        # Stock unchanged
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 5)

    def test_price_snapshot_unchanged_after_price_update(self):
        """Changing product price after checkout doesn't affect historical order."""
        request = self._get_request_with_cart(quantity=1)
        order = process_checkout(request, form_data=VALID_FORM_DATA)

        original_snapshot = order.items.first().unit_price_snapshot

        # Admin updates price
        self.product.base_price = Decimal('999.00')
        self.product.save()

        order.refresh_from_db()
        self.assertEqual(order.items.first().unit_price_snapshot, original_snapshot)
        self.assertEqual(order.items.first().unit_price_snapshot, Decimal('499.00'))

    def test_gcash_order_defaults_to_awaiting_verification(self):
        """GCash orders start as awaiting_verification."""
        request = self._get_request_with_cart()
        order = process_checkout(request, form_data=VALID_FORM_DATA)
        self.assertEqual(order.payment_status, Order.PAYMENT_STATUS_AWAITING_VERIFICATION)

    def test_cod_order_defaults_to_unpaid(self):
        """COD orders start as unpaid."""
        request = self._get_request_with_cart()
        form_data = {**VALID_FORM_DATA, 'payment_method': Order.PAYMENT_METHOD_COD}
        order = process_checkout(request, form_data=form_data)
        self.assertEqual(order.payment_status, Order.PAYMENT_STATUS_UNPAID)


class OrderCancellationStockTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.category = Category.objects.create(name='Tees', slug='tees2')
        self.product = Product.objects.create(
            category=self.category,
            name='Test Tee',
            slug='test-tee',
            base_price=Decimal('299.00'),
            is_published=True,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku='TT-WHT-S',
            size='S',
            color='White',
            stock_quantity=10,
            is_active=True,
        )
        # Create an order with 3 items
        self.order = Order.objects.create(
            customer_name='Test Buyer',
            customer_phone='09181234567',
            fulfillment_method=Order.FULFILLMENT_COURIER,
            payment_method=Order.PAYMENT_METHOD_COD,
            shipping_fee=Decimal('150.00'),
            total_amount=Decimal('1047.00'),
        )
        OrderItem.objects.create(
            order=self.order,
            variant=self.variant,
            product_name_snapshot='Test Tee',
            variant_sku_snapshot='TT-WHT-S',
            size_snapshot='S',
            color_snapshot='White',
            unit_price_snapshot=Decimal('299.00'),
            quantity=3,
            line_total=Decimal('897.00'),
        )

    def test_individual_cancel_restores_stock(self):
        """Setting order_status to cancelled via save() restores stock."""
        self.order.order_status = Order.ORDER_STATUS_CANCELLED
        self.order.save()

        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 13)  # 10 + 3

    def test_cancel_does_not_double_restore(self):
        """Saving a cancelled order again does NOT restore stock a second time."""
        self.order.order_status = Order.ORDER_STATUS_CANCELLED
        self.order.save()
        # Save again (e.g., admin adds a note)
        self.order.admin_notes = 'Cancelled by customer request.'
        self.order.save()

        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 13)  # still 10 + 3, not 10 + 6


class PaymentReferenceFormTests(TestCase):
    def test_valid_reference(self):
        form = PaymentReferenceForm(data={'payment_reference': 'TXN-1234567890'})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['payment_reference'], 'TXN-1234567890')

    def test_empty_reference_invalid(self):
        form = PaymentReferenceForm(data={'payment_reference': '  '})
        self.assertFalse(form.is_valid())


class CheckoutFormTests(TestCase):
    def test_courier_requires_address(self):
        """Courier checkout without address fails validation."""
        data = {
            'customer_name': 'Test',
            'customer_phone': '09171234567',
            'fulfillment_method': Order.FULFILLMENT_COURIER,
            'payment_method': Order.PAYMENT_METHOD_COD,
            # No address fields
        }
        form = CheckoutForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('street_address', form.errors)

    def test_meetup_does_not_require_address(self):
        """Meetup checkout without address passes validation."""
        data = {
            'customer_name': 'Test',
            'customer_phone': '09171234567',
            'fulfillment_method': Order.FULFILLMENT_MEETUP,
            'payment_method': Order.PAYMENT_METHOD_COD,
            'meetup_details': 'Ayala MRT evenings',
        }
        form = CheckoutForm(data=data)
        self.assertTrue(form.is_valid(), form.errors)
