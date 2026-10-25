from django.contrib.auth.models import User
from django.contrib.auth.signals import user_logged_in
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UserProfile


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    """Automatically create a UserProfile whenever a new User is saved."""
    if created:
        UserProfile.objects.get_or_create(user=instance)


@receiver(user_logged_in)
def staff_sessions_end_on_browser_close(sender, request, user, **kwargs):
    """
    Staff/admin sessions must not persist across browser restarts, so the storefront
    always opens as a guest. (Buyers keep the normal long-lived session.)
    """
    if request is not None and (user.is_staff or user.is_superuser):
        request.session.set_expiry(0)
