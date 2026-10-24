import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from catalog.models import Category, Product, ProductVariant


class ProductDetailViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='T-Shirts', slug='t-shirts', is_active=True)
        self.product = Product.objects.create(
            category=self.category,
            name='Good Daze Classic Tee',
            slug='good-daze-classic-tee',
            description='Heavyweight 220 GSM combed cotton tee.',
            base_price=Decimal('650.00'),
            is_published=True,
        )
        # Variants across sizes and colors
        self.v_s_black = ProductVariant.objects.create(
            product=self.product,
            sku='GD-TEE-BLK-S',
            size='S',
            color='Black',
            stock_quantity=5,
            is_active=True,
        )
        self.v_s_white = ProductVariant.objects.create(
            product=self.product,
            sku='GD-TEE-WHT-S',
            size='S',
            color='White',
            stock_quantity=2,
            is_active=True,
        )
        self.v_m_black = ProductVariant.objects.create(
            product=self.product,
            sku='GD-TEE-BLK-M',
            size='M',
            color='Black',
            stock_quantity=10,
            is_active=True,
        )
        self.v_l_black = ProductVariant.objects.create(
            product=self.product,
            sku='GD-TEE-BLK-L',
            size='L',
            color='Black',
            stock_quantity=0,
            is_active=True,
        )

    def test_product_detail_view_success(self):
        """Product detail view returns 200, uses correct template, and passes context."""
        url = reverse('catalog:product_detail', args=[self.product.slug])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/product_detail.html')
        self.assertEqual(response.context['product'], self.product)

        # Sizes list should have distinct sizes: L, M, S (sorted alphabetically)
        sizes_list = response.context['sizes_list']
        size_names = [s[0] for s in sizes_list]
        self.assertEqual(size_names, ['L', 'M', 'S'])
        # Verify size 'S' has both black and white variants
        s_variants = dict(sizes_list)['S']
        self.assertEqual(len(s_variants), 2)
        self.assertEqual({v.color for v in s_variants}, {'Black', 'White'})

        # Verify variants_json
        variants_data = json.loads(response.context['variants_json'])
        self.assertEqual(len(variants_data), 4)
        skus = {v['sku'] for v in variants_data}
        self.assertIn('GD-TEE-BLK-S', skus)

        # HTML elements check
        self.assertContains(response, 'Good Daze Classic Tee')
        self.assertContains(response, 'Heavyweight 220 GSM combed cotton tee.')
        self.assertContains(response, 'data-size="S"')
        self.assertContains(response, 'data-size="M"')
        self.assertContains(response, 'data-size="L"')
        self.assertContains(response, 'id="colorSelector"')
        self.assertContains(response, 'id="qtyInput"')
        self.assertContains(response, 'id="addToCartForm"')

    def test_product_detail_unpublished_returns_404(self):
        """Unpublished product should return 404."""
        self.product.is_published = False
        self.product.save()

        url = reverse('catalog:product_detail', args=[self.product.slug])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
