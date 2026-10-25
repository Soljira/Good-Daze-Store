import shutil
import tempfile
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from unittest import mock

from PIL import Image

from django.contrib.auth.models import Group, Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from catalog.models import Category, Product, ProductImage, ProductVariant
from orders.models import Order
from orders.services import process_checkout

def make_image(fmt='PNG', size=(60, 40), mode='RGB', color=(200, 30, 30), **save_kwargs):
    buf = BytesIO()
    Image.new(mode, size, color).save(buf, fmt, **save_kwargs)
    return buf.getvalue()


def png(name='shirt.png', content=None):
    return SimpleUploadedFile(name, content or make_image(), content_type='image/png')


class PanelTestBase(TestCase):
    def setUp(self):
        # Photos are written to a throw-away folder, never to the real media directory
        self.media_root = tempfile.mkdtemp()
        override = override_settings(MEDIA_ROOT=self.media_root)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(shutil.rmtree, self.media_root, True)
        self.cat = Category.objects.create(name='Tees', slug='tees')
        self.product = Product.objects.create(
            category=self.cat, name='Logo Tee', slug='logo-tee', base_price=Decimal('599'), is_published=True)
        self.variant = ProductVariant.objects.create(
            product=self.product, sku='LT-M-BLK', size='M', color='Black', stock_quantity=5)
        self.staff = User.objects.create_user('owner', 'o@example.com', 'pw12345!', is_staff=True)
        self.staff.groups.add(Group.objects.get(name='Store Staff'))
        self.buyer = User.objects.create_user('buyer', 'b@example.com', 'pw12345!')

    def post_data(self, **overrides):
        """A complete valid POST for the product form (1 existing variant, no photos)."""
        data = {
            'name': 'Logo Tee', 'category': self.cat.pk, 'base_price': '599.00', 'description': 'd',
            'material': '', 'fit_notes': '', 'is_published': 'on',
            'variants-TOTAL_FORMS': '2', 'variants-INITIAL_FORMS': '1', 'variants-MIN_NUM_FORMS': '0', 'variants-MAX_NUM_FORMS': '1000',
            'variants-0-id': self.variant.pk, 'variants-0-product': self.product.pk, 'variants-0-sku': 'LT-M-BLK',
            'variants-0-size': 'M', 'variants-0-color': 'Black', 'variants-0-price_override': '',
            'variants-0-stock_quantity': '5', 'variants-0-is_active': 'on',
            'variants-1-id': '', 'variants-1-product': self.product.pk, 'variants-1-sku': '', 'variants-1-size': '',
            'variants-1-color': '', 'variants-1-price_override': '', 'variants-1-stock_quantity': '0', 'variants-1-is_active': 'on',
            'images-TOTAL_FORMS': '0', 'images-INITIAL_FORMS': '0', 'images-MIN_NUM_FORMS': '0', 'images-MAX_NUM_FORMS': '1000',
        }
        data.update(overrides)
        return data


