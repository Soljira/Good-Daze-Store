"""Everything that used to need Django admin, now on the website itself."""
import importlib
from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.apps import apps as global_apps
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product, ProductVariant
from orders.models import Order, OrderItem


class SiteAdminBase(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name='Tees', slug='tees')
        self.product = Product.objects.create(category=self.cat, name='Logo Tee', slug='logo-tee',
                                              base_price=Decimal('599'), is_published=True)
        self.variant = ProductVariant.objects.create(product=self.product, sku='LT-M', size='M', color='Black',
                                                     stock_quantity=3)
        self.staff = User.objects.create_user('staffer', 's@example.com', 'pw12345!', is_staff=True)
        self.staff.groups.add(Group.objects.get(name='Store Staff'))
        self.owner = User.objects.create_superuser('owner', 'owner@example.com', 'pw12345!')
        self.buyer = User.objects.create_user('buyer@example.com', 'buyer@example.com', 'pw12345!')

    def make_order(self, qty=2, **kwargs):
        defaults = dict(customer_name='Juan Cruz', customer_phone='09171234567', customer_email='juan@example.com',
                        total_amount=Decimal('1198'), payment_method='gcash', payment_status='awaiting_verification',
                        payment_reference='GC12345', city='Manila', street_address='1 Rizal St')
        defaults.update(kwargs)
        order = Order.objects.create(**defaults)
        OrderItem.objects.create(order=order, variant=self.variant, product_name_snapshot='Logo Tee',
                                 variant_sku_snapshot='LT-M', size_snapshot='M', color_snapshot='Black',
                                 unit_price_snapshot=Decimal('599'), quantity=qty, line_total=Decimal('599') * qty)
        return order

    def detail_url(self, order):
        return reverse('staffpanel:order_detail', args=[order.pk])

    def act(self, order, action):
        return self.client.post(reverse('staffpanel:order_action', args=[order.pk]), {'action': action})


class BlankSlugRegressionTests(SiteAdminBase):
    """The crash: a product/category saved with an empty slug had no URL and broke the product list."""

    def test_models_generate_missing_slugs(self):
        p = Product.objects.create(category=self.cat, name='Sunset Tee', slug='', base_price=1)
        c = Category.objects.create(name='T‑Shirts', slug='')
        self.assertEqual(p.slug, 'sunset-tee')
        self.assertEqual(c.slug, 'tshirts')
        self.assertEqual(Product.objects.create(category=self.cat, name='Sunset Tee', slug='', base_price=1).slug, 'sunset-tee-2')

    def test_data_migration_repairs_existing_blank_rows(self):
        Product.objects.filter(pk=self.product.pk).update(slug='')
        Category.objects.filter(pk=self.cat.pk).update(slug='')
        importlib.import_module('catalog.migrations.0004_fill_blank_slugs').fill_blank_slugs(global_apps, None)
        self.product.refresh_from_db()
        self.cat.refresh_from_db()
        self.assertEqual((self.product.slug, self.cat.slug), ('logo-tee', 'tees'))

    def test_product_list_survives_a_blank_slug(self):
        Product.objects.filter(pk=self.product.pk).update(slug='')
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('staffpanel:product_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('staffpanel:product_edit', args=[self.product.pk])).status_code, 200)


class NoDjangoAdminLinksTests(SiteAdminBase):
    def test_no_manage_page_links_to_django_admin(self):
        order = self.make_order()
        self.client.force_login(self.owner)
        urls = [reverse(n) for n in ('staffpanel:dashboard', 'staffpanel:order_list', 'staffpanel:product_list',
                                     'staffpanel:product_create', 'staffpanel:category_list', 'staffpanel:customer_list',
                                     'staffpanel:team_list', 'staffpanel:team_add', 'staffpanel:category_create')]
        urls += [self.detail_url(order), reverse('staffpanel:product_edit', args=[self.product.pk]),
                 reverse('staffpanel:category_edit', args=[self.cat.pk])]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, url)
            self.assertNotContains(resp, '/admin/', msg_prefix=url)


