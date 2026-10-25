from django.db import migrations
from django.utils.text import slugify


def fill_blank_slugs(apps, schema_editor):
    """Rows created without a slug have no working shop URL; give them one."""
    for model_name, fallback in (('Category', 'category'), ('Product', 'product')):
        Model = apps.get_model('catalog', model_name)
        for obj in Model.objects.filter(slug=''):
            base = slugify(obj.name) or fallback
            slug, n = base, 2
            while Model.objects.filter(slug=slug).exclude(pk=obj.pk).exists():
                slug = f'{base}-{n}'
                n += 1
            obj.slug = slug
            obj.save(update_fields=['slug'])


class Migration(migrations.Migration):
    dependencies = [('catalog', '0003_product_fit_notes_product_material')]
    operations = [migrations.RunPython(fill_blank_slugs, migrations.RunPython.noop)]
