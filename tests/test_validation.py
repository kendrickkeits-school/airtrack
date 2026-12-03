"""Unit tests for the form input checks."""

import unittest
from datetime import date

from validation import (parse_date, parse_flight_hours, parse_hours,
                        parse_tail_number, parse_text)

TEST_DATE = date(2026, 12, 1)


class TestHours(unittest.TestCase):

    def test_good_value(self):
        self.assertEqual(parse_flight_hours("4.5"), 4.5)

    def test_rejects_bad_values(self):
        for bad in ["abc", "", "-2", "0", "25", "1e309", "inf", "nan"]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    parse_flight_hours(bad)

    def test_24_hours_is_allowed(self):
        self.assertEqual(parse_flight_hours("24"), 24.0)

    def test_zero_allowed_for_total_hours(self):
        self.assertEqual(parse_hours("0", "Total hours", allow_zero=True), 0.0)


class TestDates(unittest.TestCase):

    def test_good_date(self):
        self.assertEqual(parse_date("2026-11-15", "Date", TEST_DATE), date(2026, 11, 15))

    def test_rejects_bad_dates(self):
        for bad in ["2026-02-30", "12/01/2026", "", "yesterday"]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    parse_date(bad, "Date", TEST_DATE)

    def test_rejects_future_date(self):
        with self.assertRaises(ValueError):
            parse_date("2026-12-02", "Date", TEST_DATE)


class TestTailNumbers(unittest.TestCase):

    def test_cleans_up_input(self):
        self.assertEqual(parse_tail_number(" n12345 "), "N12345")

    def test_rejects_duplicate(self):
        with self.assertRaises(ValueError):
            parse_tail_number("N12345", existing_tails={"N12345"})

    def test_rejects_bad_tails(self):
        for bad in ["", "N", "N12345678901", "N1'; DROP TABLE aircraft", "N-123"]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    parse_tail_number(bad)


class TestText(unittest.TestCase):

    def test_rejects_blank_and_long_text(self):
        with self.assertRaises(ValueError):
            parse_text("   ", "Make")
        with self.assertRaises(ValueError):
            parse_text("x" * 31, "Make")


if __name__ == "__main__":
    unittest.main()