class RoleSeparationTests(PanelTestBase):
    def test_staff_cannot_add_to_cart(self):
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('cart:cart_add', args=[self.variant.pk]), {'quantity': 1})
        self.assertRedirects(resp, reverse('staffpanel:dashboard'), fetch_redirect_response=False)
        self.assertEqual(self.client.session.get('cart', {}), {})

    def test_staff_cannot_open_checkout_or_cart(self):
        self.client.force_login(self.staff)
        for name in ('orders:checkout', 'cart:cart_detail'):
            self.assertRedirects(self.client.get(reverse(name)), reverse('staffpanel:dashboard'),
                                 fetch_redirect_response=False)
        self.assertEqual(Order.objects.count(), 0)

    def test_checkout_service_refuses_staff_even_if_view_is_bypassed(self):
        request = mock.Mock(user=self.staff, session={'cart': {str(self.variant.pk): 1}})
        with self.assertRaises(ValueError):
            process_checkout(request, form_data={})

    def test_superuser_is_also_barred_from_ordering(self):
        boss = User.objects.create_superuser('boss', 'boss@example.com', 'pw12345!')
        self.client.force_login(boss)
        self.assertEqual(self.client.get(reverse('orders:checkout')).status_code, 302)

    def test_buyer_can_still_use_cart(self):
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.variant.pk]), {'quantity': 1})
        self.assertTrue(self.client.session.get('cart'))
        self.assertEqual(self.client.get(reverse('cart:cart_detail')).status_code, 200)

    def test_buyer_account_page_redirects_staff_to_manage(self):
        self.client.force_login(self.staff)
        self.assertRedirects(self.client.get(reverse('accounts:dashboard')), reverse('staffpanel:dashboard'),
                             fetch_redirect_response=False)

    def test_staff_login_lands_on_manage_dashboard(self):
        resp = self.client.post(reverse('accounts:login'), {'username': 'owner', 'password': 'pw12345!'}, follow=True)
        self.assertEqual(resp.redirect_chain[-1][0], reverse('staffpanel:dashboard'))

    def test_nav_differs_by_role(self):
        self.client.force_login(self.staff)
        home = self.client.get(reverse('storefront:home'))
        self.assertContains(home, 'Manage Store')
        self.assertNotContains(home, 'site-nav__cart')
        self.client.force_login(self.buyer)
        home = self.client.get(reverse('storefront:home'))
        self.assertNotContains(home, 'Manage Store')
        self.assertContains(home, 'site-nav__cart')

    def test_product_page_shows_edit_link_to_staff_only(self):
        url = reverse('catalog:product_detail', args=[self.product.slug])
        edit_url = reverse('staffpanel:product_edit', args=[self.product.pk])
        self.client.force_login(self.staff)
        page = self.client.get(url)
        self.assertContains(page, edit_url)
        self.assertContains(page, 'ordering is turned off')
        self.client.force_login(self.buyer)
        self.assertNotContains(self.client.get(url), edit_url)


