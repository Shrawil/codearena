from django.contrib import admin
from .models import Submission


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("id", "entry_id", "problem", "verdict", "received_at")
    readonly_fields = ("entry", "problem", "code", "received_at", "verdict")

    def has_add_permission(self, request):
        return False
