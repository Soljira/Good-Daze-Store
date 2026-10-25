from django.db import migrations, models


class Migration(migrations.Migration):
    """Product photos move from Cloudinary to this server's disk (same varchar column underneath)."""

    dependencies = [('catalog', '0004_fill_blank_slugs')]

    operations = [
        migrations.AlterField(
            model_name='productimage',
            name='image',
            field=models.ImageField(max_length=255, upload_to='products/%Y/%m/', verbose_name='image'),
        ),
    ]
