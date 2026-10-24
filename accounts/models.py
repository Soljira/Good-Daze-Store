from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Extended profile for buyer accounts."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    phone = models.CharField(max_length=20, blank=True, default='')

    # Saved delivery address — pre-fills checkout form
    street_address = models.CharField(max_length=255, blank=True, default='')
    barangay = models.CharField(max_length=100, blank=True, default='')
    city = models.CharField(max_length=100, blank=True, default='')
    province = models.CharField(max_length=100, blank=True, default='')
    zip_code = models.CharField(max_length=10, blank=True, default='')

    class Meta:
        verbose_name = 'Buyer Profile'
        verbose_name_plural = 'Buyer Profiles'

    def __str__(self):
        return f'Profile – {self.user.email or self.user.username}'

    @property
    def has_saved_address(self):
        """True if the buyer has filled in at least a city."""
        return bool(self.city)

    def as_checkout_initial(self):
        """Return a dict suitable for pre-filling CheckoutForm initial data."""
        return {
            'customer_name': self.user.get_full_name() or '',
            'customer_phone': self.phone,
            'customer_email': self.user.email,
            'street_address': self.street_address,
            'barangay': self.barangay,
            'city': self.city,
            'province': self.province,
            'zip_code': self.zip_code,
        }
