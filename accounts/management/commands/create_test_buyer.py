from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = ('Create (or reset) a customer account for trying out the shop: log in, add to cart, check out. '
            'Development/demo only — refuses to run when DEBUG is off unless --force is given.')

    def add_arguments(self, parser):
        parser.add_argument('--email', default='buyer@example.com')
        parser.add_argument('--password', default='testbuyer123')
        parser.add_argument('--force', action='store_true', help='Allow when DEBUG=False (not recommended).')

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts['force']:
            raise CommandError('DEBUG is off, so this looks like the live site. '
                               'Refusing to create a well-known test account there. Use --force if you really mean it.')
        User = get_user_model()
        email = opts['email'].strip().lower()
        # Buyers sign in with their email, which is also stored as the username (same as the sign-up form).
        # Match on email first: sign-in looks accounts up by email, so two accounts must never share one.
        user = (User.objects.filter(email__iexact=email).first()
                or User.objects.filter(username__iexact=email).first())
        created = user is None
        if created:
            user = User(username=email, email=email)
        if not created and (user.is_staff or user.is_superuser):
            raise CommandError(f'{email} belongs to a staff account; pick a different --email for the test buyer.')
        user.email = email
        user.first_name, user.last_name = 'Test', 'Buyer'
        user.is_active = True
        user.set_password(opts['password'])
        user.save()

        profile = user.profile  # created by the signal on user creation
        profile.phone = '09171234567'
        profile.street_address, profile.barangay = '123 Sample Street', 'Barangay Uno'
        profile.city, profile.province, profile.zip_code = 'Quezon City', 'Metro Manila', '1100'
        profile.save()

        self.stdout.write(self.style.SUCCESS(f'{"Created" if created else "Reset"} test buyer account.'))
        self.stdout.write(f'  Sign in at /accounts/login/ with:\n    Email:    {email}\n    Password: {opts["password"]}')
        self.stdout.write('  Delivery address and phone are pre-saved so checkout is pre-filled.')