class AccessControlTests(PanelTestBase):
    URLS = ('staffpanel:dashboard', 'staffpanel:product_list', 'staffpanel:product_create')

    def test_anonymous_is_sent_to_login(self):
        for name in self.URLS:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn('/accounts/login/', resp['Location'])

    def test_buyers_get_403(self):
        self.client.force_login(self.buyer)
        for name in self.URLS + ('staffpanel:product_edit',):
            url = reverse(name, args=[self.product.pk]) if name.endswith('edit') else reverse(name)
            self.assertEqual(self.client.get(url).status_code, 403, name)

    def test_staff_without_product_permissions_gets_403(self):
        weak = User.objects.create_user('weak', 'w@example.com', 'pw12345!', is_staff=True)
        self.client.force_login(weak)
        self.assertEqual(self.client.get(reverse('staffpanel:dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('staffpanel:product_create')).status_code, 403)
        self.assertEqual(self.client.get(reverse('staffpanel:product_edit', args=[self.product.pk])).status_code, 403)

    def test_store_staff_group_can_use_every_page(self):
        self.client.force_login(self.staff)
        for name in self.URLS:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse('staffpanel:product_edit', args=[self.product.pk])).status_code, 200)


class DashboardAndListTests(PanelTestBase):
    def test_dashboard_counts(self):
        ProductVariant.objects.create(product=self.product, sku='LT-L', size='L', stock_quantity=0)
        ProductVariant.objects.create(product=self.product, sku='LT-S', size='S', stock_quantity=2)
        Product.objects.create(category=self.cat, name='Draft', slug='draft', base_price=1, is_published=False)
        Order.objects.create(customer_name='A', customer_phone='09171234567', total_amount=100,
                             payment_method='gcash', payment_status='awaiting_verification')
        self.client.force_login(self.staff)
        ctx = self.client.get(reverse('staffpanel:dashboard')).context
        self.assertEqual(ctx['pending_orders'], 1)
        self.assertEqual(ctx['awaiting_payment'], 1)
        self.assertEqual(ctx['low_stock'], 1)
        self.assertEqual(ctx['out_of_stock'], 1)
        self.assertEqual(ctx['draft_products'], 1)

    def test_product_list_shows_stock_and_search_filters(self):
        Product.objects.create(category=self.cat, name='Zip Hoodie', slug='zip', base_price=1000)
        self.client.force_login(self.staff)
        page = self.client.get(reverse('staffpanel:product_list'))
        self.assertContains(page, 'Logo Tee')
        self.assertContains(page, 'Zip Hoodie')
        found = self.client.get(reverse('staffpanel:product_list'), {'q': 'hoodie'})
        self.assertContains(found, 'Zip Hoodie')
        self.assertNotContains(found, 'Logo Tee')


class CreateProductTests(PanelTestBase):
    def create_data(self, **overrides):
        data = {
            'name': 'Sunset Tee', 'category': self.cat.pk, 'base_price': '649', 'description': 'Nice',
            'material': '100% cotton', 'fit_notes': 'Oversized', 'is_published': 'on',
            'variants-TOTAL_FORMS': '3', 'variants-INITIAL_FORMS': '0', 'variants-MIN_NUM_FORMS': '0', 'variants-MAX_NUM_FORMS': '1000',
            'images-TOTAL_FORMS': '0', 'images-INITIAL_FORMS': '0', 'images-MIN_NUM_FORMS': '0', 'images-MAX_NUM_FORMS': '1000',
        }
        for i, (size, color, stock) in enumerate([('S', 'Gray', '4'), ('M', 'Gray', '6'), ('', '', '0')]):
            data.update({f'variants-{i}-sku': '', f'variants-{i}-size': size, f'variants-{i}-color': color,
                         f'variants-{i}-stock_quantity': stock, f'variants-{i}-price_override': '',
                         f'variants-{i}-is_active': 'on', f'variants-{i}-id': '', f'variants-{i}-product': ''})
        data.update(overrides)
        return data

    def test_create_product_with_variants_generates_slug_and_skus(self):
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('staffpanel:product_create'), self.create_data())
        product = Product.objects.get(name='Sunset Tee')
        self.assertRedirects(resp, reverse('staffpanel:product_edit', args=[product.pk]))
        self.assertEqual(product.slug, 'sunset-tee')
        self.assertEqual(product.material, '100% cotton')
        skus = set(product.variants.values_list('sku', flat=True))
        self.assertEqual(len(skus), 2)
        self.assertTrue(all(s.startswith('SUNSET-TEE-GRAY-') for s in skus))

    def test_same_name_gets_unique_slug(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('staffpanel:product_create'), self.create_data(name='Logo Tee'))
        self.assertTrue(Product.objects.filter(slug='logo-tee-2').exists())

    def test_created_published_product_appears_in_shop(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('staffpanel:product_create'), self.create_data())
        self.client.logout()
        self.assertContains(self.client.get(reverse('catalog:product_list')), 'Sunset Tee')

    def test_unpublished_product_stays_hidden(self):
        data = self.create_data()
        del data['is_published']
        self.client.force_login(self.staff)
        self.client.post(reverse('staffpanel:product_create'), data)
        self.client.logout()
        self.assertNotContains(self.client.get(reverse('catalog:product_list')), 'Sunset Tee')

    def test_invalid_price_is_rejected_and_nothing_saved(self):
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('staffpanel:product_create'), self.create_data(base_price='0'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'more than ₱0')
        self.assertFalse(Product.objects.filter(name='Sunset Tee').exists())

    def test_duplicate_size_and_color_shows_friendly_error(self):
        data = self.create_data()
        data.update({'variants-1-size': 'S', 'variants-1-color': 'Gray'})
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('staffpanel:product_create'), data)
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Product.objects.filter(name='Sunset Tee').exists())

    def test_warns_when_published_without_stock(self):
        data = self.create_data()
        data.update({'variants-0-stock_quantity': '0', 'variants-1-stock_quantity': '0'})
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('staffpanel:product_create'), data, follow=True)
        self.assertContains(resp, 'no variant in stock')


