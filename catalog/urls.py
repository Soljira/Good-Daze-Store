from django.urls import path
from . import views

app_name = "catalog"

urlpatterns = [
    path("products/", views.product_list, name="product_list"),
    path("category/<slug:slug>/", views.product_by_category, name="product_by_category"),
    path("products/<slug:slug>/", views.product_detail, name="product_detail"),
]
