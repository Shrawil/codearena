from datetime import timedelta
from io import StringIO
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from accounts.models import User
from rounds import services as rounds
from rounds.models import Problem, Round, Stats
from . import services
from .models import Submission
from .runner import run_submission


@override_settings(JUDGE_BACKEND="fake")
class SubmissionTests(TestCase):
    def setUp(self):
        call_command("seed_problems", stdout=StringIO())
        self.a, self.b, self.c = (User.objects.create_user(f"{n}@example.com", "x-Long-pass-123") for n in "abc")
        rounds.join(self.a, 10)
        self.round = rounds.join(self.b, 10)
        self.problem = self.round.problems.first()

    def send(self, user=None, problem=None, code="# verdict: AC"):
        return services.submit(user or self.a, 10, (problem or self.problem).pk, code)

    def test_FR_SUB_08_server_time_and_verdict(self):
        before = timezone.now()
        self.send()
        sub = Submission.objects.get()
        self.assertEqual(sub.verdict, "AC")
        self.assertTrue(before <= sub.received_at <= timezone.now())

    def test_FR_SUB_10_rejects_outsiders_wrong_problem_and_late(self):
        with self.assertRaises(services.Rejected):
            self.send(user=self.c)
        with self.assertRaises(services.Rejected):
            self.send(problem=Problem.objects.exclude(round=self.round).first())
        Round.objects.filter(pk=self.round.pk).update(ends_at=timezone.now() - timedelta(seconds=1))
        with self.assertRaises(services.Rejected):
            self.send()
        self.assertEqual(Submission.objects.count(), 0)

    @override_settings(JUDGE_BACKEND="none")
    def test_NFR_SEC_04_closed_without_a_judge(self):
        with self.assertRaises(services.Rejected):
            self.send()

    def test_users_see_only_their_own_results(self):
        url = f"/rounds/10/submit/{self.problem.pk}/"
        self.client.force_login(self.a)
        self.client.post(url, {"code": "# verdict: TLE"})
        self.assertContains(self.client.get("/rounds/10/"), "Time Limit Exceeded")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get("/rounds/10/"), "Time Limit Exceeded")


@override_settings(JUDGE_BACKEND="local")
class LocalJudgeTests(TestCase):
    def setUp(self):
        self.a, self.b = (User.objects.create_user(f"{n}@example.com", "x-Long-pass-123") for n in "ab")
        self.p1 = Problem.objects.create(title="Echo sum", statement="Add two numbers", time_limit_ms=500, memory_limit_mb=128)
        self.p1.tests.create(input="2 3\n", expected_output="5\n")
        self.p1.tests.create(input="10 25\n", expected_output="35")
        self.p2 = Problem.objects.create(title="Reverse word", statement="Reverse one word", time_limit_ms=500, memory_limit_mb=128)
        self.p2.tests.create(input="secretinput\n", expected_output="tupniterces")
        rounds.join(self.a, 10)
        self.round = rounds.join(self.b, 10)

    def test_FR_SUB_03_04_05_real_verdicts(self):
        ac_sub = services.submit(self.a, 10, self.p1.pk, "print(sum(map(int, input().split())))")
        self.assertEqual(ac_sub.verdict, "AC")

        wa_sub = services.submit(self.a, 10, self.p1.pk, "print(0)")
        self.assertEqual(wa_sub.verdict, "WA")

        re_sub = services.submit(self.a, 10, self.p2.pk, "n = int(input())\nprint(int(str(n)[::-1]))")
        self.assertEqual(re_sub.verdict, "RE")

        tle_sub = services.submit(self.a, 10, self.p1.pk, "while True: pass")
        self.assertEqual(tle_sub.verdict, "TLE")

    def test_FR_SUB_04_requires_all_tests_to_pass(self):
        sub = services.submit(self.a, 10, self.p1.pk, "print(5)")
        self.assertEqual(sub.verdict, "WA")

    def test_FR_SUB_06_hidden_tests_never_shown(self):
        self.client.force_login(self.a)
        res = self.client.post(f"/rounds/10/submit/{self.p2.pk}/", {"code": "print('wrong')"}, follow=True)
        self.assertNotContains(res, "secretinput")
        self.assertNotContains(res, "tupniterces")
        self.assertContains(res, "Wrong Answer")

    def test_FR_SUB_07_and_11_queue_settles_finished_round(self):
        entry = self.round.participants.get(user=self.a)
        Submission.objects.create(
            entry=entry,
            problem=self.p1,
            code="print(sum(map(int, input().split())))",
            received_at=timezone.now(),
        )
        rounds.finish(self.round.pk)
        self.round.refresh_from_db()
        self.assertFalse(self.round.settled)
        services.process_queue()
        self.round.refresh_from_db()
        self.assertTrue(self.round.settled)
        stats = Stats.objects.get(user=self.a)
        self.assertEqual((stats.wins, stats.solved, stats.participations), (1, 1, 1))

    def test_NFR_SEC_05_output_limit_and_memory_limit(self):
        self.assertEqual(run_submission("print('x' * 2000000)", [("", "")], time_limit_ms=2000), "RE")
        self.assertEqual(
            run_submission("a = bytearray(300 * 1024 * 1024)\nprint(len(a))", [("", "1")], time_limit_ms=2000, memory_limit_mb=64),
            "RE",
        )
