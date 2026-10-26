from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Category

from .decorators import staff_required
from .forms import CategoryForm


@staff_required('catalog.view_category')
def category_list(request):
    categories = Category.objects.annotate(product_count=Count('products')).order_by('name')
    return render(request, 'staffpanel/category_list.html', {'categories': categories, 'panel_active': 'categories'})


def _category_form(request, category):
    form = CategoryForm(request.POST or None, request.FILES or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        messages.success(request, f'Category "{saved.name}" saved.')
        return redirect('staffpanel:category_list')
    return render(request, 'staffpanel/category_form.html', {
        'form': form, 'category': category, 'panel_active': 'categories',
        'product_count': category.products.count() if category else 0})


@staff_required('catalog.add_category')
def category_create(request):
    return _category_form(request, None)


@staff_required('catalog.change_category')
def category_edit(request, pk):
    return _category_form(request, get_object_or_404(Category, pk=pk))


@require_POST
@staff_required('catalog.delete_category')
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if category.products.exists():
        messages.error(request, f'"{category.name}" still has products. Move or hide them first '
                                f'(tip: untick "Show this category in the shop" instead).')
        return redirect('staffpanel:category_edit', pk=pk)
    name = category.name
    category.delete()
    messages.success(request, f'Category "{name}" deleted.')
    return redirect('staffpanel:category_list')
