from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('order-confirmation/<str:reference_number>/', views.order_confirmation, name='order_confirmation'),
    path('order-confirmation/<str:reference_number>/payment-reference/', views.submit_payment_reference, name='submit_payment_reference'),
    path('order-status/', views.order_status_lookup, name='order_status_lookup'),
]
