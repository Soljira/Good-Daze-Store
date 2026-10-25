from django.conf import settings
from django.core.checks import Tags, Warning, register


@register(Tags.security, deploy=True)
def placeholder_store_details(app_configs, **kwargs):
    """`manage.py check --deploy` warns if dummy payment/contact details are still configured."""
    placeholders = settings.STORE_PLACEHOLDER_VALUES
    configured = {
        'GCASH_NUMBER': settings.PAYMENT_DETAILS.get('gcash_number'),
        'BANK_ACCOUNT_NUMBER': settings.PAYMENT_DETAILS.get('bank_account_number'),
        'CONTACT_EMAIL': settings.CONTACT_EMAIL,
        'CONTACT_PHONE': settings.CONTACT_PHONE,
    }
    return [
        Warning(
            f'{name} is still the placeholder value "{value}".',
            hint=f'Set the {name} environment variable to the real value before taking orders.',
            id='gooddaze.W001',
        )
        for name, value in configured.items() if value in placeholders
    ]
