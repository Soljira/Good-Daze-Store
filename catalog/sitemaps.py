from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Category, Product


class ProductSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return Product.objects.filter(is_published=True).exclude(slug='')

    def location(self, obj):
        return reverse('catalog:product_detail', args=[obj.slug])

    def lastmod(self, obj):
        return obj.created_at


class CategorySitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.6

    def items(self):
        return Category.objects.filter(is_active=True).exclude(slug='')

    def location(self, obj):
        return reverse('catalog:product_by_category', args=[obj.slug])


class StaticViewSitemap(Sitemap):
    changefreq = 'monthly'
    priority = 0.5

    def items(self):
        return ['storefront:home', 'catalog:product_list', 'storefront:faq',
                'storefront:shipping_returns', 'storefront:about', 'storefront:contact',
                'storefront:privacy_policy', 'orders:order_status_lookup']

    def location(self, item):
        return reverse(item)
