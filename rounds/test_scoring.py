from datetime import date, timedelta
from io import StringIO
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from accounts.models import User
from judging import services as judge
from . import scoring, services, streaks
from .models import Round, Stats


@override_settings(JUDGE_BACKEND="fake")
class ScoringTests(TestCase):
    def setUp(self):
        call_command("seed_problems", stdout=StringIO())
        self.a, self.b = (User.objects.create_user(f"{n}@example.com", "x-Long-pass-123") for n in "ab")
        services.join(self.a, 10)
        self.round = services.join(self.b, 10)
        self.p1, self.p2 = self.round.problems.all()

    def solve(self, user, problem):
        judge.submit(user, 10, problem.pk, "# verdict: AC")

    def finish(self):
        services.finish(self.round.pk)

    def test_FR_RNK_01_more_solves_wins_and_stats_apply_once(self):
        self.solve(self.b, self.p1)
        self.solve(self.a, self.p1)
        self.solve(self.a, self.p2)
        self.finish()
        scoring.settle(self.round.pk)  # NFR-FAIR-02
        a, b = Stats.objects.get(user=self.a), Stats.objects.get(user=self.b)
        self.assertEqual((a.wins, a.participations, a.solved, a.streak), (1, 1, 2, 1))
        self.assertEqual((b.wins, b.solved), (0, 1))

    def test_FR_RNK_02_faster_last_solve_ranks_first(self):
        self.solve(self.b, self.p1)
        self.solve(self.a, self.p1)
        self.finish()
        rows = scoring.standings(Round.objects.get(pk=self.round.pk))
        self.assertEqual([(r["user"], r["rank"]) for r in rows], [(self.b, 1), (self.a, 2)])

    def test_FR_RND_13_no_solve_no_stats(self):
        self.finish()
        self.assertFalse(Stats.objects.exists())

    def test_FR_STR_03_and_06_save_earned_then_gap_resets(self):
        stats = Stats(user=self.a, streak=29, last_day=date(2026, 1, 1))
        streaks.record_day(stats, date(2026, 1, 2))
        self.assertEqual((stats.streak, stats.saves), (30, 1))
        streaks.record_day(stats, date(2026, 1, 4))
        self.assertEqual(stats.streak, 1)

    def test_FR_STR_05_cover_needs_enough_saves(self):
        today = timezone.localdate()
        stats = Stats.objects.create(user=self.a, streak=30, saves=1, last_day=today - timedelta(days=3))
        self.assertFalse(streaks.use_saves(self.a))
        stats.last_day = today - timedelta(days=2)
        stats.save()
        self.assertTrue(streaks.use_saves(self.a))
        stats.refresh_from_db()
        self.assertEqual((stats.streak, stats.saves), (30, 0))

    def test_results_show_only_own_code(self):
        judge.submit(self.b, 10, self.p1.pk, "secret_b = 1  # verdict: AC")
        self.finish()
        self.client.force_login(self.a)
        self.assertNotContains(self.client.get(f"/rounds/results/{self.round.pk}/"), "secret_b")
        self.assertContains(self.client.get("/"), "Recent rounds")
