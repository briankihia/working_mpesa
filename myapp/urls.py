from django.urls import path
from . import views

urlpatterns = [
    path("pay/", views.initiate_payment, name="initiate_payment"),
    path("mpesa/callback/", views.mpesa_callback, name="mpesa_callback"),
    path("test-payment/", views.test_payment_page, name="test_payment_page"),
    path("mock-callback/", views.test_mock_callback, name="test_mock_callback"),  # for offline
]
