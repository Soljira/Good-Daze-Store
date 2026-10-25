import getpass

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from accounts.staff_group import ensure_store_staff_group


class Command(BaseCommand):
    help = ('Create a store owner/staff account: staff status + the limited "Store Staff" group, '
            'NOT a superuser. Staff accounts manage the store but cannot place orders.')

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
        parser.add_argument('--email', required=True)
        parser.add_argument('--password', help='Omit to be prompted (recommended).')

    def handle(self, *args, **opts):
        User = get_user_model()
        password = opts['password'] or getpass.getpass('Password: ')
        if len(password) < 8:
            raise CommandError('Password must be at least 8 characters.')
        group = ensure_store_staff_group()
        user, created = User.objects.get_or_create(
            username=opts['username'], defaults={'email': opts['email']})
        user.email = opts['email']
        user.is_staff = True
        user.is_superuser = False
        user.set_password(password)
        user.save()
        user.groups.add(group)
        self.stdout.write(self.style.SUCCESS(
            f'{"Created" if created else "Updated"} staff account "{user.username}" in group '
            f'"{settings.STORE_STAFF_GROUP}" (not a superuser).'))
