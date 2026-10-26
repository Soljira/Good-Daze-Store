from django.conf import settings
from django.db import models, transaction
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from .slugs import unique_slug


class Category(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    image = models.ImageField(
        "image",
        upload_to="categories/%Y/%m/",
        max_length=255,
        blank=True,
        help_text="Shown on the home page in the Shop by Category tiles.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Category, self.name, self.pk, fallback='category')
        super().save(*args, **kwargs)


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    material = models.CharField(
        max_length=255, blank=True, default='',
        help_text='e.g. "100% cotton, 240gsm". Shown on the product page.',
    )
    fit_notes = models.CharField(
        max_length=255, blank=True, default='',
        verbose_name='Fit notes',
        help_text='e.g. "Boxy fit, model is 5\'9" wearing M". Shown on the product page.',
    )
    variant_label = models.CharField(
        max_length=50, blank=True, default='Size',
        verbose_name='Option label',
        help_text='What the variant buttons are called on the product page, e.g. "Size" or "Scent".',
    )
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Product, self.name, self.pk, fallback='product')
        super().save(*args, **kwargs)

    @property
    def primary_image(self):
        """Return the first image by sort_order, or None."""
        return self.images.order_by("sort_order").first()


class ProductVariant(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
    )
    sku = models.CharField("SKU", max_length=50, unique=True)
    size = models.CharField(max_length=20)
    color = models.CharField(max_length=50, blank=True, default="")
    price_override = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Leave blank to use the product's base price.",
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("product", "size", "color")
        ordering = ["size", "color"]

    def __str__(self):
        label = f"{self.product.name} – {self.size}"
        if self.color:
            label += f" / {self.color}"
        return label

    @property
    def price(self):
        """Return price_override if set, otherwise the product base_price."""
        if self.price_override is not None:
            return self.price_override
        return self.product.base_price

    @property
    def stock_status(self):
        """Human-readable stock status for templates."""
        if self.stock_quantity == 0:
            return "out_of_stock"
        elif self.stock_quantity <= settings.LOW_STOCK_THRESHOLD:
            return "low_stock"
        return "in_stock"


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField("image", upload_to="products/%Y/%m/", max_length=255)
    alt_text = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]

    def __str__(self):
        return f"{self.product.name} – Image {self.sort_order}"


# --- Keep the disk tidy: remove a photo's file when its row is deleted or its picture is replaced.
# Done after the surrounding transaction commits, so a rolled-back save never loses the old file.
def _delete_file_on_commit(storage, name):
    if name:
        transaction.on_commit(lambda: storage.delete(name))


@receiver(post_delete, sender=ProductImage)
def delete_image_file_with_row(sender, instance, **kwargs):
    _delete_file_on_commit(instance.image.storage, instance.image.name)


@receiver(pre_save, sender=ProductImage)
def delete_replaced_image_file(sender, instance, **kwargs):
    if not instance.pk:
        return
    old_name = sender.objects.filter(pk=instance.pk).values_list('image', flat=True).first()
    if old_name and old_name != instance.image.name:
        _delete_file_on_commit(instance.image.storage, old_name)


@receiver(post_delete, sender=Category)
def delete_category_image_with_row(sender, instance, **kwargs):
    _delete_file_on_commit(instance.image.storage, instance.image.name)


@receiver(pre_save, sender=Category)
def delete_replaced_category_image(sender, instance, **kwargs):
    if not instance.pk:
        return
    old_name = sender.objects.filter(pk=instance.pk).values_list('image', flat=True).first()
    if old_name and old_name != instance.image.name:
        _delete_file_on_commit(instance.image.storage, old_name)
