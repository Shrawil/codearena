from django.core.management.base import BaseCommand
from rounds.models import Problem

SAMPLES = [
    ("Sum of two", "Read two integers on one line. Print their sum.", "2 3", "5"),
    ("Reverse it", "Read one word. Print it reversed.", "code", "edoc"),
    ("Largest", "Read integers on one line. Print the largest.", "4 9 2", "9"),
    ("Even or odd", "Read an integer. Print Even or Odd.", "7", "Odd"),
    ("Vowel count", "Read one lowercase word. Print how many vowels it has.", "arena", "3"),
    ("Factorial", "Read n (0 to 10). Print n!.", "5", "120"),
]


class Command(BaseCommand):
    help = "Add sample problems for local testing"

    def handle(self, *args, **options):
        for title, statement, given, expected in SAMPLES:
            problem, created = Problem.objects.get_or_create(title=title, defaults={"statement": statement})
            if created:
                problem.tests.create(input=given, expected_output=expected)
        self.stdout.write("Sample problems ready.")