class EditProductTests(PanelTestBase):
    def test_edit_details_price_and_stock(self):
        self.client.force_login(self.staff)
        data = self.post_data(name='Logo Tee v2', base_price='699.00', material='Heavy cotton')
        data['variants-0-stock_quantity'] = '12'
        self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), data)
        self.product.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(self.product.name, 'Logo Tee v2')
        self.assertEqual(self.product.slug, 'logo-tee')  # URL stays stable
        self.assertEqual(self.product.base_price, Decimal('699.00'))
        self.assertEqual(self.product.material, 'Heavy cotton')
        self.assertEqual(self.variant.stock_quantity, 12)

    def test_add_variant_while_editing(self):
        self.client.force_login(self.staff)
        data = self.post_data()
        data.update({'variants-1-size': 'XL', 'variants-1-color': 'Black', 'variants-1-stock_quantity': '3'})
        self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), data)
        self.assertTrue(self.product.variants.filter(size='XL', color='Black', stock_quantity=3).exists())

    def test_remove_variant(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]),
                         self.post_data(**{'variants-0-DELETE': 'on'}))
        self.assertFalse(ProductVariant.objects.filter(pk=self.variant.pk).exists())

    def test_unpublish_hides_product_from_shop(self):
        self.client.force_login(self.staff)
        data = self.post_data()
        del data['is_published']
        self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), data)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('catalog:product_detail', args=[self.product.slug])).status_code, 404)

    def test_buyer_cannot_post_edits(self):
        self.client.force_login(self.buyer)
        resp = self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), self.post_data(name='Hacked'))
        self.assertEqual(resp.status_code, 403)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, 'Logo Tee')


