"""projects/admin.py"""
from django.contrib import admin
from .models import Project, Material, ProjectMaterial


class ProjectMaterialInline(admin.TabularInline):
    model = ProjectMaterial
    extra = 1
    fields = ("material", "planned_quantity", "planned_unit_rate")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "start_date", "budget", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "location")
    inlines = [ProjectMaterialInline]


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("name", "unit")
    search_fields = ("name",)


@admin.register(ProjectMaterial)
class ProjectMaterialAdmin(admin.ModelAdmin):
    list_display = ("project", "material", "planned_quantity", "planned_unit_rate")
    list_filter = ("project",)