class OrderListTests(SiteAdminBase):
    def test_lists_and_searches(self):
        a = self.make_order(customer_name='Alice Tan')
        b = self.make_order(customer_name='Bob Lim', customer_phone='09998887777')
        self.client.force_login(self.staff)
        url = reverse('staffpanel:order_list')
        self.assertContains(self.client.get(url), a.reference_number)
        res = self.client.get(url, {'q': 'bob'})
        self.assertContains(res, b.reference_number)
        self.assertNotContains(res, a.reference_number)
        self.assertContains(self.client.get(url, {'q': '09998887777'}), b.reference_number)
        self.assertContains(self.client.get(url, {'q': a.reference_number.lower()}), a.reference_number)

    def test_filters(self):
        paid = self.make_order(payment_status='paid')
        shipped = self.make_order(order_status='shipped')
        self.client.force_login(self.staff)
        url = reverse('staffpanel:order_list')
        res = self.client.get(url, {'payment': 'paid'})
        self.assertContains(res, paid.reference_number)
        self.assertNotContains(res, shipped.reference_number)
        res = self.client.get(url, {'status': 'shipped'})
        self.assertContains(res, shipped.reference_number)
        self.assertNotContains(res, paid.reference_number)

    def test_garbage_filter_values_are_ignored(self):
        order = self.make_order()
        self.client.force_login(self.staff)
        res = self.client.get(reverse('staffpanel:order_list'), {'status': "x' OR 1=1", 'from': 'nonsense'})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, order.reference_number)

    def test_date_range(self):
        old = self.make_order()
        Order.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=30))
        new = self.make_order()
        self.client.force_login(self.staff)
        since = (timezone.now() - timedelta(days=2)).date().isoformat()
        res = self.client.get(reverse('staffpanel:order_list'), {'from': since})
        self.assertContains(res, new.reference_number)
        self.assertNotContains(res, old.reference_number)

    def test_pagination(self):
        for _ in range(27):
            self.make_order()
        self.client.force_login(self.staff)
        url = reverse('staffpanel:order_list')
        self.assertEqual(len(self.client.get(url).context['page'].object_list), 25)
        self.assertEqual(len(self.client.get(url, {'page': 2}).context['page'].object_list), 2)

    def test_buyers_and_anonymous_are_kept_out(self):
        order = self.make_order()
        url = reverse('staffpanel:order_list')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.buyer)
        for u in (url, self.detail_url(order)):
            self.assertEqual(self.client.get(u).status_code, 403)
        self.assertEqual(self.act(order, 'mark_paid').status_code, 403)


class OrderDetailTests(SiteAdminBase):
    def test_shows_everything_needed_to_process_the_order(self):
        order = self.make_order()
        self.client.force_login(self.staff)
        res = self.client.get(self.detail_url(order))
        for text in ('Juan Cruz', '09171234567', 'GC12345', 'Logo Tee', 'LT-M', '1 Rizal St'):
            self.assertContains(res, text)

    def test_saving_shipping_details_and_notes(self):
        order = self.make_order()
        self.client.force_login(self.staff)
        data = {'courier_name': 'J&T Express', 'tracking_number': 'JT123', 'meetup_details': '', 'admin_notes': 'Call first',
                'customer_name': 'Juan Cruz', 'customer_phone': '09171234567', 'customer_email': 'juan@example.com',
                'street_address': '2 Mabini St', 'barangay': '', 'city': 'Manila', 'province': '', 'zip_code': ''}
        resp = self.client.post(self.detail_url(order), data)
        self.assertRedirects(resp, self.detail_url(order))
        order.refresh_from_db()
        self.assertEqual((order.courier_name, order.tracking_number, order.admin_notes, order.street_address),
                         ('J&T Express', 'JT123', 'Call first', '2 Mabini St'))
        self.assertEqual(order.total_amount, Decimal('1198'))  # money fields are untouched

    def test_bad_phone_is_rejected(self):
        order = self.make_order()
        self.client.force_login(self.staff)
        data = {'courier_name': '', 'tracking_number': '', 'meetup_details': '', 'admin_notes': '',
                'customer_name': 'Juan', 'customer_phone': '12345', 'customer_email': '', 'street_address': '',
                'barangay': '', 'city': '', 'province': '', 'zip_code': ''}
        resp = self.client.post(self.detail_url(order), data)
        self.assertEqual(resp.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.customer_phone, '09171234567')

    def test_view_only_staff_cannot_edit_or_act(self):
        from django.contrib.auth.models import Permission
        viewer = User.objects.create_user('viewer', 'v@example.com', 'pw12345!', is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(codename='view_order'))
        order = self.make_order()
        self.client.force_login(viewer)
        res = self.client.get(self.detail_url(order))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'Mark as Paid')
        self.assertEqual(self.client.post(self.detail_url(order), {'admin_notes': 'x'}).status_code, 403)
        self.assertEqual(self.act(order, 'mark_paid').status_code, 403)


