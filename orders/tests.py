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


# --- Regression tests added for admin cancel / throttle / settings-driven config ---
from django.contrib.admin.sites import site as admin_site
from django.contrib.auth.models import User
from django.contrib.messages.storage.fallback import FallbackStorage
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from catalog.models import Category, Product, ProductVariant
from orders.admin import OrderAdmin
from orders.models import Order, OrderItem


def _make_order(qty=2, stock_after_checkout=3):
    cat = Category.objects.create(name='Tees', slug='tees')
    prod = Product.objects.create(category=cat, name='Tee', slug='tee', base_price=100, is_published=True)
    variant = ProductVariant.objects.create(product=prod, size='M', stock_quantity=stock_after_checkout, sku='TEE-M')
    order = Order.objects.create(
        customer_name='A', customer_phone='09171234567', total_amount=200,
        payment_method=Order.PAYMENT_METHOD_COD,
    )
    OrderItem.objects.create(
        order=order, variant=variant, product_name_snapshot='Tee', variant_sku_snapshot='TEE-M',
        size_snapshot='M', unit_price_snapshot=100, quantity=qty, line_total=100 * qty,
    )
    return order, variant


class CancelRestoresStockOnceTests(TestCase):
    def test_admin_cancel_action_restores_stock_exactly_once(self):
        order, variant = _make_order(qty=2, stock_after_checkout=3)
        request = RequestFactory().post('/')
        request.user = User.objects.create_superuser('root', 'r@example.com', 'pw')
        request.session = {}
        request._messages = FallbackStorage(request)
        OrderAdmin(Order, admin_site).cancel_orders(request, Order.objects.filter(pk=order.pk))
        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, 5)

    def test_cancelling_twice_does_not_restore_twice(self):
        order, variant = _make_order(qty=2, stock_after_checkout=3)
        order.order_status = Order.ORDER_STATUS_CANCELLED
        order.save()
        order.save()
        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, 5)


@override_settings(CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
                   ORDER_LOOKUP_MAX_ATTEMPTS=3)
class OrderLookupThrottleTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_repeated_failed_lookups_get_throttled(self):
        url = reverse('orders:order_status_lookup')
        data = {'reference_number': 'GD-00000000', 'customer_phone': '09171234567'}
        for _ in range(3):
            self.assertEqual(self.client.post(url, data).status_code, 200)
        self.assertEqual(self.client.post(url, data).status_code, 429)


class PaymentDetailsFromSettingsTests(TestCase):
    @override_settings(PAYMENT_DETAILS={
        'gcash_number': '0999 000 1111', 'gcash_account_name': 'X',
        'bank_name': 'Y', 'bank_account_number': '9', 'bank_account_name': 'Z',
    })
    def test_confirmation_page_uses_configured_gcash_number(self):
        order, _ = _make_order()
        order.payment_method = Order.PAYMENT_METHOD_GCASH
        order.save()
        resp = self.client.get(reverse('orders:order_confirmation', args=[order.reference_number]))
        self.assertContains(resp, '0999 000 1111')


# ======================================================================================
# Added: idempotent checkout, confirmation email, admin buttons, staff group, deploy check
# ======================================================================================
from django.core import mail
from django.core.checks import run_checks
from django.contrib.auth.models import Group, Permission

CHECKOUT_POST = {
    'customer_name': 'Juan Dela Cruz', 'customer_phone': '09171234567', 'customer_email': 'juan@example.com',
    'street_address': '123 Rizal St', 'barangay': 'Brgy 1', 'city': 'Manila', 'province': 'Metro Manila',
    'zip_code': '1000', 'fulfillment_method': 'courier', 'payment_method': 'gcash',
}


class _ShopMixin:
    def make_shop(self, stock=5):
        cat = Category.objects.create(name='Tees', slug='tees')
        prod = Product.objects.create(category=cat, name='Classic Tee', slug='classic-tee',
                                      base_price=Decimal('499.00'), is_published=True)
        self.variant = ProductVariant.objects.create(product=prod, sku='CT-M', size='M', color='Black',
                                                     stock_quantity=stock, is_active=True)

    def add_to_cart(self, qty=2):
        self.client.post(reverse('cart:cart_add', args=[self.variant.id]), {'quantity': qty})


class IdempotentCheckoutTests(_ShopMixin, TestCase):
    def setUp(self):
        self.make_shop(stock=5)

    def test_checkout_page_includes_a_token(self):
        self.add_to_cart()
        resp = self.client.get(reverse('orders:checkout'))
        self.assertContains(resp, 'name="checkout_token"')

    def test_resubmitting_same_form_does_not_create_second_order(self):
        self.add_to_cart(2)
        token = 'a' * 32
        first = self.client.post(reverse('orders:checkout'), {**CHECKOUT_POST, 'checkout_token': token})
        self.assertEqual(first.status_code, 302)
        # Browser back button / double tap: same form, same token
        second = self.client.post(reverse('orders:checkout'), {**CHECKOUT_POST, 'checkout_token': token})
        self.assertEqual(second.status_code, 302)
        self.assertEqual(first['Location'], second['Location'])
        self.assertEqual(Order.objects.count(), 1)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 3)  # deducted once, not twice

    def test_service_returns_existing_order_for_known_token(self):
        self.add_to_cart(1)
        token = 'b' * 32
        self.client.post(reverse('orders:checkout'), {**CHECKOUT_POST, 'checkout_token': token})
        # Simulate a racing twin that still holds the old cart snapshot
        self.add_to_cart(1)
        request = RequestFactory().post('/')
        request.session = self.client.session
        request.user = AnonymousUser()
        form = CheckoutForm({**CHECKOUT_POST, 'checkout_token': token})
        self.assertTrue(form.is_valid())
        order = process_checkout(request, form_data=form.cleaned_data)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(order.checkout_token, token)


