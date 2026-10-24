import re
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


PH_PHONE_RE = re.compile(r'^(09\d{9}|\+639\d{9})$')


class RegisterForm(UserCreationForm):
    """Buyer registration form: email + phone + password."""
    email = forms.EmailField(
        required=True,
        label='Email Address',
        widget=forms.EmailInput(attrs={'autocomplete': 'email', 'placeholder': 'you@example.com'}),
    )
    phone = forms.CharField(
        max_length=20,
        required=True,
        label='Mobile Number',
        help_text='Format: 09XXXXXXXXX or +639XXXXXXXXX',
        widget=forms.TextInput(attrs={'placeholder': '09XXXXXXXXX'}),
    )

    class Meta:
        model = User
        fields = ('email', 'phone', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if not PH_PHONE_RE.match(phone):
            raise forms.ValidationError('Enter a valid Philippine mobile number (e.g. 09171234567).')
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        # Use email as the username (unique, no separate username field shown)
        user.username = self.cleaned_data['email'].strip().lower()
        user.email = self.cleaned_data['email'].strip().lower()
        if commit:
            user.save()
            # Save phone to profile (signal already created it)
            user.profile.phone = self.cleaned_data['phone']
            user.profile.save()
        return user


class ProfileForm(forms.Form):
    """Buyer profile: saved delivery address + phone."""
    phone = forms.CharField(
        max_length=20,
        required=False,
        label='Mobile Number',
        help_text='Format: 09XXXXXXXXX or +639XXXXXXXXX',
        widget=forms.TextInput(attrs={'placeholder': '09XXXXXXXXX'}),
    )
    street_address = forms.CharField(
        max_length=255,
        required=False,
        label='Street Address',
        widget=forms.TextInput(attrs={'placeholder': 'House No., Street Name'}),
    )
    barangay = forms.CharField(
        max_length=100,
        required=False,
        label='Barangay',
    )
    city = forms.CharField(
        max_length=100,
        required=False,
        label='City / Municipality',
    )
    province = forms.CharField(
        max_length=100,
        required=False,
        label='Province',
    )
    zip_code = forms.CharField(
        max_length=10,
        required=False,
        label='ZIP Code',
        widget=forms.TextInput(attrs={'placeholder': '1000'}),
    )

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone and not PH_PHONE_RE.match(phone):
            raise forms.ValidationError('Enter a valid Philippine mobile number (e.g. 09171234567).')
        return phone
