"""inventory/urls.py"""
from django.urls import path
from . import views

urlpatterns = [
    path("issue/add/",      views.IssueCreateView.as_view(),      name="issue-create"),
    path("stockcount/add/", views.StockCountCreateView.as_view(), name="stockcount-create"),
    path("issue/list/",     views.IssueListView.as_view(),        name="issue-list"),
]