class PhotoUploadTests(PanelTestBase):
    def image_data(self, upload, **extra):
        data = self.post_data(**{'images-TOTAL_FORMS': '1', 'images-0-id': '', 'images-0-product': self.product.pk,
                                 'images-0-alt_text': 'Front view', 'images-0-sort_order': '0'})
        data['images-0-image'] = upload
        data.update(extra)
        return data

    def upload(self, upload, **extra):
        self.client.force_login(self.staff)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]),
                                    self.image_data(upload, **extra))

    def stored_files(self):
        return [p for p in Path(self.media_root).rglob('*') if p.is_file()]

    def test_valid_photo_is_saved_on_this_servers_disk(self):
        self.upload(png('My Shirt (final).PNG'))
        image = self.product.images.get()
        self.assertEqual(image.alt_text, 'Front view')
        files = self.stored_files()
        self.assertEqual(len(files), 1)
        self.assertTrue(image.image.name.startswith('products/'))
        self.assertTrue(image.image.name.endswith('.webp'))
        self.assertNotIn('shirt', image.image.name.lower())  # the client's file name is never used
        self.assertTrue(image.image.url.startswith('/media/products/'))
        with Image.open(files[0]) as saved:
            self.assertEqual(saved.format, 'WEBP')

    def test_large_photos_are_downscaled_keeping_proportions(self):
        self.upload(png('big.png', make_image(size=(3200, 2000))))
        with Image.open(self.stored_files()[0]) as saved:
            self.assertEqual(max(saved.size), 1600)
            self.assertEqual(saved.size, (1600, 1000))

    def test_small_photos_are_not_enlarged(self):
        self.upload(png('small.png', make_image(size=(300, 200))))
        with Image.open(self.stored_files()[0]) as saved:
            self.assertEqual(saved.size, (300, 200))

    def test_phone_photo_rotation_is_applied(self):
        exif = Image.Exif()
        exif[0x0112] = 6  # "rotate 90 degrees": how portrait phone photos are stored
        sideways = make_image('JPEG', size=(200, 100), exif=exif)
        self.upload(SimpleUploadedFile('IMG_0001.jpg', sideways, content_type='image/jpeg'))
        with Image.open(self.stored_files()[0]) as saved:
            self.assertEqual(saved.size, (100, 200))

    def test_transparent_png_keeps_its_transparency(self):
        self.upload(png('logo.png', make_image(mode='RGBA', color=(0, 0, 0, 0))))
        with Image.open(self.stored_files()[0]) as saved:
            self.assertIn('A', saved.getbands())

    def test_photo_is_served_with_long_cache_headers(self):
        self.upload(png())
        resp = self.client.get(self.product.images.get().image.url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'image/webp')
        self.assertIn('immutable', resp['Cache-Control'])

    def test_shop_page_shows_the_uploaded_photo(self):
        self.upload(png())
        self.client.logout()
        page = self.client.get(reverse('catalog:product_detail', args=[self.product.slug]))
        self.assertContains(page, '/media/products/')

    def test_media_urls_cannot_escape_the_media_folder(self):
        for url in ('/media/../config/settings.py', '/media/..%2Fconfig%2Fsettings.py', '/media/%2e%2e/manage.py'):
            resp = self.client.get(url)
            self.assertIn(resp.status_code, (400, 404), url)  # refused either way
            self.assertNotIn(b'SECRET_KEY', resp.content, url)

    def test_text_file_pretending_to_be_an_image_is_rejected(self):
        bad = SimpleUploadedFile('virus.png', b'MZ not an image at all', content_type='image/png')
        resp = self.upload(bad)
        self.assertContains(resp, 'not a valid image')
        self.assertEqual(self.stored_files(), [])
        self.assertEqual(self.product.images.count(), 0)

    def test_truncated_image_is_rejected(self):
        resp = self.upload(png('cut.png', make_image(size=(400, 400))[:60]))
        self.assertContains(resp, 'not a valid image')
        self.assertEqual(self.stored_files(), [])

    def test_wrong_extension_is_rejected(self):
        resp = self.upload(SimpleUploadedFile('notes.pdf', make_image(), content_type='application/pdf'))
        self.assertContains(resp, 'JPG, PNG, WebP or GIF')
        self.assertEqual(self.stored_files(), [])

    def test_oversized_file_is_rejected(self):
        big = SimpleUploadedFile('big.png', make_image() + b'\x00' * (5 * 1024 * 1024), content_type='image/png')
        resp = self.upload(big)
        self.assertContains(resp, 'under 5 MB')
        self.assertEqual(self.stored_files(), [])

    def test_picture_with_huge_dimensions_is_rejected(self):
        # Tiny file on disk, enormous when decoded: a classic way to exhaust a server's memory
        bomb = png('bomb.png', make_image('PNG', size=(9000, 9000), mode='L', color=0))
        resp = self.upload(bomb)
        self.assertContains(resp, 'too large')
        self.assertEqual(self.stored_files(), [])

    def test_disk_write_failure_saves_nothing_and_explains(self):
        with mock.patch('django.core.files.storage.FileSystemStorage._save', side_effect=OSError(28, 'No space left on device')):
            resp = self.upload(png(), name='Should Not Save')
        self.assertContains(resp, 'could not be saved on the server')
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, 'Logo Tee')

    def test_replacing_a_photo_removes_the_old_file(self):
        self.upload(png())
        old = self.product.images.get()
        old_path = Path(old.image.path)
        self.assertTrue(old_path.exists())
        data = self.post_data(**{'images-TOTAL_FORMS': '1', 'images-INITIAL_FORMS': '1', 'images-0-id': old.pk,
                                 'images-0-product': self.product.pk, 'images-0-alt_text': 'New', 'images-0-sort_order': '0',
                                 'images-0-image': png('new.png', make_image(color=(0, 0, 200)))})
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), data)
        self.assertFalse(old_path.exists())
        self.assertEqual(len(self.stored_files()), 1)

    def test_removing_a_photo_deletes_its_file(self):
        self.upload(png())
        image = self.product.images.get()
        data = self.post_data(**{'images-TOTAL_FORMS': '1', 'images-INITIAL_FORMS': '1', 'images-0-id': image.pk,
                                 'images-0-product': self.product.pk, 'images-0-alt_text': '', 'images-0-sort_order': '0',
                                 'images-0-DELETE': 'on'})
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), data)
        self.assertEqual(self.product.images.count(), 0)
        self.assertEqual(self.stored_files(), [])

    def test_deleting_a_product_deletes_its_photo_files(self):
        self.upload(png())
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('staffpanel:product_delete', args=[self.product.pk]))
        self.assertEqual(self.stored_files(), [])

    def test_a_rolled_back_save_never_deletes_the_existing_file(self):
        self.upload(png())
        old = self.product.images.get()
        old_path = Path(old.image.path)
        data = self.post_data(**{'images-TOTAL_FORMS': '1', 'images-INITIAL_FORMS': '1', 'images-0-id': old.pk,
                                 'images-0-product': self.product.pk, 'images-0-alt_text': 'x', 'images-0-sort_order': '0',
                                 'images-0-image': png('new.png')})
        data['variants-0-size'] = ''  # invalid: the whole form is refused
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), data)
        self.assertTrue(old_path.exists())

    def test_existing_photo_can_be_removed_and_page_lists_it(self):
        image = ProductImage.objects.create(product=self.product, image='sample/front.webp', alt_text='Front')
        self.client.force_login(self.staff)
        page = self.client.get(reverse('staffpanel:product_edit', args=[self.product.pk]))
        self.assertContains(page, 'sample/front.webp')
        data = self.post_data(**{'images-TOTAL_FORMS': '1', 'images-INITIAL_FORMS': '1', 'images-0-id': image.pk,
                                 'images-0-product': self.product.pk, 'images-0-alt_text': 'Front',
                                 'images-0-sort_order': '0', 'images-0-DELETE': 'on'})
        self.client.post(reverse('staffpanel:product_edit', args=[self.product.pk]), data)
        self.assertEqual(self.product.images.count(), 0)


