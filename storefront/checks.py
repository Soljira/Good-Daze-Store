from pathlib import Path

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


@register(Tags.security, deploy=True)
def media_on_persistent_disk(app_configs, **kwargs):
    """Photos saved inside the app folder are deleted on every redeploy on hosts like Railway."""
    media_root = Path(settings.MEDIA_ROOT).resolve()
    if media_root == settings.BASE_DIR or settings.BASE_DIR in media_root.parents:
        return [Warning(
            f'MEDIA_ROOT ({media_root}) is inside the app folder, which is wiped when the site is redeployed.',
            hint='Attach a persistent volume to the service (e.g. mounted at /data) and set MEDIA_ROOT=/data/media.',
            id='gooddaze.W002',
        )]
    return []
