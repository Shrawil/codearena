from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from .models import Stats


def missed_days(stats, today=None):
    if not stats.streak or not stats.last_day:
        return 0
    return max(0, ((today or timezone.localdate()) - stats.last_day).days - 1)


def current_streak(stats):
    return stats.streak if missed_days(stats) <= stats.saves else 0


def record_day(stats, day):
    """A valid participation on a server day (FR-STR-01, 03, 06). Caller saves."""
    if stats.last_day and day <= stats.last_day:
        return
    consecutive = stats.last_day and (day - stats.last_day).days == 1
    stats.streak = stats.streak + 1 if consecutive else 1
    if stats.streak % 30 == 0:
        stats.saves += 1
    stats.last_day = day


@transaction.atomic
def use_saves(user):
    """Cover every missed day, only if there are enough Saves."""
    stats = Stats.objects.select_for_update().get(user=user)
    missed = missed_days(stats)
    if not missed or missed > stats.saves:
        return False
    stats.saves -= missed
    stats.last_day = timezone.localdate() - timedelta(days=1)
    stats.save()
    return True