class NoThirdPartyImageServiceTests(TestCase):
    def test_cloudinary_is_gone(self):
        from django.conf import settings
        self.assertNotIn('cloudinary', settings.INSTALLED_APPS)
        self.assertNotIn('cloudinary_storage', settings.INSTALLED_APPS)
        self.assertEqual(settings.STORAGES['default']['BACKEND'], 'django.core.files.storage.FileSystemStorage')
        with self.assertRaises(ImportError):
            import cloudinary  # noqa: F401

    def test_deploy_check_warns_when_photos_would_be_wiped_on_redeploy(self):
        from django.conf import settings
        from django.core.checks import run_checks
        ids = lambda: [m.id for m in run_checks(include_deployment_checks=True)]  # noqa: E731
        with override_settings(MEDIA_ROOT=settings.BASE_DIR / 'media'):
            self.assertIn('gooddaze.W002', ids())
        with override_settings(MEDIA_ROOT=Path(tempfile.gettempdir()) / 'volume' / 'media'):
            self.assertNotIn('gooddaze.W002', ids())


class CreateStoreOwnerCommandTests(TestCase):
    def test_creates_limited_staff_account(self):
        call_command('create_store_owner', username='ate', email='ate@example.com', password='longenough1', stdout=StringIO())
        user = User.objects.get(username='ate')
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.groups.filter(name='Store Staff').exists())
        self.assertTrue(user.has_perm('catalog.add_product'))
        self.assertFalse(user.has_perm('auth.delete_user'))
        self.assertFalse(user.has_perm('orders.delete_order'))

    def test_rejects_short_password(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command('create_store_owner', username='x', email='x@example.com', password='short')
