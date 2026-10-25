from decimal import Decimal
from django.conf import settings
from django.contrib.messages import get_messages
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase, modify_settings, override_settings
from django.urls import include, path, reverse

from catalog.models import Category, Product, ProductVariant
from cart.cart import Cart
from cart.context_processors import cart_context

# Test URL patterns — must include ALL namespaced apps referenced in base.html
urlpatterns = [
    path('', include('storefront.urls')),
    path('', include('catalog.urls')),
    path('', include('orders.urls')),
    path('accounts/', include('accounts.urls')),
    path('manage/', include('staffpanel.urls')),
    path('cart/', include('cart.urls')),
]


class CartClassTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.category = Category.objects.create(name="T-Shirts", slug="t-shirts")
        self.product = Product.objects.create(
            category=self.category,
            name="Classic Tee",
            slug="classic-tee",
            base_price=Decimal("499.00"),
            is_published=True,
        )
        self.variant1 = ProductVariant.objects.create(
            product=self.product,
            sku="CT-BLK-M",
            size="M",
            color="Black",
            stock_quantity=10,
            is_active=True,
        )
        self.variant2 = ProductVariant.objects.create(
            product=self.product,
            sku="CT-BLK-L",
            size="L",
            color="Black",
            price_override=Decimal("549.00"),
            stock_quantity=5,
            is_active=True,
        )

    def _get_request_with_session(self):
        request = self.factory.get('/')
        middleware = SessionMiddleware(lambda req: None)
        middleware.process_request(request)
        request.session.save()
        return request

    def test_cart_initialization(self):
        request = self._get_request_with_session()
        cart = Cart(request)
        self.assertEqual(len(cart), 0)
        self.assertEqual(cart.get_subtotal(), Decimal("0.00"))

    def test_cart_add_and_len(self):
        request = self._get_request_with_session()
        cart = Cart(request)
        cart.add(self.variant1.id, quantity=2)
        self.assertEqual(len(cart), 2)
        self.assertEqual(cart.cart[str(self.variant1.id)], 2)

        # Adding same variant increments quantity
        cart.add(self.variant1.id, quantity=3)
        self.assertEqual(len(cart), 5)
        self.assertEqual(cart.cart[str(self.variant1.id)], 5)

    def test_cart_update(self):
        request = self._get_request_with_session()
        cart = Cart(request)
        cart.add(self.variant1.id, quantity=2)
        cart.update(self.variant1.id, quantity=4)
        self.assertEqual(cart.cart[str(self.variant1.id)], 4)

        # Update to 0 removes item
        cart.update(self.variant1.id, quantity=0)
        self.assertNotIn(str(self.variant1.id), cart.cart)

    def test_cart_remove(self):
        request = self._get_request_with_session()
        cart = Cart(request)
        cart.add(self.variant1.id, quantity=2)
        cart.remove(self.variant1.id)
        self.assertNotIn(str(self.variant1.id), cart.cart)
        self.assertEqual(len(cart), 0)

    def test_cart_clear(self):
        request = self._get_request_with_session()
        cart = Cart(request)
        cart.add(self.variant1.id, quantity=2)
        cart.add(self.variant2.id, quantity=1)
        self.assertEqual(len(cart), 3)

        cart.clear()
        self.assertEqual(len(cart), 0)
        self.assertEqual(cart.cart, {})

    def test_cart_iter_and_subtotal(self):
        request = self._get_request_with_session()
        cart = Cart(request)
        cart.add(self.variant1.id, quantity=2)  # 2 * 499 = 998.00
        cart.add(self.variant2.id, quantity=1)  # 1 * 549 = 549.00

        items = list(cart)
        self.assertEqual(len(items), 2)

        expected_subtotal = Decimal("1547.00")
        self.assertEqual(cart.get_subtotal(), expected_subtotal)

        item1 = next(item for item in items if item['variant_id'] == self.variant1.id)
        self.assertEqual(item1['price'], Decimal("499.00"))
        self.assertEqual(item1['total'], Decimal("998.00"))
        self.assertEqual(item1['quantity'], 2)

        item2 = next(item for item in items if item['variant_id'] == self.variant2.id)
        self.assertEqual(item2['price'], Decimal("549.00"))
        self.assertEqual(item2['total'], Decimal("549.00"))

    def test_get_variant_ids(self):
        request = self._get_request_with_session()
        cart = Cart(request)
        cart.add(self.variant1.id, quantity=1)
        cart.add(self.variant2.id, quantity=2)
        variant_ids = cart.get_variant_ids()
        self.assertIn(self.variant1.id, variant_ids)
        self.assertIn(self.variant2.id, variant_ids)


