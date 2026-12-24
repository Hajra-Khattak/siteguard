"""procurement/urls.py"""
from django.urls import path
from . import views

urlpatterns = [
    path("purchases/",           views.PurchaseListView.as_view(),    name="purchase-list"),
    path("purchase/add/",        views.PurchaseCreateView.as_view(),  name="purchase-create"),
    path("purchase/<int:pk>/",   views.PurchaseDetailView.as_view(),  name="purchase-detail"),
    path("delivery/add/",        views.DeliveryCreateView.as_view(),  name="delivery-create"),
    path("verification/",        views.DeliveryVerificationView.as_view(), name="delivery-verification"),
]
