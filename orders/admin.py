from django.contrib import admin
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

    actions = ['mark_as_paid', 'mark_as_shipped', 'mark_as_completed', 'mark_as_refunded', 'cancel_orders']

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

    @admin.action(description='Mark selected orders as Paid')
    def mark_as_paid(self, request, queryset):
        updated = queryset.exclude(
            payment_status=Order.PAYMENT_STATUS_PAID
        ).update(payment_status=Order.PAYMENT_STATUS_PAID)
        self.message_user(request, f'{updated} order(s) marked as paid.')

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
        for order in queryset.exclude(order_status=Order.ORDER_STATUS_CANCELLED):
            # Restore stock for each item
            for item in order.items.select_related('variant'):
                if item.variant is not None:
                    item.variant.stock_quantity += item.quantity
                    item.variant.save(update_fields=['stock_quantity'])
            order.order_status = Order.ORDER_STATUS_CANCELLED
            order.save(update_fields=['order_status', 'updated_at'])
            cancelled_count += 1
        self.message_user(request, f'{cancelled_count} order(s) cancelled and stock restored.')
