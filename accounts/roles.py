"""
Account roles.

* Buyer  = any logged-in account that is NOT staff. Can shop, check out, see "My Account".
* Staff  = `is_staff` accounts (store owner / helpers). They run the store via /manage/ and
           /admin/. They cannot place orders, so the store's own accounts never end up as
           customers. To test checkout, staff should use a separate customer account.
"""
from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


def is_staff_account(user):
    return bool(getattr(user, 'is_authenticated', False) and user.is_staff)


def buyers_only(view):
    """Block staff accounts from buyer-only actions (cart, checkout, My Account)."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if is_staff_account(request.user):
            messages.warning(
                request,
                "Staff accounts can't place orders or use the cart. "
                "Sign out and use a customer account to test the shopping experience.",
            )
            return redirect('staffpanel:dashboard')
        return view(request, *args, **kwargs)
    return wrapper
