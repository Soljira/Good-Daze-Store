import re

from django.conf import settings
from django.shortcuts import render
from catalog.models import Category, Product


def home(request):
    """
    Renders the homepage.
    Displays the 8 newest published products and all active categories.
    """
    featured_products = (
        Product.objects
        .filter(is_published=True)
        .exclude(slug='')
        .select_related('category')
        .prefetch_related('images')
        .order_by('-created_at')[:8]
    )
    categories = Category.objects.filter(is_active=True).exclude(slug='')

    context = {
        'featured_products': featured_products,
        'categories': categories,
    }
    return render(request, 'storefront/home.html', context)


def faq(request):
    """Renders the Frequently Asked Questions page."""
    return render(request, 'storefront/faq.html')


def shipping_returns(request):
    """Renders the Shipping & Returns policy page."""
    return render(request, 'storefront/shipping_returns.html')


def about(request):
    """Renders the About page describing the brand story and values."""
    return render(request, 'storefront/about.html')


def contact(request):
    """Renders the Contact Us page with channels and business hours."""
    return render(request, 'storefront/contact.html', {
        'contact_email': settings.CONTACT_EMAIL,
        'contact_phone': settings.CONTACT_PHONE,
        'contact_phone_link': re.sub(r'[^\d+]', '', settings.CONTACT_PHONE),
    })


def privacy_policy(request):
    """Renders the Privacy Policy page."""
    return render(request, 'storefront/privacy_policy.html')

