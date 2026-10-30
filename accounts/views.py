from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.contrib import messages
from .forms import RegisterForm, ProfileForm
from .roles import buyers_only


def register(request):
    """Buyer registration view. Auto-logs in on success."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.backend = "accounts.backends.EmailOrUsernameBackend"
            login(request, user)
            messages.success(
                request, "Welcome to Good Daze! Your account has been created."
            )
            return redirect("accounts:dashboard")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
@buyers_only
def dashboard(request):
    """Buyer account dashboard showing recent orders."""
    orders = request.user.orders.order_by("-created_at")[:20]
    return render(request, "accounts/dashboard.html", {"orders": orders})


@login_required
@buyers_only
def profile_edit(request):
    """Edit saved delivery address and phone."""
    profile = request.user.profile

    if request.method == "POST":
        form = ProfileForm(request.POST)
        if form.is_valid():
            d = form.cleaned_data
            profile.phone = d["phone"]
            profile.street_address = d["street_address"]
            profile.barangay = d["barangay"]
            profile.city = d["city"]
            profile.province = d["province"]
            profile.zip_code = d["zip_code"]
            profile.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile_edit")
    else:
        form = ProfileForm(
            initial={
                "phone": profile.phone,
                "street_address": profile.street_address,
                "barangay": profile.barangay,
                "city": profile.city,
                "province": profile.province,
                "zip_code": profile.zip_code,
            }
        )

    return render(request, "accounts/profile_edit.html", {"form": form})
