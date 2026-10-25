from django.core.management.base import BaseCommand

from accounts.staff_group import ensure_store_staff_group


class Command(BaseCommand):
    help = 'Create or refresh the limited "Store Staff" permission group (also runs after every migrate).'

    def handle(self, *args, **options):
        group = ensure_store_staff_group()
        self.stdout.write(self.style.SUCCESS(f'Group "{group.name}" ready with {group.permissions.count()} permissions.'))
