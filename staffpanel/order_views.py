from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from orders.models import Order

from .decorators import staff_required
from .forms import OrderDetailsForm
from .order_actions import apply_action, available_actions

FILTERS = {
    'status': ('order_status', Order.ORDER_STATUS_CHOICES),
    'payment': ('payment_status', Order.PAYMENT_STATUS_CHOICES),
    'fulfillment': ('fulfillment_method', Order.FULFILLMENT_CHOICES),
    'method': ('payment_method', Order.PAYMENT_METHOD_CHOICES),
}


@staff_required('orders.view_order')
def order_list(request):
    orders = Order.objects.select_related('user').order_by('-created_at')
    params = request.GET
    q = params.get('q', '').strip()
    if q:
        orders = orders.filter(
            Q(reference_number__icontains=q) | Q(customer_name__icontains=q)
            | Q(customer_phone__icontains=q) | Q(customer_email__icontains=q))
    selected = {}
    for name, (field, choices) in FILTERS.items():
        value = params.get(name, '')
        if value in dict(choices):  # ignore anything that isn't a real choice
            orders = orders.filter(**{field: value})
            selected[name] = value
    date_from, date_to = parse_date(params.get('from', '') or ''), parse_date(params.get('to', '') or '')
    if date_from:
        orders = orders.filter(created_at__date__gte=date_from)
    if date_to:
        orders = orders.filter(created_at__date__lte=date_to)

    page = Paginator(orders, 25).get_page(params.get('page'))
    keep = params.copy()
    keep.pop('page', None)
    return render(request, 'staffpanel/order_list.html', {
        'page': page, 'q': q, 'selected': selected, 'querystring': keep.urlencode(),
        'from': params.get('from', ''), 'to': params.get('to', ''),
        'status_choices': Order.ORDER_STATUS_CHOICES, 'payment_choices': Order.PAYMENT_STATUS_CHOICES,
        'fulfillment_choices': Order.FULFILLMENT_CHOICES, 'method_choices': Order.PAYMENT_METHOD_CHOICES,
        'panel_active': 'orders',
    })


@staff_required('orders.view_order')
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related('user'), pk=pk)
    can_change = request.user.has_perm('orders.change_order')
    if request.method == 'POST':
        if not can_change:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        form = OrderDetailsForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f'{order.reference_number} details saved.')
            return redirect('staffpanel:order_detail', pk=order.pk)
        messages.error(request, 'Please fix the highlighted problems. Nothing was saved.')
    else:
        form = OrderDetailsForm(instance=order)
    return render(request, 'staffpanel/order_detail.html', {
        'order': order, 'items': order.items.all(), 'form': form, 'can_change': can_change,
        'actions': available_actions(order) if can_change else [], 'panel_active': 'orders',
    })


@require_POST
@staff_required('orders.change_order')
def order_action(request, pk):
    order = get_object_or_404(Order, pk=pk)
    ok, message = apply_action(order, request.POST.get('action', ''))
    (messages.success if ok else messages.error)(request, message)
    return redirect('staffpanel:order_detail', pk=order.pk)
