import re
import threading
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rounds.models import Participation, Problem
from rounds.scoring import settle
from .models import Submission
from .runner import run_submission

MAX_CODE = 20_000
_queue_lock = threading.Lock()


class Rejected(Exception):
    pass


def _active_backend():
    backend = getattr(settings, "JUDGE_BACKEND", None)
    if backend is not None:
        return backend
    return "fake" if getattr(settings, "FAKE_JUDGE", False) else "none"


def submit(user, mode, problem_id, code):
    backend = _active_backend()
    if backend not in ("local", "fake"):
        raise Rejected("Submissions are closed until the secure judge is ready.")
    if not code.strip() or len(code) > MAX_CODE:
        raise Rejected(f"Code must be between 1 and {MAX_CODE} characters.")

    with transaction.atomic():
        now = timezone.now()  # server receipt time (FR-SUB-08, NFR-FAIR-01)
        entry = Participation.objects.filter(
            user=user, active=True, round__mode=mode, round__status="running", round__ends_at__gt=now
        ).first()
        if not entry or not entry.round.problems.filter(pk=problem_id).exists():
            raise Rejected("That problem isn't open for you. The round may have ended.")
        if backend == "local" and not Problem.objects.filter(pk=problem_id, tests__isnull=False).exists():
            raise Rejected("This problem has no test cases configured yet.")
        sub = Submission.objects.create(entry=entry, problem_id=problem_id, code=code, received_at=now)

    # Judge outside the write transaction so SQLite isn't locked while user code runs.
    process_queue()
    sub.refresh_from_db()
    return sub


def _judge_verdict(sub, backend):
    if backend == "fake":
        found = re.search(r"#\s*verdict:\s*(AC|WA|TLE|RE)\b", sub.code)
        return found.group(1) if found else "WA"
    problem = sub.problem
    tests = list(problem.tests.order_by("id").values_list("input", "expected_output"))
    return run_submission(sub.code, tests, problem.time_limit_ms, problem.memory_limit_mb)


def process_queue():
    """Judge PENDING submissions in FIFO order (FR-SUB-07) and settle finished rounds (FR-SUB-11)."""
    backend = _active_backend()
    if backend not in ("local", "fake"):
        return
    if not _queue_lock.acquire(blocking=False):
        return
    try:
        while True:
            sub = (
                Submission.objects.filter(verdict=Submission.Verdict.PENDING)
                .select_related("problem", "entry")
                .order_by("received_at", "id")
                .first()
            )
            if not sub:
                break
            verdict = _judge_verdict(sub, backend)
            with transaction.atomic():
                Submission.objects.filter(pk=sub.pk, verdict=Submission.Verdict.PENDING).update(verdict=verdict)
                settle(sub.entry.round_id)
    finally:
        _queue_lock.release()


def fake_judge():
    """Development helper kept for backwards compatibility with existing fake-judge tests."""
    with transaction.atomic():
        for sub in Submission.objects.filter(verdict=Submission.Verdict.PENDING).order_by("received_at", "id"):
            found = re.search(r"#\s*verdict:\s*(AC|WA|TLE|RE)\b", sub.code)
            sub.verdict = found.group(1) if found else "WA"
            sub.save(update_fields=["verdict"])
            settle(sub.entry.round_id)