@override_settings(ROOT_URLCONF='cart.tests')
@modify_settings(INSTALLED_APPS={'append': 'cart'})
class CartViewsTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="T-Shirts", slug="t-shirts")
        self.product = Product.objects.create(
            category=self.category,
            name="Classic Tee",
            slug="classic-tee",
            base_price=Decimal("499.00"),
            is_published=True,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku="CT-BLK-M",
            size="M",
            color="Black",
            stock_quantity=5,
            is_active=True,
        )

    def test_cart_detail_empty(self):
        response = self.client.get(reverse('cart:cart_detail'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your cart is empty")
        self.assertContains(response, "Continue Shopping")

    def test_cart_detail_post_not_allowed(self):
        response = self.client.post(reverse('cart:cart_detail'))
        self.assertEqual(response.status_code, 405)

    def test_cart_add_success(self):
        response = self.client.post(
            reverse('cart:cart_add', args=[self.variant.id]),
            {'quantity': 2},
        )
        self.assertRedirects(response, reverse('cart:cart_detail'))
        session = self.client.session
        self.assertEqual(session.get('cart', {}).get(str(self.variant.id)), 2)

    def test_cart_add_get_not_allowed(self):
        response = self.client.get(reverse('cart:cart_add', args=[self.variant.id]))
        self.assertEqual(response.status_code, 405)

    def test_cart_add_exceeding_stock(self):
        response = self.client.post(
            reverse('cart:cart_add', args=[self.variant.id]),
            {'quantity': 10},
        )
        self.assertRedirects(response, reverse('cart:cart_detail'))
        session = self.client.session
        # Item should not be added
        self.assertNotIn(str(self.variant.id), session.get('cart', {}))

    def test_cart_add_out_of_stock(self):
        self.variant.stock_quantity = 0
        self.variant.save()
        response = self.client.post(
            reverse('cart:cart_add', args=[self.variant.id]),
            {'quantity': 1},
        )
        self.assertRedirects(response, reverse('cart:cart_detail'))
        session = self.client.session
        self.assertNotIn(str(self.variant.id), session.get('cart', {}))

    def test_cart_update_success(self):
        # First add
        self.client.post(reverse('cart:cart_add', args=[self.variant.id]), {'quantity': 1})
        # Then update
        response = self.client.post(
            reverse('cart:cart_update', args=[self.variant.id]),
            {'quantity': 3},
        )
        self.assertRedirects(response, reverse('cart:cart_detail'))
        session = self.client.session
        self.assertEqual(session.get('cart', {}).get(str(self.variant.id)), 3)

    def test_cart_update_caps_at_stock(self):
        self.client.post(reverse('cart:cart_add', args=[self.variant.id]), {'quantity': 1})
        response = self.client.post(
            reverse('cart:cart_update', args=[self.variant.id]),
            {'quantity': 10},  # stock is 5
        )
        self.assertRedirects(response, reverse('cart:cart_detail'))
        session = self.client.session
        self.assertEqual(session.get('cart', {}).get(str(self.variant.id)), 5)

    def test_cart_update_zero_removes_item(self):
        self.client.post(reverse('cart:cart_add', args=[self.variant.id]), {'quantity': 2})
        response = self.client.post(
            reverse('cart:cart_update', args=[self.variant.id]),
            {'quantity': 0},
        )
        self.assertRedirects(response, reverse('cart:cart_detail'))
        session = self.client.session
        self.assertNotIn(str(self.variant.id), session.get('cart', {}))

    def test_cart_remove_success(self):
        self.client.post(reverse('cart:cart_add', args=[self.variant.id]), {'quantity': 2})
        response = self.client.post(reverse('cart:cart_remove', args=[self.variant.id]))
        self.assertRedirects(response, reverse('cart:cart_detail'))
        session = self.client.session
        self.assertNotIn(str(self.variant.id), session.get('cart', {}))

    def test_cart_remove_get_not_allowed(self):
        response = self.client.get(reverse('cart:cart_remove', args=[self.variant.id]))
        self.assertEqual(response.status_code, 405)

    def test_cart_detail_renders_items(self):
        self.client.post(reverse('cart:cart_add', args=[self.variant.id]), {'quantity': 2})
        response = self.client.get(reverse('cart:cart_detail'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Tee")
        self.assertContains(response, "Black")
        self.assertContains(response, "₱499.00")
        self.assertContains(response, "₱998.00")
        self.assertContains(response, "Proceed to Checkout")

    def test_cart_context_processor(self):
        request = RequestFactory().get('/')
        middleware = SessionMiddleware(lambda req: None)
        middleware.process_request(request)
        request.session.save()
        context = cart_context(request)
        self.assertIn('cart', context)
        self.assertIsInstance(context['cart'], Cart)
