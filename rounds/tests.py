from datetime import timedelta
from io import StringIO
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone
from accounts.models import User
from . import services
from .models import Participation, Problem, Round


class RoundTests(TestCase):
    def setUp(self):
        call_command("seed_problems", stdout=StringIO())
        self.a, self.b = (User.objects.create_user(f"{n}@example.com", "x-Long-pass-123") for n in "ab")

    def expire(self, round_):
        Round.objects.filter(pk=round_.pk).update(ends_at=timezone.now() - timedelta(seconds=1))

    def start(self, mode=10):
        services.join(self.a, mode)
        return services.join(self.b, mode)

    def test_FR_RND_03_starts_on_second_join(self):
        self.assertEqual(services.join(self.a, 10).status, "waiting")
        round_ = services.join(self.b, 10)
        self.assertEqual((round_.status, round_.problems.count()), ("running", 2))

    def test_FR_RND_01_one_open_round_per_mode(self):
        Round.objects.create(mode=10)
        with self.assertRaises(IntegrityError):
            Round.objects.create(mode=10)

    def test_FR_RND_10_rejoin_keeps_join_time(self):
        round_ = self.start()
        before = Participation.objects.get(user=self.a).joined_at
        services.join(self.a, 15)
        services.join(self.a, 10)
        self.assertEqual(Participation.objects.get(user=self.a, round=round_).joined_at, before)

    def test_FR_RND_17_one_active_lane(self):
        services.join(self.a, 10)
        services.join(self.a, 15)
        self.assertEqual(Participation.objects.get(user=self.a, active=True).round.mode, 15)

    def test_FR_RND_06_and_16_next_round_carries_only_connected(self):
        round_ = self.start()
        Participation.objects.filter(user=self.b).update(last_seen=timezone.now() - timedelta(minutes=5))
        self.expire(round_)
        new = services.current_round(10)
        self.assertNotEqual(new.pk, round_.pk)
        self.assertEqual(list(new.participants.values_list("user", flat=True)), [self.a.pk])

    def test_FR_SUB_06_and_waiting_privacy(self):
        self.client.force_login(self.a)
        self.client.post("/rounds/10/join/")
        self.assertNotContains(self.client.get("/rounds/10/"), "<article>")
        services.join(self.b, 10)
        page = self.client.get("/rounds/10/")
        self.assertContains(page, "<article>", count=2)
        self.assertNotIn("tests", page.context)

    def test_join_requires_post_and_valid_mode(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get("/rounds/10/join/").status_code, 405)
        self.assertEqual(self.client.get("/rounds/11/").status_code, 404)

    def test_FR_RND_16_status_check_keeps_user_connected(self):
        round_ = self.start()
        Participation.objects.filter(user=self.a).update(last_seen=timezone.now() - timedelta(minutes=5))
        self.expire(round_)
        self.client.force_login(self.a)
        data = self.client.get("/rounds/10/state/").json()
        self.assertNotEqual(data["round"], round_.pk)
        self.assertTrue(data["joined"])

    def test_problems_do_not_repeat_until_full_cycle(self):
        # Use exactly 10 active problems so 5 rounds of mode 10 (2 each) cover all 10 without repeats.
        keep = list(Problem.objects.order_by("id").values_list("id", flat=True)[:10])
        Problem.objects.exclude(pk__in=keep).update(is_active=False)
        Problem.objects.update(appeared=False)

        seen_first_cycle = []
        for i in range(5):
            r = self.start(10)
            ids = list(r.problems.values_list("id", flat=True))
            self.assertEqual(len(ids), 2)
            seen_first_cycle.extend(ids)
            if i < 4:
                Participation.objects.filter(round=r).update(active=False)
                services.finish(r.pk)

        self.assertEqual(len(seen_first_cycle), 10)
        self.assertEqual(set(seen_first_cycle), set(keep))
        self.assertFalse(Problem.objects.filter(pk__in=keep, appeared=False).exists())

        # Next round resets the cycle and marks only the newly picked 2 as appeared.
        Participation.objects.filter(round=r).update(active=False)
        services.finish(r.pk)
        r6 = self.start(10)
        r6_ids = set(r6.problems.values_list("id", flat=True))
        self.assertEqual(len(r6_ids), 2)
        self.assertEqual(set(Problem.objects.filter(pk__in=keep, appeared=True).values_list("id", flat=True)), r6_ids)

    def test_problem_cycle_wraparound_uses_unseen_first_without_duplicates(self):
        keep = list(Problem.objects.order_by("id").values_list("id", flat=True)[:10])
        Problem.objects.exclude(pk__in=keep).update(is_active=False)
        Problem.objects.filter(pk__in=keep[:9]).update(appeared=True)
        Problem.objects.filter(pk=keep[9]).update(appeared=False)

        r = self.start(15)  # needs 3, only 1 unseen left
        picked = list(r.problems.values_list("id", flat=True))
        self.assertEqual(len(picked), 3)
        self.assertEqual(len(set(picked)), 3)
        self.assertIn(keep[9], picked)
        self.assertEqual(set(Problem.objects.filter(pk__in=keep, appeared=True).values_list("id", flat=True)), set(picked))
