from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.urls import path, reverse
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.utils.html import format_html
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        'product_name_snapshot', 'variant_sku_snapshot',
        'size_snapshot', 'color_snapshot',
        'unit_price_snapshot', 'quantity', 'line_total',
    )
    fields = readonly_fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'reference_number', 'created_at', 'customer_name',
        'total_amount', 'payment_method', 'payment_status_badge',
        'fulfillment_method', 'order_status_badge', 'buyer_link',
    )
    list_filter = (
        'order_status', 'payment_status',
        'fulfillment_method', 'payment_method', 'created_at',
    )
    search_fields = ('reference_number', 'customer_name', 'customer_phone')
    readonly_fields = ('reference_number', 'created_at', 'updated_at', 'total_amount', 'buyer_link')
    inlines = [OrderItemInline]
    change_form_template = 'admin/orders/order/change_form.html'
    date_hierarchy = 'created_at'
    list_per_page = 25

    fieldsets = (
        ('Order Info', {
            'fields': ('reference_number', 'created_at', 'updated_at'),
        }),
        ('Customer', {
            'fields': ('buyer_link', 'customer_name', 'customer_phone', 'customer_email'),
        }),
        ('Delivery Address', {
            'fields': ('street_address', 'barangay', 'city', 'province', 'zip_code'),
        }),
        ('Fulfillment', {
            'fields': ('fulfillment_method', 'courier_name', 'meetup_details', 'order_status', 'tracking_number'),
        }),
        ('Payment', {
            'fields': ('payment_method', 'payment_status', 'payment_reference', 'shipping_fee', 'total_amount'),
        }),
        ('Notes', {
            'fields': ('admin_notes',),
            'classes': ('collapse',),
        }),
    )

    actions = ['mark_as_shipped', 'mark_as_completed', 'mark_as_refunded', 'cancel_orders']

    @admin.display(description='Buyer')
    def buyer_link(self, obj):
        if obj.user:
            url = f'/admin/auth/user/{obj.user.pk}/change/'
            return format_html('<a href="{}">{}</a>', url, obj.user.email or obj.user.username)
        return '— (Guest)'

    @admin.display(description='Payment', ordering='payment_status')
    def payment_status_badge(self, obj):
        colors = {
            'unpaid': '#ef4444',
            'awaiting_verification': '#f59e0b',
            'paid': '#10b981',
            'failed': '#6b7280',
            'refunded': '#8b5cf6',
        }
        color = colors.get(obj.payment_status, '#6b7280')
        return format_html(
            '<span style="color:{};font-weight:600;">{}</span>',
            color, obj.get_payment_status_display()
        )

    @admin.display(description='Order Status', ordering='order_status')
    def order_status_badge(self, obj):
        colors = {
            'pending': '#f59e0b',
            'confirmed': '#3b82f6',
            'processing': '#8b5cf6',
            'shipped': '#06b6d4',
            'completed': '#10b981',
            'cancelled': '#ef4444',
        }
        color = colors.get(obj.order_status, '#6b7280')
        return format_html(
            '<span style="color:{};font-weight:600;">{}</span>',
            color, obj.get_order_status_display()
        )

    @admin.action(description='Mark selected orders as Shipped')
    def mark_as_shipped(self, request, queryset):
        updated = queryset.exclude(
            order_status=Order.ORDER_STATUS_SHIPPED
        ).exclude(
            order_status=Order.ORDER_STATUS_CANCELLED
        ).update(order_status=Order.ORDER_STATUS_SHIPPED)
        self.message_user(request, f'{updated} order(s) marked as shipped.')

    @admin.action(description='Mark selected orders as Completed')
    def mark_as_completed(self, request, queryset):
        updated = queryset.exclude(
            order_status=Order.ORDER_STATUS_COMPLETED
        ).exclude(
            order_status=Order.ORDER_STATUS_CANCELLED
        ).update(order_status=Order.ORDER_STATUS_COMPLETED)
        self.message_user(request, f'{updated} order(s) marked as completed.')

    @admin.action(description='Mark selected orders as Refunded')
    def mark_as_refunded(self, request, queryset):
        updated = queryset.update(payment_status=Order.PAYMENT_STATUS_REFUNDED)
        self.message_user(request, f'{updated} order(s) marked as refunded.')

    @admin.action(description='Cancel selected orders (restores stock)')
    def cancel_orders(self, request, queryset):
        cancelled_count = 0
        # Order.save() restores stock exactly once on the transition to 'cancelled'
        for order in queryset.exclude(order_status=Order.ORDER_STATUS_CANCELLED):
            order.order_status = Order.ORDER_STATUS_CANCELLED
            order.save(update_fields=['order_status', 'updated_at'])
            cancelled_count += 1
        self.message_user(request, f'{cancelled_count} order(s) cancelled and stock restored.')

    # --- Explicit per-order buttons (shown on the order page) -------------------------
    def get_urls(self):
        info = (self.model._meta.app_label, self.model._meta.model_name)
        custom = [
            path('<path:object_id>/mark-paid/', self.admin_site.admin_view(self.mark_paid_view),
                 name='%s_%s_mark_paid' % info),
            path('<path:object_id>/mark-shipped/', self.admin_site.admin_view(self.mark_shipped_view),
                 name='%s_%s_mark_shipped' % info),
        ]
        return custom + super().get_urls()

    def _order_for_change(self, request, object_id):
        order = get_object_or_404(Order, pk=object_id)
        if not self.has_change_permission(request, order):
            raise PermissionDenied
        return order

    def _back_to_order(self, order):
        return redirect(reverse('admin:orders_order_change', args=[order.pk]))

    @method_decorator(require_POST)
    def mark_paid_view(self, request, object_id):
        order = self._order_for_change(request, object_id)
        if order.payment_status == Order.PAYMENT_STATUS_PAID:
            messages.info(request, f'{order.reference_number} is already marked as paid.')
        else:
            order.payment_status = Order.PAYMENT_STATUS_PAID
            order.save(update_fields=['payment_status', 'updated_at'])
            messages.success(request, f'{order.reference_number} marked as paid.')
        return self._back_to_order(order)

    @method_decorator(require_POST)
    def mark_shipped_view(self, request, object_id):
        order = self._order_for_change(request, object_id)
        if order.order_status == Order.ORDER_STATUS_CANCELLED:
            messages.error(request, f'{order.reference_number} is cancelled and cannot be shipped.')
        elif order.order_status == Order.ORDER_STATUS_SHIPPED:
            messages.info(request, f'{order.reference_number} is already marked as shipped.')
        else:
            order.order_status = Order.ORDER_STATUS_SHIPPED
            order.save(update_fields=['order_status', 'updated_at'])
            messages.success(request, f'{order.reference_number} marked as shipped. Add the courier and tracking number below if you have them.')
        return self._back_to_order(order)
