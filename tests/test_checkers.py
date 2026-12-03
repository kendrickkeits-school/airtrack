"""Unit tests for Aircraft and the inspection checkers.

The numbers match the test inputs in my Module 6 System Test plan.
Test date is December 1, 2026.
"""

import unittest
from datetime import date

from aircraft import Aircraft
from checkers import AnnualChecker, HundredHourChecker, InspectionChecker, Status

TEST_DATE = date(2026, 12, 1)


def make_plane(total=1250.0, last_100=1160.0, last_annual=date(2026, 1, 10)):
    return Aircraft("N12345", "Cessna", "172S", total, last_annual, last_100)


class TestHundredHour(unittest.TestCase):

    def setUp(self):
        self.checker = HundredHourChecker()

    def test_starts_yellow_with_10_hours_left(self):
        plane = make_plane()
        self.assertEqual(plane.next_100hr_due(), 1260.0)
        self.assertEqual(self.checker.remaining(plane), 10.0)
        self.assertEqual(self.checker.status(plane), Status.YELLOW)

    def test_long_flight_turns_red(self):
        plane = make_plane()
        plane.log_flight(10.5)
        self.assertEqual(plane.total_hours, 1260.5)
        self.assertEqual(self.checker.remaining(plane), -0.5)
        self.assertEqual(self.checker.status(plane), Status.RED)

    def test_late_inspection_counts_against_next_interval(self):
        plane = make_plane()
        plane.log_flight(10.5)
        plane.record_100hr(1260.5)
        # next due is 100 hours after the old due point (1260), not after 1260.5
        self.assertEqual(plane.next_100hr_due(), 1360.0)
        self.assertEqual(self.checker.remaining(plane), 99.5)
        self.assertEqual(self.checker.status(plane), Status.GREEN)

    def test_early_inspection_resets_from_when_it_was_done(self):
        plane = make_plane(total=1255.0)
        plane.record_100hr(1255.0)
        self.assertEqual(plane.next_100hr_due(), 1355.0)

    def test_boundaries(self):
        # 10.1 hours left is green, 10.0 is yellow, 0.0 is red
        self.assertEqual(self.checker.status(make_plane(total=1249.9)), Status.GREEN)
        self.assertEqual(self.checker.status(make_plane(total=1250.0)), Status.YELLOW)
        self.assertEqual(self.checker.status(make_plane(total=1260.0)), Status.RED)

    def test_no_rounding_errors(self):
        plane = make_plane(total=0.0, last_100=0.0)
        for _ in range(10):
            plane.log_flight(0.1)
        self.assertEqual(plane.total_hours, 1.0)


class TestAnnual(unittest.TestCase):

    def setUp(self):
        self.checker = AnnualChecker()

    def test_green_61_days(self):
        plane = make_plane(last_annual=date(2026, 1, 10))
        self.assertEqual(self.checker.due_date(plane), date(2027, 1, 31))
        self.assertEqual(self.checker.remaining(plane, TEST_DATE), 61)
        self.assertEqual(self.checker.status(plane, TEST_DATE), Status.GREEN)

    def test_yellow_30_days(self):
        plane = make_plane(last_annual=date(2025, 12, 15))
        self.assertEqual(self.checker.due_date(plane), date(2026, 12, 31))
        self.assertEqual(self.checker.remaining(plane, TEST_DATE), 30)
        self.assertEqual(self.checker.status(plane, TEST_DATE), Status.YELLOW)

    def test_red_one_day_overdue(self):
        plane = make_plane(last_annual=date(2025, 11, 20))
        self.assertEqual(self.checker.due_date(plane), date(2026, 11, 30))
        self.assertEqual(self.checker.remaining(plane, TEST_DATE), -1)
        self.assertEqual(self.checker.status(plane, TEST_DATE), Status.RED)

    def test_boundaries(self):
        # due December 31, 2026: 31 days is green, 30 is yellow, 0 is red
        plane = make_plane(last_annual=date(2025, 12, 15))
        self.assertEqual(self.checker.status(plane, date(2026, 11, 30)), Status.GREEN)
        self.assertEqual(self.checker.status(plane, date(2026, 12, 1)), Status.YELLOW)
        self.assertEqual(self.checker.status(plane, date(2026, 12, 31)), Status.RED)

    def test_february_due_date(self):
        # last day of February works in a leap year
        plane = make_plane(last_annual=date(2027, 2, 3))
        self.assertEqual(self.checker.due_date(plane), date(2028, 2, 29))

    def test_record_annual(self):
        plane = make_plane(last_annual=date(2025, 11, 20))
        plane.record_annual(date(2026, 12, 1))
        self.assertEqual(self.checker.status(plane, TEST_DATE), Status.GREEN)


class TestAbstractChecker(unittest.TestCase):

    def test_cannot_create_base_class(self):
        with self.assertRaises(TypeError):
            InspectionChecker()


if __name__ == "__main__":
    unittest.main()
