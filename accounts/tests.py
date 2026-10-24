"""
Tests for the accounts app.
Covers: registration, login with email backend, dashboard auth, profile save.
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import UserProfile

User = get_user_model()


class UserProfileSignalTests(TestCase):
    def test_profile_auto_created_on_user_creation(self):
        """UserProfile is auto-created via post_save signal when a User is created."""
        user = User.objects.create_user(
            username='testbuyer',
            email='buyer@example.com',
            password='testpass123',
        )
        self.assertTrue(hasattr(user, 'profile'))
        self.assertIsInstance(user.profile, UserProfile)

    def test_profile_not_duplicated_on_user_save(self):
        """Saving an existing user does not create additional profiles."""
        user = User.objects.create_user(
            username='testbuyer2',
            email='buyer2@example.com',
            password='testpass123',
        )
        user.first_name = 'Updated'
        user.save()
        self.assertEqual(UserProfile.objects.filter(user=user).count(), 1)


class EmailLoginBackendTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='shopperx',
            email='shopper@example.com',
            password='securepass99',
        )

    def test_login_with_email(self):
        """User can log in using their email address via EmailOrUsernameBackend."""
        logged_in = self.client.login(username='shopper@example.com', password='securepass99')
        self.assertTrue(logged_in)

    def test_login_with_username(self):
        """Username login still works as fallback."""
        logged_in = self.client.login(username='shopperx', password='securepass99')
        self.assertTrue(logged_in)

    def test_wrong_password_fails(self):
        """Wrong password is rejected."""
        logged_in = self.client.login(username='shopper@example.com', password='wrongpass')
        self.assertFalse(logged_in)


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='dashuser',
            email='dash@example.com',
            password='dashpass123',
        )

    def test_dashboard_requires_login(self):
        """Unauthenticated access to dashboard redirects to login."""
        response = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])

    def test_dashboard_accessible_when_logged_in(self):
        """Authenticated user can access their dashboard."""
        self.client.login(username='dash@example.com', password='dashpass123')
        response = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/dashboard.html')


class ProfileEditTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='profilepass123',
        )
        self.client.login(username='profile@example.com', password='profilepass123')

    def test_profile_edit_saves_phone_and_address(self):
        """Profile edit form saves phone and address to UserProfile."""
        response = self.client.post(reverse('accounts:profile_edit'), {
            'phone': '09171234567',
            'street_address': '123 Test St',
            'barangay': 'Barangay Test',
            'city': 'Testville',
            'province': 'Test Province',
            'zip_code': '1234',
        })
        self.assertEqual(response.status_code, 302)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.city, 'Testville')
