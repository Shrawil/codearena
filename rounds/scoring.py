from django.db import transaction
from django.utils import timezone
from . import streaks
from .models import Round, Stats


def standings(round_):
    """Rows ordered by solved (desc) then last-solve time (FR-RNK-01 to 04)."""
    rows = []
    for entry in round_.participants.select_related("user"):
        first = {}
        for sub in entry.submissions.filter(verdict="AC").order_by("received_at"):
            first.setdefault(sub.problem_id, sub.received_at)  # FR-SUB-09
        last = (max(first.values()) - entry.clock_started_at).total_seconds() if first else None
        rows.append({"user": entry.user, "solved": len(first), "seconds": last, "rank": None,
                     "first_at": min(first.values()) if first else None})
    rows.sort(key=lambda r: (-r["solved"], r["seconds"] or 0))
    previous = None
    for position, row in enumerate(rows, 1):
        if not row["solved"]:
            continue
        key = (row["solved"], row["seconds"])
        rank = previous[1] if previous and previous[0] == key else position
        row["rank"], previous = rank, (key, rank)
    return rows


@transaction.atomic
def settle(round_id):
    """Apply statistics exactly once, after all submissions are judged."""
    round_ = Round.objects.select_for_update().get(pk=round_id)
    if round_.status != "finished" or round_.settled:
        return
    if round_.participants.filter(submissions__verdict="PENDING").exists():
        return
    for row in standings(round_):
        if not row["solved"]:
            continue  # not a valid participation (FR-RND-13)
        stats, _ = Stats.objects.select_for_update().get_or_create(user=row["user"])
        stats.participations += 1
        stats.solved += row["solved"]
        stats.wins += row["rank"] == 1
        streaks.record_day(stats, timezone.localdate(row["first_at"]))
        stats.save()
    round_.settled = True
    round_.save(update_fields=["settled"])