class OrderActionTests(SiteAdminBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.staff)

    def test_full_happy_path(self):
        order = self.make_order()
        for action in ('mark_paid', 'confirm', 'ship', 'complete'):
            self.assertRedirects(self.act(order, action), self.detail_url(order))
        order.refresh_from_db()
        self.assertEqual((order.payment_status, order.order_status), ('paid', 'completed'))

    def test_actions_require_post(self):
        order = self.make_order()
        self.assertEqual(self.client.get(reverse('staffpanel:order_action', args=[order.pk])).status_code, 405)

    def test_cancel_returns_stock_exactly_once(self):
        order = self.make_order(qty=2)  # stock is 3 now, as if 2 were already deducted from 5
        self.act(order, 'cancel')
        self.act(order, 'cancel')
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 5)
        order.refresh_from_db()
        self.assertEqual(order.order_status, 'cancelled')

    def test_cancelled_order_cannot_be_shipped_or_marked_paid(self):
        order = self.make_order(order_status='cancelled')
        self.act(order, 'ship')
        self.act(order, 'mark_paid')
        order.refresh_from_db()
        self.assertEqual((order.order_status, order.payment_status), ('cancelled', 'awaiting_verification'))

    def test_completed_order_cannot_be_cancelled(self):
        order = self.make_order(order_status='completed')
        self.act(order, 'cancel')
        order.refresh_from_db()
        self.assertEqual(order.order_status, 'completed')

    def test_refund_only_when_paid(self):
        order = self.make_order(payment_status='unpaid')
        self.act(order, 'refund')
        order.refresh_from_db()
        self.assertEqual(order.payment_status, 'unpaid')
        order.payment_status = 'paid'
        order.save()
        self.act(order, 'refund')
        order.refresh_from_db()
        self.assertEqual(order.payment_status, 'refunded')

    def test_cancelling_a_paid_order_keeps_payment_status_for_manual_refund(self):
        order = self.make_order(payment_status='paid')
        self.act(order, 'cancel')
        order.refresh_from_db()
        self.assertEqual((order.order_status, order.payment_status), ('cancelled', 'paid'))
        self.assertContains(self.client.get(self.detail_url(order)), 'Mark as Refunded')

    def test_unknown_action_changes_nothing(self):
        order = self.make_order()
        self.assertRedirects(self.act(order, 'delete_everything'), self.detail_url(order))
        order.refresh_from_db()
        self.assertEqual(order.order_status, 'pending')

    def test_buttons_follow_the_order_state(self):
        order = self.make_order()
        page = self.client.get(self.detail_url(order))
        self.assertContains(page, 'Mark as Paid')
        self.assertContains(page, 'Cancel order')
        self.act(order, 'mark_paid')
        self.assertNotContains(self.client.get(self.detail_url(order)), 'Mark as Paid')


class CategoryTests(SiteAdminBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.staff)

    def test_create_edit_and_hide(self):
        self.client.post(reverse('staffpanel:category_create'), {'name': 'Hoodies', 'is_active': 'on'})
        hoodies = Category.objects.get(name='Hoodies')
        self.assertEqual(hoodies.slug, 'hoodies')
        self.client.post(reverse('staffpanel:category_edit', args=[hoodies.pk]), {'name': 'Hoodies & Jackets'})
        hoodies.refresh_from_db()
        self.assertEqual((hoodies.name, hoodies.is_active, hoodies.slug), ('Hoodies & Jackets', False, 'hoodies'))

    def test_list_counts_products(self):
        self.assertContains(self.client.get(reverse('staffpanel:category_list')), 'Tees')

    def test_cannot_delete_category_that_has_products(self):
        self.client.post(reverse('staffpanel:category_delete', args=[self.cat.pk]))
        self.assertTrue(Category.objects.filter(pk=self.cat.pk).exists())

    def test_can_delete_empty_category(self):
        empty = Category.objects.create(name='Empty', slug='empty')
        self.client.post(reverse('staffpanel:category_delete', args=[empty.pk]))
        self.assertFalse(Category.objects.filter(pk=empty.pk).exists())

    def test_delete_needs_post(self):
        self.assertEqual(self.client.get(reverse('staffpanel:category_delete', args=[self.cat.pk])).status_code, 405)


