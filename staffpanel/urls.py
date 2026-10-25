from django.urls import path

from . import account_views, category_views, order_views, views

app_name = 'staffpanel'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # products
    path('products/', views.product_list, name='product_list'),
    path('products/new/', views.product_create, name='product_create'),
    path('products/<int:pk>/', views.product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    # categories
    path('categories/', category_views.category_list, name='category_list'),
    path('categories/new/', category_views.category_create, name='category_create'),
    path('categories/<int:pk>/', category_views.category_edit, name='category_edit'),
    path('categories/<int:pk>/delete/', category_views.category_delete, name='category_delete'),
    # orders
    path('orders/', order_views.order_list, name='order_list'),
    path('orders/<int:pk>/', order_views.order_detail, name='order_detail'),
    path('orders/<int:pk>/action/', order_views.order_action, name='order_action'),
    # people
    path('customers/', account_views.customer_list, name='customer_list'),
    path('team/', account_views.team_list, name='team_list'),
    path('team/new/', account_views.team_add, name='team_add'),
    path('team/<int:pk>/grant-access/', account_views.team_grant_access, name='team_grant_access'),
    path('accounts/<int:pk>/toggle-active/', account_views.account_toggle_active, name='account_toggle_active'),
]
