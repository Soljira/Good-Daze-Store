from django.utils.text import slugify


def unique_slug(model, text, exclude_pk=None, fallback='item'):
    """Return a slug for `text` that no other row of `model` is using (adds -2, -3, ... if needed)."""
    base = slugify(text) or fallback
    slug, n = base, 2
    qs = model.objects.all()
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    while qs.filter(slug=slug).exists():
        slug = f'{base}-{n}'
        n += 1
    return slug
