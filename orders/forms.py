import re
from django import forms
from django.core.exceptions import ValidationError
from .models import Order


def validate_ph_phone(value):
    """
    Validate that input is a valid Philippine mobile phone number.
    Accepts formats such as:
      - 09171234567
      - 0917-123-4567
      - +639171234567
      - +63 917 123 4567
      - 639171234567
    Normalizes and returns the 11-digit local mobile number (e.g. 09171234567).
    """
    if not value:
        raise ValidationError('Phone number is required.')

    cleaned = re.sub(r'[\s\-().]', '', str(value).strip())

    if cleaned.startswith('+63'):
        cleaned = '0' + cleaned[3:]
    elif cleaned.startswith('63') and len(cleaned) == 12:
        cleaned = '0' + cleaned[2:]

    if not re.match(r'^09\d{9}$', cleaned):
        raise ValidationError(
            'Please enter a valid Philippine mobile number (e.g. 09171234567 or +639171234567).'
        )
    return cleaned


class CheckoutForm(forms.Form):
    """Guest checkout form for customer and delivery information."""
    customer_name = forms.CharField(
        max_length=255,
        required=True,
        label='Full Name',
        widget=forms.TextInput(attrs={
            'placeholder': 'Juan Dela Cruz',
            'class': 'form-input',
            'autocomplete': 'name',
        }),
    )
    customer_phone = forms.CharField(
        max_length=20,
        required=True,
        label='Phone Number',
        help_text='Philippine mobile number (e.g. 09171234567)',
        widget=forms.TextInput(attrs={
            'placeholder': '09171234567',
            'class': 'form-input',
            'autocomplete': 'tel',
        }),
    )
    customer_email = forms.EmailField(
        required=False,
        label='Email Address',
        help_text='Optional. For order confirmation and status updates.',
        widget=forms.EmailInput(attrs={
            'placeholder': 'juandelacruz@example.com',
            'class': 'form-input',
            'autocomplete': 'email',
        }),
    )
    # Delivery address — required only for courier orders; validated in clean()
    street_address = forms.CharField(
        max_length=255,
        required=False,
        label='Street Address',
        widget=forms.TextInput(attrs={
            'placeholder': 'Unit / House No., Street, Subdivision',
            'class': 'form-input',
            'autocomplete': 'street-address',
        }),
    )
    barangay = forms.CharField(
        max_length=100,
        required=False,
        label='Barangay',
        widget=forms.TextInput(attrs={
            'placeholder': 'Barangay',
            'class': 'form-input',
        }),
    )
    city = forms.CharField(
        max_length=100,
        required=False,
        label='City / Municipality',
        widget=forms.TextInput(attrs={
            'placeholder': 'City or Municipality',
            'class': 'form-input',
            'autocomplete': 'address-level2',
        }),
    )
    province = forms.CharField(
        max_length=100,
        required=False,
        label='Province',
        widget=forms.TextInput(attrs={
            'placeholder': 'Metro Manila, Rizal, Laguna, Cebu, etc.',
            'class': 'form-input',
            'autocomplete': 'address-level1',
        }),
    )
    zip_code = forms.CharField(
        max_length=10,
        required=False,
        label='ZIP Code',
        widget=forms.TextInput(attrs={
            'placeholder': '1000',
            'class': 'form-input',
            'autocomplete': 'postal-code',
        }),
    )
    meetup_details = forms.CharField(
        required=False,
        label='Meetup Notes',
        help_text='Optional: Any specific requirements or preferred meetup time.',
        widget=forms.Textarea(attrs={
            'placeholder': 'e.g. Weekday evenings preferred, near Ayala MRT',
            'class': 'form-input',
            'rows': 3,
        }),
    )
    checkout_token = forms.CharField(required=False, max_length=64, widget=forms.HiddenInput)
    fulfillment_method = forms.ChoiceField(
        choices=Order.FULFILLMENT_CHOICES,
        required=True,
        initial=Order.FULFILLMENT_COURIER,
        widget=forms.RadioSelect(attrs={'class': 'form-radio'}),
        label='Fulfillment Method',
    )
    payment_method = forms.ChoiceField(
        choices=Order.PAYMENT_METHOD_CHOICES,
        required=True,
        initial=Order.PAYMENT_METHOD_COD,
        widget=forms.RadioSelect(attrs={'class': 'form-radio'}),
        label='Payment Method',
    )

    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone')
        return validate_ph_phone(phone)

    def clean(self):
        cleaned_data = super().clean()
        fulfillment = cleaned_data.get('fulfillment_method')

        # Courier orders require a complete delivery address
        if fulfillment == Order.FULFILLMENT_COURIER:
            address_fields = ['street_address', 'barangay', 'city', 'province', 'zip_code']
            for field in address_fields:
                if not cleaned_data.get(field, '').strip():
                    self.add_error(field, 'This field is required for courier delivery.')

        return cleaned_data


class OrderStatusLookupForm(forms.Form):
    """Lookup order status using unguessable reference number and customer phone."""
    reference_number = forms.CharField(
        max_length=20,
        required=True,
        label='Order Reference Number',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. GD-A3F2B91C',
            'class': 'form-input',
            'autocomplete': 'off',
        }),
        help_text='Enter your GD reference code (e.g. GD-A3F2B91C)',
    )
    customer_phone = forms.CharField(
        max_length=20,
        required=True,
        label='Phone Number',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. 09171234567',
            'class': 'form-input',
            'autocomplete': 'tel',
        }),
        help_text='Phone number provided during checkout',
    )

    def clean_reference_number(self):
        ref = self.cleaned_data.get('reference_number', '').strip().upper()
        if not ref:
            raise ValidationError('Reference number is required.')
        return ref

    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone')
        return validate_ph_phone(phone)


class PaymentReferenceForm(forms.Form):
    """Customer submits their GCash or bank transfer reference number after paying."""
    payment_reference = forms.CharField(
        max_length=100,
        required=True,
        label='Payment Reference Number',
        help_text='Enter the GCash reference number or bank transfer reference from your transaction receipt.',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. 1234567890 or TXN-XXXX',
            'class': 'form-input',
            'autocomplete': 'off',
        }),
    )

    def clean_payment_reference(self):
        ref = self.cleaned_data.get('payment_reference', '').strip()
        if not ref:
            raise ValidationError('Please enter your payment reference number.')
        return ref
