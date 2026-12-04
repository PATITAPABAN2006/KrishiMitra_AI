from django.contrib import admin
from .models import FarmerProfile


@admin.register(FarmerProfile)
class FarmerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "full_name",
        "preferred_language",
        "state",
        "district",
        "land_area_acres",
        "land_ownership",
    )
    list_filter = ("preferred_language", "state", "land_ownership")
    search_fields = ("user__email", "user__username", "full_name", "district", "village")

# Register your models here.
