"""Limited-permission group for the store owner / staff (PRD: least privilege, not superuser)."""
from django.apps import apps as global_apps
from django.conf import settings
from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission

# model -> actions the group may perform
STAFF_PERMISSIONS = {
    ('catalog', 'category'): ('add', 'change', 'delete', 'view'),
    ('catalog', 'product'): ('add', 'change', 'delete', 'view'),
    ('catalog', 'productvariant'): ('add', 'change', 'delete', 'view'),
    ('catalog', 'productimage'): ('add', 'change', 'delete', 'view'),
    # Orders are records: staff can view and update them, but never add or delete them.
    ('orders', 'order'): ('change', 'view'),
    ('orders', 'orderitem'): ('view',),
}


def ensure_store_staff_group(using='default', **kwargs):
    """Create/refresh the group. Safe to run repeatedly (called after every migrate)."""
    for label in ('catalog', 'orders'):
        create_permissions(global_apps.get_app_config(label), verbosity=0, using=using, apps=global_apps)

    group, _ = Group.objects.using(using).get_or_create(name=settings.STORE_STAFF_GROUP)
    wanted = []
    for (app_label, model), actions in STAFF_PERMISSIONS.items():
        codenames = [f'{action}_{model}' for action in actions]
        wanted += list(Permission.objects.using(using).filter(
            content_type__app_label=app_label, codename__in=codenames,
        ))
    group.permissions.set(wanted)
    return group
