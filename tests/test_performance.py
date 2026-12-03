"""Performance checks from my Module 6 plan.

Builds a database with 50 aircraft and 5,000 flights, then times
start-up and one save with time.perf_counter.
"""

import os
import sqlite3
import tempfile
import time
import unittest
from datetime import date

from database import DatabaseManager

NUM_AIRCRAFT = 50
NUM_FLIGHTS = 5000


class TestPerformance(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.temp.name, "airtrack.db")
        db = DatabaseManager(cls.db_path, os.path.join(cls.temp.name, "backup.db"))
        db.create_tables()

        con = sqlite3.connect(cls.db_path)
        with con:
            for i in range(NUM_AIRCRAFT):
                con.execute("INSERT INTO aircraft VALUES (?, 'Cessna', '172S', 1000, "
                            "'2026-06-01', 950)", (f"N{10000 + i}",))
            for i in range(NUM_FLIGHTS):
                con.execute("INSERT INTO flights (tail_number, flight_date, hours) "
                            "VALUES (?, '2026-11-01', 1.2)", (f"N{10000 + i % NUM_AIRCRAFT}",))
        con.close()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_start_up_under_2_seconds(self):
        db = DatabaseManager(self.db_path, os.path.join(self.temp.name, "backup.db"))
        start = time.perf_counter()
        db.load_all()
        db.make_backup()
        elapsed = time.perf_counter() - start
        print(f"\nStart-up with {NUM_AIRCRAFT} aircraft and {NUM_FLIGHTS} flights: "
              f"{elapsed:.3f} s")
        self.assertEqual(len(db.aircraft), NUM_AIRCRAFT)
        self.assertLess(elapsed, 2.0)

    def test_save_under_1_second(self):
        db = DatabaseManager(self.db_path, os.path.join(self.temp.name, "backup.db"))
        db.load_all()
        start = time.perf_counter()
        db.add_flight("N10000", date(2026, 12, 1), 1.5)
        elapsed = time.perf_counter() - start
        print(f"\nSaving one flight: {elapsed:.3f} s")
        self.assertLess(elapsed, 1.0)


if __name__ == "__main__":
    unittest.main()
