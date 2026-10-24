from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model


class EmailOrUsernameBackend(ModelBackend):
    """
    Authentication backend that accepts either email or username.
    Tries email lookup first, then falls back to the standard username lookup.
    Works for both the storefront login and Django Admin.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()

        if username is None or password is None:
            return None

        # Try email first (case-insensitive)
        try:
            user = UserModel.objects.get(email__iexact=username)
        except UserModel.DoesNotExist:
            # Fall back to username lookup
            try:
                user = UserModel.objects.get(username__iexact=username)
            except UserModel.DoesNotExist:
                # Run the default password hasher to mitigate timing attacks
                UserModel().set_password(password)
                return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
