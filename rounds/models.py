from django.conf import settings
from django.db import models
from django.db.models import Q

MODES = {10: 2, 15: 3, 20: 4, 25: 5, 30: 6}  # minutes: problem count (FR-RND-02)


class Problem(models.Model):
    title = models.CharField(max_length=100, unique=True)
    statement = models.TextField()
    time_limit_ms = models.PositiveIntegerField(default=2000)
    memory_limit_mb = models.PositiveIntegerField(default=256)
    is_active = models.BooleanField(default=True)
    appeared = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class TestCase(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="tests")
    input = models.TextField(blank=True)
    expected_output = models.TextField()


class Round(models.Model):
    class Status(models.TextChoices):
        WAITING = "waiting"
        RUNNING = "running"
        FINISHED = "finished"

    mode = models.PositiveSmallIntegerField(choices=[(m, f"{m} minutes") for m in MODES])
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.WAITING)
    started_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    settled = models.BooleanField(default=False)
    problems = models.ManyToManyField(Problem, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["mode"], condition=~Q(status="finished"), name="one_open_round_per_mode")]


class Participation(models.Model):
    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    joined_at = models.DateTimeField()
    clock_started_at = models.DateTimeField(null=True, blank=True)
    last_seen = models.DateTimeField()
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["round", "user"], name="one_entry_per_round"),
            models.UniqueConstraint(fields=["user"], condition=Q(active=True), name="one_active_lane"),
        ]


class Stats(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stats")
    wins = models.PositiveIntegerField(default=0)
    participations = models.PositiveIntegerField(default=0)
    solved = models.PositiveIntegerField(default=0)
    streak = models.PositiveIntegerField(default=0)
    saves = models.PositiveIntegerField(default=0)
    last_day = models.DateField(null=True, blank=True)
