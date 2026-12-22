from django.core.management.base import BaseCommand
from rounds.models import Problem

# Each entry: (title, statement, [(stdin, expected_stdout), ...])
SAMPLES = [
    # --- Core starter set (original 6) ---
    (
        "Sum of two",
        "Read two integers on one line. Print their sum.",
        [("2 3", "5")],
    ),
    (
        "Reverse it",
        "Read one word. Print it reversed.",
        [("code", "edoc")],
    ),
    (
        "Largest",
        "Read integers on one line. Print the largest.",
        [("4 9 2", "9")],
    ),
    (
        "Even or odd",
        "Read an integer. Print Even or Odd.",
        [("7", "Odd")],
    ),
    (
        "Vowel count",
        "Read one lowercase word. Print how many vowels it has.",
        [("arena", "3")],
    ),
    (
        "Factorial",
        "Read n (0 to 10). Print n!.",
        [("5", "120")],
    ),
    # --- Classic problems inspired by LeetCode ---
    (
        "Two sum indices",
        "Line 1 contains a target integer. Line 2 contains space-separated integers.\n"
        "Exactly one pair of distinct elements sums to the target.\n"
        "Print their 0-based indices i j (with i < j) separated by a space.",
        [
            ("9\n2 7 11 15", "0 1"),
            ("6\n3 2 4", "1 2"),
            ("6\n3 3", "0 1"),
            ("-1\n4 -5 2 8", "0 1"),
        ],
    ),
    (
        "Valid parentheses",
        "Read one string containing only the characters (, ), [, ], {, }.\n"
        "Print YES if every bracket is closed in the correct order, otherwise print NO.",
        [
            ("()[]{}", "YES"),
            ("([{}])", "YES"),
            ("(]", "NO"),
            ("([)]", "NO"),
            ("(((", "NO"),
        ],
    ),
    (
        "Move zeroes",
        "Read space-separated integers on one line.\n"
        "Move all 0s to the end while keeping the relative order of non-zero numbers.\n"
        "Print the resulting integers separated by spaces.",
        [
            ("0 1 0 3 12", "1 3 12 0 0"),
            ("0 0 0", "0 0 0"),
            ("1 2 3", "1 2 3"),
            ("4 0 5 0 0 -1", "4 5 -1 0 0 0"),
        ],
    ),
    (
        "Best time to buy stock",
        "Read space-separated daily stock prices on one line.\n"
        "You may buy once and sell once on a later day.\n"
        "Print the maximum profit possible, or 0 if no profit can be made.",
        [
            ("7 1 5 3 6 4", "5"),
            ("7 6 4 3 1", "0"),
            ("2 4 1", "2"),
            ("5", "0"),
        ],
    ),
    (
        "Single number",
        "Read space-separated integers where every value appears exactly twice except one.\n"
        "Print the integer that appears only once.",
        [
            ("2 2 1", "1"),
            ("4 1 2 1 2", "4"),
            ("99", "99"),
            ("-3 7 -3 8 7", "8"),
        ],
    ),
    (
        "Maximum subarray sum",
        "Read space-separated integers (at least one) on one line.\n"
        "Print the largest possible sum of a contiguous non-empty subarray.",
        [
            ("-2 1 -3 4 -1 2 1 -5 4", "6"),
            ("1", "1"),
            ("5 4 -1 7 8", "23"),
            ("-5 -2 -9 -1", "-1"),
        ],
    ),
    # --- Classic problems inspired by HackerRank ---
    (
        "Diagonal difference",
        "Line 1 contains an integer n. The next n lines each contain n space-separated integers forming a square matrix.\n"
        "Print the absolute difference between the sums of its primary and secondary diagonals.",
        [
            ("3\n11 2 4\n4 5 6\n10 8 -12", "15"),
            ("2\n1 2\n3 4", "0"),
            ("1\n7", "0"),
            ("3\n1 2 3\n4 5 6\n7 8 9", "0"),
        ],
    ),
    (
        "Mini-max sum",
        "Read 5 space-separated integers on one line.\n"
        "Print the minimum sum and maximum sum obtainable by adding exactly 4 of them, separated by a space.",
        [
            ("1 2 3 4 5", "10 14"),
            ("7 69 2 221 8974", "299 9271"),
            ("5 5 5 5 5", "20 20"),
            ("-1 0 1 2 3", "2 6"),
        ],
    ),
    (
        "Staircase",
        "Read an integer n (1 <= n <= 20).\n"
        "Print a right-aligned staircase of height n using spaces and '#' characters.",
        [
            ("1", "#"),
            ("3", "  #\n ##\n###"),
            ("4", "   #\n  ##\n ###\n####"),
        ],
    ),
    (
        "CamelCase words",
        "Read one camelCase word (starts with a lowercase letter; each subsequent word starts with an uppercase letter).\n"
        "Print the total number of words.",
        [
            ("saveChangesInTheEditor", "5"),
            ("one", "1"),
            ("aBC", "3"),
            ("helloWorld", "2"),
        ],
    ),
    (
        "Migratory birds",
        "Read space-separated integer bird type IDs on one line.\n"
        "Print the ID that appears most frequently. If there is a tie, print the smallest ID.",
        [
            ("1 4 4 4 5 3", "4"),
            ("1 2 3 4 5 4 3 2 1 3 4", "3"),
            ("7 7 2 2", "2"),
            ("9", "9"),
        ],
    ),
    (
        "Grading rounding",
        "Line 1 contains n. The next n lines each contain an integer grade (0 to 100).\n"
        "If a grade is 38 or higher and the difference to the next multiple of 5 is less than 3, round it up to that multiple of 5.\n"
        "Print each final grade on its own line.",
        [
            ("4\n73\n67\n38\n33", "75\n67\n40\n33"),
            ("3\n37\n84\n29", "37\n85\n29"),
            ("2\n100\n42", "100\n42"),
        ],
    ),
    # --- Classic problems inspired by Codeforces ---
    (
        "Watermelon split",
        "Read an integer weight w (1 <= w <= 100).\n"
        "Print YES if it can be divided into two positive even integer weights, otherwise print NO.",
        [
            ("8", "YES"),
            ("2", "NO"),
            ("7", "NO"),
            ("4", "YES"),
        ],
    ),
    (
        "Way too long words",
        "Line 1 contains n. The next n lines each contain one word.\n"
        "If a word has length strictly greater than 10, replace it with its first letter, the count of letters between the first and last, and its last letter.\n"
        "Print each resulting word on its own line.",
        [
            ("4\nword\nlocalization\ninternationalization\npneumonoultramicroscopicsilicovolcanoconiosis", "word\nl10n\ni18n\np43s"),
            ("2\nabcdefghij\nabcdefghijk", "abcdefghij\na9k"),
        ],
    ),
    (
        "Team problems",
        "Line 1 contains n. Each of the next n lines contains three space-separated integers (0 or 1).\n"
        "Print how many lines contain at least two 1s.",
        [
            ("3\n1 1 0\n1 1 1\n1 0 0", "2"),
            ("2\n1 0 0\n0 1 1", "1"),
            ("3\n0 0 0\n0 0 1\n1 0 0", "0"),
        ],
    ),
    (
        "Next round",
        "Line 1 contains integers n and k (1 <= k <= n).\n"
        "Line 2 contains n non-increasing integer scores.\n"
        "A participant advances if their score is positive and at least the k-th participant's score (1-based).\n"
        "Print how many participants advance.",
        [
            ("8 5\n10 9 8 7 7 7 5 5", "6"),
            ("4 2\n0 0 0 0", "0"),
            ("5 3\n5 5 5 2 1", "3"),
            ("3 1\n10 0 0", "1"),
        ],
    ),
    (
        "Helpful maths",
        "Read a sum consisting of digits 1, 2, and 3 separated by '+' signs.\n"
        "Print the same sum with its digits rearranged in non-decreasing order.",
        [
            ("3+2+1", "1+2+3"),
            ("1+1+3+1+3", "1+1+1+3+3"),
            ("2", "2"),
            ("3+3+2+1+2", "1+2+2+3+3"),
        ],
    ),
    (
        "Stones on the table",
        "Read a string representing colored stones in a row (characters R, G, B).\n"
        "Print the minimum number of stones to remove so that no two adjacent stones have the same color.",
        [
            ("RRG", "1"),
            ("RRRRR", "4"),
            ("BRBG", "0"),
            ("RGBBBG", "2"),
        ],
    ),
    # --- Classic problems inspired by GeeksforGeeks ---
    (
        "Missing number",
        "Line 1 contains integer n.\n"
        "Line 2 contains n - 1 distinct integers chosen from 1 to n.\n"
        "Print the missing integer.",
        [
            ("5\n1 2 4 5", "3"),
            ("4\n2 3 4", "1"),
            ("2\n1", "2"),
            ("6\n6 3 1 4 2", "5"),
        ],
    ),
    (
        "Check anagram",
        "Read two lowercase strings, one per line.\n"
        "Print YES if they are anagrams of each other (same character counts), otherwise print NO.",
        [
            ("listen\nsilent", "YES"),
            ("triangle\nintegral", "YES"),
            ("rat\ncar", "NO"),
            ("aabb\nabb", "NO"),
        ],
    ),
    (
        "First non-repeating character",
        "Read one lowercase string.\n"
        "Print the first character that appears exactly once in the string, or -1 if none exists.",
        [
            ("geeksforgeeks", "f"),
            ("aabbcc", "-1"),
            ("leetcode", "l"),
            ("swiss", "w"),
        ],
    ),
    (
        "Equilibrium index",
        "Read space-separated integers on one line.\n"
        "Print the smallest 0-based index where the sum of elements strictly to its left equals the sum of elements strictly to its right.\n"
        "Print -1 if no such index exists.",
        [
            ("1 3 5 2 2", "2"),
            ("1 2 3", "-1"),
            ("2 0 2", "1"),
            ("0 1 -1", "0"),
        ],
    ),
    (
        "Palindrome check",
        "Read one line of text.\n"
        "Ignore case and all non-alphanumeric characters. Print YES if it reads the same forward and backward, otherwise print NO.",
        [
            ("A man, a plan, a canal: Panama", "YES"),
            ("race a car", "NO"),
            ("No 'x' in Nixon", "YES"),
            ("12321", "YES"),
        ],
    ),
    (
        "Leader elements",
        "Read space-separated integers on one line.\n"
        "An element is a leader if it is strictly greater than every element to its right (the last element is always a leader).\n"
        "Print all leaders in left-to-right order separated by spaces.",
        [
            ("16 17 4 3 5 2", "17 5 2"),
            ("10 4 2 4 1", "10 4 1"),
            ("5 5 5", "5"),
            ("1 2 3 4", "4"),
        ],
    ),
]


class Command(BaseCommand):
    help = "Add sample problems for local testing"

    def handle(self, *args, **options):
        added = 0
        for title, statement, cases in SAMPLES:
            problem, created = Problem.objects.get_or_create(title=title, defaults={"statement": statement})
            if created:
                added += 1
                for given, expected in cases:
                    problem.tests.create(input=given, expected_output=expected)
        self.stdout.write(f"Sample problems ready ({added} added, {len(SAMPLES)} total in bank).")
