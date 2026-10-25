from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        import accounts.signals  # noqa: F401 – connect signals on startup
        from django.db.models.signals import post_migrate
        from .staff_group import ensure_store_staff_group

        def _create_group(sender, using='default', **kwargs):
            # Run once, after the last project app has been migrated
            if sender.name == 'accounts':
                ensure_store_staff_group(using=using)

        post_migrate.connect(_create_group, dispatch_uid='accounts.ensure_store_staff_group')
