from django.contrib import admin
from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "username", "is_staff", "date_joined")
    search_fields = ("email", "username")
    fields = ("email", "username", "is_active", "is_staff", "is_superuser")

    def has_add_permission(self, request):
        return False