class ProductDeleteTests(SiteAdminBase):
    def test_delete_removes_product_but_keeps_order_history(self):
        order = self.make_order()
        self.client.force_login(self.staff)
        self.client.post(reverse('staffpanel:product_delete', args=[self.product.pk]))
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())
        item = order.items.get()
        self.assertIsNone(item.variant)
        self.assertEqual(item.product_name_snapshot, 'Logo Tee')

    def test_delete_needs_post_and_staff(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('staffpanel:product_delete', args=[self.product.pk])).status_code, 405)
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.post(reverse('staffpanel:product_delete', args=[self.product.pk])).status_code, 403)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())


class CustomerTests(SiteAdminBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.staff)

    def test_lists_buyers_only_and_searches(self):
        page = self.client.get(reverse('staffpanel:customer_list'))
        self.assertContains(page, 'buyer@example.com')
        self.assertNotContains(page, 'staffer')
        self.assertNotContains(self.client.get(reverse('staffpanel:customer_list'), {'q': 'zzz'}), 'buyer@example.com')

    def test_disable_and_reenable_a_customer(self):
        url = reverse('staffpanel:account_toggle_active', args=[self.buyer.pk])
        self.client.post(url)
        self.buyer.refresh_from_db()
        self.assertFalse(self.buyer.is_active)
        self.client.logout()
        self.assertFalse(self.client.login(username='buyer@example.com', password='pw12345!'))
        self.client.force_login(self.staff)
        self.client.post(url)
        self.buyer.refresh_from_db()
        self.assertTrue(self.buyer.is_active)

    def test_staff_cannot_disable_staff_or_owner(self):
        for target in (self.owner, self.staff):
            self.client.post(reverse('staffpanel:account_toggle_active', args=[target.pk]))
            target.refresh_from_db()
            self.assertTrue(target.is_active)


class TeamTests(SiteAdminBase):
    def new_member(self, **kw):
        data = {'username': 'helper', 'email': 'helper@example.com', 'password1': 'S0methingLong!', 'password2': 'S0methingLong!'}
        data.update(kw)
        return data

    def test_only_the_owner_can_manage_the_team(self):
        self.client.force_login(self.staff)
        for name in ('staffpanel:team_list', 'staffpanel:team_add'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        self.assertEqual(self.client.post(reverse('staffpanel:team_add'), self.new_member()).status_code, 403)
        self.assertFalse(User.objects.filter(username='helper').exists())

    def test_owner_adds_a_limited_staff_account(self):
        self.client.force_login(self.owner)
        self.client.post(reverse('staffpanel:team_add'), self.new_member())
        helper = User.objects.get(username='helper')
        self.assertTrue(helper.is_staff)
        self.assertFalse(helper.is_superuser)
        self.assertTrue(helper.groups.filter(name='Store Staff').exists())
        self.assertTrue(helper.has_perm('catalog.add_product'))
        self.assertFalse(helper.has_perm('auth.add_user'))

    def test_validation(self):
        self.client.force_login(self.owner)
        url = reverse('staffpanel:team_add')
        for bad in ({'username': 'staffer'}, {'email': 'S@example.com'}, {'password2': 'different'}, {'password1': '123', 'password2': '123'}):
            self.client.post(url, self.new_member(**bad))
            self.assertFalse(User.objects.filter(username='helper').exists(), bad)

    def test_owner_can_disable_a_staff_account_but_not_themselves(self):
        self.client.force_login(self.owner)
        self.client.post(reverse('staffpanel:account_toggle_active', args=[self.staff.pk]))
        self.staff.refresh_from_db()
        self.assertFalse(self.staff.is_active)
        self.client.post(reverse('staffpanel:account_toggle_active', args=[self.owner.pk]))
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.is_active)

    def test_team_link_only_shown_to_owner(self):
        self.client.force_login(self.staff)
        self.assertNotContains(self.client.get(reverse('staffpanel:dashboard')), reverse('staffpanel:team_list'))
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse('staffpanel:dashboard')), reverse('staffpanel:team_list'))


