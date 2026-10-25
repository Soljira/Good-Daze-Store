from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import staff_required
from .forms import TeamMemberForm

User = get_user_model()


def superuser_required(view):
    """Team management is for the store owner (a superuser) only."""
    from functools import wraps
    from django.contrib.auth.views import redirect_to_login

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not (request.user.is_active and request.user.is_superuser):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


@staff_required('orders.view_order')
def customer_list(request):
    q = request.GET.get('q', '').strip()
    customers = (User.objects.filter(is_staff=False).select_related('profile')
                 .annotate(order_count=Count('orders')).order_by('-date_joined'))
    if q:
        customers = customers.filter(Q(email__icontains=q) | Q(username__icontains=q)
                                     | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                                     | Q(profile__phone__icontains=q))
    page = Paginator(customers, 25).get_page(request.GET.get('page'))
    return render(request, 'staffpanel/customer_list.html', {'page': page, 'q': q, 'panel_active': 'customers'})


@superuser_required
def team_list(request):
    from django.conf import settings
    members = list(User.objects.filter(is_staff=True).order_by('-is_superuser', 'username'))
    with_access = set(User.objects.filter(groups__name=settings.STORE_STAFF_GROUP).values_list('pk', flat=True))
    for m in members:
        m.has_store_access = m.is_superuser or m.pk in with_access
    return render(request, 'staffpanel/team_list.html', {'members': members, 'panel_active': 'team'})


@superuser_required
def team_add(request):
    form = TeamMemberForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'Staff account "{user.username}" created. They can sign in now and will land on Manage Store.')
        return redirect('staffpanel:team_list')
    return render(request, 'staffpanel/team_form.html', {'form': form, 'panel_active': 'team'})


@require_POST
@staff_required()
def account_toggle_active(request, pk):
    """Disable / re-enable an account. Staff accounts: owner only. Customer accounts: order managers."""
    target = get_object_or_404(User, pk=pk)
    if target.is_staff:
        if not request.user.is_superuser:
            raise PermissionDenied
    elif not request.user.has_perm('orders.change_order'):
        raise PermissionDenied
    if target.pk == request.user.pk:
        messages.error(request, "You can't disable your own account.")
    elif target.is_superuser:
        messages.error(request, "Owner (superuser) accounts can't be disabled here.")
    else:
        target.is_active = not target.is_active
        target.save(update_fields=['is_active'])
        messages.success(request, f'{target.email or target.username} was {"re-enabled" if target.is_active else "disabled"}.')
    return redirect('staffpanel:team_list' if target.is_staff else 'staffpanel:customer_list')


@require_POST
@superuser_required
def team_grant_access(request, pk):
    """Give an existing staff account the limited Store Staff permissions (never superuser)."""
    from accounts.staff_group import ensure_store_staff_group
    target = get_object_or_404(User, pk=pk, is_staff=True, is_superuser=False)
    target.groups.add(ensure_store_staff_group())
    messages.success(request, f'{target.username} can now manage products, categories and orders.')
    return redirect('staffpanel:team_list')