class OrderConfirmationEmailTests(_ShopMixin, TestCase):
    def setUp(self):
        self.make_shop()

    def _checkout(self, **overrides):
        self.add_to_cart(1)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse('orders:checkout'), {**CHECKOUT_POST, **overrides})

    def test_email_sent_with_reference_total_and_payment_instructions(self):
        self._checkout()
        self.assertEqual(len(mail.outbox), 1)
        order = Order.objects.get()
        msg = mail.outbox[0]
        self.assertEqual(msg.to, ['juan@example.com'])
        self.assertIn(order.reference_number, msg.subject)
        self.assertIn(str(order.total_amount), msg.body)
        self.assertIn('GCash', msg.body)

    def test_no_email_when_customer_gave_none(self):
        self._checkout(customer_email='')
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(Order.objects.count(), 1)

    def test_email_failure_never_blocks_the_order(self):
        from unittest import mock
        with mock.patch('orders.emails.send_mail', side_effect=OSError('smtp down')):
            resp = self._checkout()
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)


class AdminOrderButtonTests(_ShopMixin, TestCase):
    def setUp(self):
        self.order = Order.objects.create(customer_name='A', customer_phone='09171234567', total_amount=100,
                                          payment_method='gcash', payment_status='awaiting_verification')
        self.staff = User.objects.create_user('owner', 'o@example.com', 'pw12345!', is_staff=True)
        self.staff.groups.add(Group.objects.get(name='Store Staff'))
        self.paid_url = reverse('admin:orders_order_mark_paid', args=[self.order.pk])
        self.ship_url = reverse('admin:orders_order_mark_shipped', args=[self.order.pk])

    def test_mark_paid_requires_post(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.paid_url).status_code, 405)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'awaiting_verification')

    def test_mark_paid_and_shipped_buttons_work(self):
        self.client.force_login(self.staff)
        self.client.post(self.paid_url)
        self.client.post(self.ship_url)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'paid')
        self.assertEqual(self.order.order_status, 'shipped')

    def test_cancelled_order_cannot_be_shipped(self):
        self.order.order_status = 'cancelled'
        self.order.save()
        self.client.force_login(self.staff)
        self.client.post(self.ship_url)
        self.order.refresh_from_db()
        self.assertEqual(self.order.order_status, 'cancelled')

    def test_staff_without_change_permission_is_refused(self):
        weak = User.objects.create_user('weak', 'w@example.com', 'pw12345!', is_staff=True)
        self.client.force_login(weak)
        self.assertIn(self.client.post(self.paid_url).status_code, (302, 403))
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'awaiting_verification')

    def test_order_page_shows_buttons(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse('admin:orders_order_change', args=[self.order.pk]))
        self.assertContains(resp, 'Mark as Paid')
        self.assertContains(resp, 'Mark as Shipped')


class StoreStaffGroupTests(TestCase):
    def setUp(self):
        self.group = Group.objects.get(name='Store Staff')
        self.codes = set(self.group.permissions.values_list('content_type__app_label', 'codename'))

    def test_staff_can_manage_catalog(self):
        for code in ('add_product', 'change_productvariant', 'delete_productimage', 'change_category'):
            self.assertIn(('catalog', code), self.codes)

    def test_staff_can_view_and_update_but_not_create_or_delete_orders(self):
        self.assertIn(('orders', 'view_order'), self.codes)
        self.assertIn(('orders', 'change_order'), self.codes)
        self.assertNotIn(('orders', 'delete_order'), self.codes)
        self.assertNotIn(('orders', 'add_order'), self.codes)

    def test_staff_has_no_user_or_permission_management(self):
        self.assertFalse([c for app, c in self.codes if app in ('auth', 'accounts', 'admin', 'sessions')])


class PlaceholderDeployCheckTests(TestCase):
    def _ids(self):
        return [m.id for m in run_checks(include_deployment_checks=True) if m.id == 'gooddaze.W001']

    def test_warns_while_placeholders_are_configured(self):
        self.assertTrue(self._ids())

    def test_clean_once_real_values_are_set(self):
        from django.test import override_settings
        real = {'gcash_number': '0999 888 7777', 'gcash_account_name': 'X', 'bank_name': 'Y',
                'bank_account_number': '0001-0002', 'bank_account_name': 'Z'}
        with override_settings(PAYMENT_DETAILS=real, CONTACT_EMAIL='hello@gooddaze.ph', CONTACT_PHONE='+63 999 888 7777'):
            self.assertFalse(self._ids())
