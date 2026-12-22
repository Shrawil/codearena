from django.db import models


class Submission(models.Model):
    class Verdict(models.TextChoices):
        PENDING = "PENDING", "Judging"
        AC = "AC", "Accepted"
        WA = "WA", "Wrong Answer"
        TLE = "TLE", "Time Limit Exceeded"
        RE = "RE", "Runtime Error"

    entry = models.ForeignKey("rounds.Participation", on_delete=models.CASCADE, related_name="submissions")
    problem = models.ForeignKey("rounds.Problem", on_delete=models.PROTECT)
    code = models.TextField()
    received_at = models.DateTimeField()
    verdict = models.CharField(max_length=7, choices=Verdict.choices, default=Verdict.PENDING)

    class Meta:
        ordering = ["received_at", "id"]
