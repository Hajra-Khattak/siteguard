"""suppliers/urls.py"""
from django.urls import path
from . import views

urlpatterns = [
    path("",           views.SupplierListView.as_view(),   name="supplier-list"),
    path("new/",       views.SupplierCreateView.as_view(), name="supplier-create"),
    path("<int:pk>/",  views.SupplierDetailView.as_view(), name="supplier-detail"),
    path("<int:pk>/edit/", views.SupplierUpdateView.as_view(), name="supplier-update"),
]
