from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from catalog.models import Category, Product


class StorefrontViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='T-Shirts', slug='t-shirts', is_active=True)
        self.inactive_category = Category.objects.create(name='Hidden', slug='hidden', is_active=False)

    def test_home_view_empty_products(self):
        """Home view returns 200 and shows empty state when no published products exist."""
        response = self.client.get(reverse('storefront:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storefront/home.html')
        self.assertContains(response, 'GOOD DAZE')
        self.assertContains(response, 'Filipino Streetwear')
        self.assertContains(response, 'New drops coming soon')
        self.assertEqual(list(response.context['featured_products']), [])
        self.assertIn(self.category, response.context['categories'])
        self.assertNotIn(self.inactive_category, response.context['categories'])

    def test_home_view_with_products(self):
        """Home view orders products by -created_at, limits to 8, and filters published only."""
        # Create 10 products
        products = []
        for i in range(10):
            p = Product.objects.create(
                category=self.category,
                name=f'Product {i}',
                slug=f'product-{i}',
                base_price=Decimal('799.00'),
                is_published=True,
            )
            products.append(p)

        # Create 1 unpublished product
        Product.objects.create(
            category=self.category,
            name='Draft Product',
            slug='draft-product',
            base_price=Decimal('999.00'),
            is_published=False,
        )

        response = self.client.get(reverse('storefront:home'))
        self.assertEqual(response.status_code, 200)
        featured = response.context['featured_products']
        self.assertEqual(len(featured), 8)
        # Should be ordered by -created_at (newest first)
        self.assertEqual(featured[0].slug, 'product-9')
        # Draft product must not be included
        slugs = [p.slug for p in featured]
        self.assertNotIn('draft-product', slugs)
        # Should contain product cards and prices
        self.assertContains(response, 'Product 9')
        self.assertContains(response, '₱799.00')

    def test_faq_view(self):
        """FAQ view renders correctly with all key questions."""
        response = self.client.get(reverse('storefront:faq'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storefront/faq.html')
        self.assertContains(response, 'Frequently Asked Questions')
        self.assertContains(response, 'Paano mag-order?')
        self.assertContains(response, 'Anong payment methods ang accepted?')
        self.assertContains(response, 'Gaano katagal ang shipping?')
        self.assertContains(response, 'Pwede ba mag-meetup?')
        self.assertContains(response, 'Paano ko mache-check yung order ko?')
        self.assertContains(response, 'Pwede ba mag-cancel ng order?')
        self.assertContains(response, 'Ano ang return/exchange policy?')
        self.assertContains(response, 'May size chart ba kayo?')

    def test_shipping_returns_view(self):
        """Shipping and Returns view renders policy details."""
        response = self.client.get(reverse('storefront:shipping_returns'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storefront/shipping_returns.html')
        self.assertContains(response, 'Shipping & Returns')
        # Also check for the page heading in the template body
        self.assertContains(response, 'Shipping Policy')
        self.assertContains(response, '₱150 flat rate')
        self.assertContains(response, 'Metro Manila')
        self.assertContains(response, 'Provincial')
        self.assertContains(response, 'Meetup')
        self.assertContains(response, '3 days')

    def test_about_view(self):
        """About view renders brand story and core values."""
        response = self.client.get(reverse('storefront:about'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storefront/about.html')
        self.assertContains(response, 'About Good Daze')
        self.assertContains(response, 'Filipino streetwear brand')
        self.assertContains(response, 'Quality')
        self.assertContains(response, 'Affordability')
        self.assertContains(response, 'Community')
        self.assertContains(response, 'Filipino Pride')

    def test_contact_view(self):
        """Contact view renders contact methods and business hours."""
        response = self.client.get(reverse('storefront:contact'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storefront/contact.html')
        self.assertContains(response, 'Contact Us')
        self.assertContains(response, 'Facebook')
        self.assertContains(response, 'TikTok')
        self.assertContains(response, 'Email')
        self.assertContains(response, 'Phone / Viber')
        self.assertContains(response, '10:00 AM – 7:00 PM')
        self.assertContains(response, '24 hours')


# --- Contact details come from settings ---
from django.test import TestCase as _TC, override_settings as _os


class ContactPageSettingsTests(_TC):
    @_os(CONTACT_EMAIL='hello@gooddaze.ph', CONTACT_PHONE='+63 999 111 2222')
    def test_contact_page_uses_configured_details(self):
        resp = self.client.get('/contact/')
        self.assertContains(resp, 'hello@gooddaze.ph')
        self.assertContains(resp, 'tel:+639991112222')