@override_settings(DEBUG=True)
class TestBuyerCommandTests(SiteAdminBase):
    def run_cmd(self, **kw):
        out = StringIO()
        call_command('create_test_buyer', stdout=out, **kw)
        return out.getvalue()

    def test_creates_a_working_buyer_with_prefilled_checkout(self):
        out = self.run_cmd()
        self.assertIn('buyer@example.com', out)
        self.assertIn('testbuyer123', out)
        self.assertEqual(User.objects.filter(email='buyer@example.com').count(), 1)  # reused, not duplicated
        self.assertFalse(User.objects.get(email='buyer@example.com').is_staff)
        # sign in the way a customer does (email + password) and open checkout
        resp = self.client.post(reverse('accounts:login'), {'username': 'buyer@example.com', 'password': 'testbuyer123'})
        self.assertEqual(resp.status_code, 302)
        self.client.post(reverse('cart:cart_add', args=[self.variant.pk]), {'quantity': 1})
        page = self.client.get(reverse('orders:checkout'))
        self.assertContains(page, 'Quezon City')
        self.assertContains(page, '09171234567')

    def test_is_idempotent_and_resets_the_password(self):
        self.run_cmd(email='demo@example.com', password='first-pass-1')
        self.run_cmd(email='demo@example.com', password='second-pass-2')
        self.assertEqual(User.objects.filter(email='demo@example.com').count(), 1)
        self.assertTrue(self.client.login(username='demo@example.com', password='second-pass-2'))

    def test_refuses_on_a_live_site_and_for_staff_emails(self):
        with override_settings(DEBUG=False):
            with self.assertRaises(CommandError):
                self.run_cmd()
        with self.assertRaises(CommandError):
            self.run_cmd(email='owner@example.com')  # an existing staff account's email
        self.assertEqual(User.objects.filter(email='owner@example.com').count(), 1)


class EndToEndTests(SiteAdminBase):
    def test_buyer_orders_then_staff_processes_it_entirely_on_the_site(self):
        self.client.force_login(self.buyer)
        self.client.post(reverse('cart:cart_add', args=[self.variant.pk]), {'quantity': 2})
        data = {'customer_name': 'Test Buyer', 'customer_phone': '09171234567', 'customer_email': 'buyer@example.com',
                'street_address': '1 St', 'barangay': 'B', 'city': 'QC', 'province': 'NCR', 'zip_code': '1100',
                'fulfillment_method': 'courier', 'payment_method': 'gcash', 'checkout_token': 'e' * 32}
        self.client.post(reverse('orders:checkout'), data)
        order = Order.objects.get()
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 1)

        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('staffpanel:dashboard')), order.reference_number)
        for action in ('mark_paid', 'confirm', 'ship'):
            self.act(order, action)
        self.client.post(self.detail_url(order), {
            'courier_name': 'LBC', 'tracking_number': 'LBC999', 'meetup_details': '', 'admin_notes': '',
            'customer_name': 'Test Buyer', 'customer_phone': '09171234567', 'customer_email': 'buyer@example.com',
            'street_address': '1 St', 'barangay': 'B', 'city': 'QC', 'province': 'NCR', 'zip_code': '1100'})
        self.act(order, 'complete')
        order.refresh_from_db()
        self.assertEqual((order.payment_status, order.order_status, order.tracking_number), ('paid', 'completed', 'LBC999'))

        # ...and the customer sees the result on the public tracking page
        self.client.logout()
        res = self.client.post(reverse('orders:order_status_lookup'),
                               {'reference_number': order.reference_number, 'customer_phone': '09171234567'})
        self.assertContains(res, 'LBC999')


class GrantAccessTests(SiteAdminBase):
    def test_owner_can_give_an_empty_staff_account_store_access(self):
        bare = User.objects.create_user('bare', 'bare@example.com', 'pw12345!', is_staff=True)
        self.client.force_login(bare)
        self.assertEqual(self.client.get(reverse('staffpanel:product_list')).status_code, 403)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse('staffpanel:team_list')), 'Grant store access')
        self.client.post(reverse('staffpanel:team_grant_access', args=[bare.pk]))
        self.client.force_login(bare)
        self.assertEqual(self.client.get(reverse('staffpanel:product_list')).status_code, 200)
        self.assertFalse(User.objects.get(pk=bare.pk).is_superuser)

    def test_only_the_owner_can_grant_and_never_to_buyers(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse('staffpanel:team_grant_access', args=[self.staff.pk])).status_code, 403)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(reverse('staffpanel:team_grant_access', args=[self.buyer.pk])).status_code, 404)
