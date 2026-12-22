import random
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from .models import MODES, Participation, Problem, Round

CONNECTED = timedelta(seconds=90)


class CannotJoin(Exception):
    pass


def open_round(mode):
    return Round.objects.select_for_update().exclude(status="finished").get_or_create(mode=mode)[0]


def _start_if_ready(round_, now):
    if round_.status != "waiting" or round_.participants.count() < 2:
        return
    ids = list(Problem.objects.filter(is_active=True, tests__isnull=False).values_list("id", flat=True).distinct())
    if len(ids) < MODES[round_.mode]:
        return
    round_.problems.set(random.sample(ids, MODES[round_.mode]))
    round_.status, round_.started_at = "running", now
    round_.ends_at = now + timedelta(minutes=round_.mode)
    round_.save()
    round_.participants.update(clock_started_at=now)


@transaction.atomic
def finish(round_id):
    """End a running round once, open the next and carry over connected users."""
    old = Round.objects.select_for_update().get(pk=round_id)
    if old.status != "running":
        return
    now = timezone.now()
    old.status, old.ends_at = "finished", min(old.ends_at, now)
    old.save()
    movers = list(old.participants.filter(active=True, last_seen__gte=now - CONNECTED))
    old.participants.update(active=False)
    new = open_round(old.mode)
    for p in movers:
        Participation.objects.create(round=new, user_id=p.user_id, joined_at=now, last_seen=p.last_seen)
    _start_if_ready(new, now)


@transaction.atomic
def current_round(mode):
    round_ = open_round(mode)
    if round_.status == "running" and timezone.now() >= round_.ends_at:
        finish(round_.pk)
        round_ = open_round(mode)
    else:
        _start_if_ready(round_, timezone.now())
    return round_


@transaction.atomic
def join(user, mode):
    if not (user.is_authenticated and user.is_active):
        raise CannotJoin("You can't join rounds.")
    if Problem.objects.filter(is_active=True, tests__isnull=False).distinct().count() < MODES[mode]:
        raise CannotJoin("This lane doesn't have enough problems yet.")
    round_ = current_round(mode)
    now = timezone.now()
    Participation.objects.filter(user=user, active=True).exclude(round=round_).update(active=False)
    entry, created = Participation.objects.get_or_create(
        round=round_, user=user,
        defaults={"joined_at": now, "last_seen": now, "clock_started_at": now if round_.status == "running" else None})
    if not created:
        entry.active, entry.last_seen = True, now
        entry.save(update_fields=["active", "last_seen"])
    _start_if_ready(round_, now)
    return round_
