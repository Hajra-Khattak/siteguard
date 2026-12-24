"""projects/urls.py"""
from django.urls import path
from . import views

urlpatterns = [
    path("",                     views.ProjectListView.as_view(),   name="project-list"),
    path("new/",                 views.ProjectCreateView.as_view(), name="project-create"),
    path("materials/new/",       views.MaterialCreateView.as_view(), name="material-create"),
    path("<int:pk>/",            views.ProjectDetailView.as_view(), name="project-detail"),
    path("<int:pk>/edit/",       views.ProjectUpdateView.as_view(), name="project-update"),
    path("<int:pk>/add-material/", views.ProjectMaterialAddView.as_view(), name="project-material-add"),
]
