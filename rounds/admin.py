from django.contrib import admin
from . import services
from .models import Problem, Round, TestCase


class TestInline(admin.TabularInline):
    model = TestCase
    extra = 1


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "appeared")
    list_filter = ("is_active", "appeared")
    inlines = [TestInline]


@admin.action(description="End selected running rounds")
def end_rounds(modeladmin, request, queryset):
    for round_ in queryset:
        services.finish(round_.pk)


@admin.register(Round)
class RoundAdmin(admin.ModelAdmin):
    list_display = ("id", "mode", "status", "started_at", "ends_at")
    actions = [end_rounds]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return obj is None
