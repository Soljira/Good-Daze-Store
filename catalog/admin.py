from django.conf import settings
from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, ProductVariant, ProductImage


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ("sku", "size", "color", "price_override", "stock_quantity", "is_active")
    min_num = 0


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "alt_text", "sort_order")
    min_num = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "base_price", "is_published", "created_at")
    list_filter = ("is_published", "category", "created_at")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductVariantInline, ProductImageInline]
    fieldsets = (
        (None, {
            "fields": ("name", "slug", "category", "description", "material", "fit_notes", "variant_label"),
        }),
        ("Pricing & Status", {
            "fields": ("base_price", "is_published"),
        }),
    )


class LowStockFilter(admin.SimpleListFilter):
    title = 'Stock Level'
    parameter_name = 'stock_level'

    def lookups(self, request, model_admin):
        return [
            ('low', f'Low Stock (≤ {settings.LOW_STOCK_THRESHOLD})'),
            ('out', 'Out of Stock'),
            ('ok', f'In Stock (> {settings.LOW_STOCK_THRESHOLD})'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'out':
            return queryset.filter(stock_quantity=0)
        elif self.value() == 'low':
            return queryset.filter(stock_quantity__gt=0, stock_quantity__lte=settings.LOW_STOCK_THRESHOLD)
        elif self.value() == 'ok':
            return queryset.filter(stock_quantity__gt=settings.LOW_STOCK_THRESHOLD)
        return queryset


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    """Standalone variant list — useful for inventory management and low-stock monitoring."""
    list_display = (
        "product", "sku", "size", "color",
        "price_override", "stock_quantity", "stock_level_badge", "is_active",
    )
    list_filter = ("is_active", "product__category", LowStockFilter)
    search_fields = ("sku", "product__name", "size", "color")
    list_editable = ("stock_quantity", "is_active")
    list_per_page = 50
    ordering = ("product__name", "size", "color")

    @admin.display(description="Stock Level")
    def stock_level_badge(self, obj):
        if obj.stock_quantity == 0:
            return format_html('<span style="color:#ef4444;font-weight:700;">Out of Stock</span>')
        elif obj.stock_quantity <= settings.LOW_STOCK_THRESHOLD:
            return format_html('<span style="color:#f59e0b;font-weight:700;">Low ({})</span>', obj.stock_quantity)
        return format_html('<span style="color:#10b981;">In Stock ({})</span>', obj.stock_quantity)
