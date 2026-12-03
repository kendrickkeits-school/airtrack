"""Integration tests for DatabaseManager.

Each test uses its own temporary folder, so the real airtrack.db is
never touched.
"""

import os
import sqlite3
import tempfile
import unittest
from datetime import date

from aircraft import Aircraft
from database import DatabaseManager


def make_plane(tail="N12345"):
    return Aircraft(tail, "Cessna", "172S", 1250.0, date(2026, 1, 10), 1160.0)


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp.name, "airtrack.db")
        self.backup_path = os.path.join(self.temp.name, "airtrack_backup.db")
        self.db = DatabaseManager(self.db_path, self.backup_path)

    def tearDown(self):
        self.temp.cleanup()

    def reopen(self):
        """Simulate closing and reopening the program (Use Case 5)."""
        db = DatabaseManager(self.db_path, self.backup_path)
        db.load_all()
        return db

    def test_missing_file_creates_new_database(self):
        self.assertFalse(os.path.exists(self.db_path))
        self.assertEqual(self.db.load_all(), {})
        self.assertTrue(os.path.exists(self.db_path))

    def test_save_and_reload(self):
        self.db.load_all()
        self.db.save_aircraft(make_plane())
        plane = self.reopen().aircraft["N12345"]
        self.assertEqual(plane.model, "172S")
        self.assertEqual(plane.total_hours, 1250.0)
        self.assertEqual(plane.last_annual_date, date(2026, 1, 10))
        self.assertEqual(plane.last_100hr_hours, 1160.0)

    def test_duplicate_tail_is_rejected(self):
        self.db.load_all()
        self.db.save_aircraft(make_plane())
        with self.assertRaises(ValueError):
            self.db.save_aircraft(make_plane())

    def test_add_flight_saves_flight_and_total(self):
        self.db.load_all()
        self.db.save_aircraft(make_plane())
        self.db.add_flight("N12345", date(2026, 12, 1), 4.5)
        self.assertEqual(self.db.aircraft["N12345"].total_hours, 1254.5)
        db2 = self.reopen()
        self.assertEqual(db2.aircraft["N12345"].total_hours, 1254.5)
        self.assertEqual(db2.flight_count("N12345"), 1)

    def test_update_aircraft_saves_inspection(self):
        self.db.load_all()
        self.db.save_aircraft(make_plane())
        plane = self.db.aircraft["N12345"]
        plane.record_annual(date(2026, 11, 1))
        self.db.update_aircraft(plane)
        self.assertEqual(self.reopen().aircraft["N12345"].last_annual_date, date(2026, 11, 1))

    def test_sql_text_is_stored_as_plain_value(self):
        # parameterized queries keep this from running as SQL
        self.db.load_all()
        tricky = make_plane("N1'; DROP TABLE aircraft;--")
        self.db.save_aircraft(tricky)
        self.assertIn("N1'; DROP TABLE aircraft;--", self.reopen().aircraft)

    def test_bad_row_is_skipped(self):
        self.db.load_all()
        self.db.save_aircraft(make_plane("N11111"))
        con = sqlite3.connect(self.db_path)
        with con:
            con.execute("INSERT INTO aircraft VALUES ('N22222', 'Piper', 'PA-28', "
                        "900, 'not a date', 850)")
        con.close()
        db2 = self.reopen()
        self.assertIn("N11111", db2.aircraft)
        self.assertNotIn("N22222", db2.aircraft)
        self.assertEqual(db2.bad_rows, ["N22222"])

    def test_corrupt_file_raises_error(self):
        with open(self.db_path, "wb") as f:
            f.write(os.urandom(4096))
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.load_all()

    def test_backup_and_restore(self):
        self.db.load_all()
        self.db.save_aircraft(make_plane())
        self.db.make_backup()
        self.assertTrue(os.path.exists(self.backup_path))

        # damage the main file, then restore it
        with open(self.db_path, "wb") as f:
            f.write(os.urandom(4096))
        self.db.restore_backup()
        self.assertIn("N12345", self.reopen().aircraft)
        self.assertTrue(os.path.exists(self.db_path + ".damaged"))

    def test_failed_write_changes_nothing(self):
        # if the database write fails, the Aircraft object must not change
        self.db.load_all()
        self.db.save_aircraft(make_plane())
        con = sqlite3.connect(self.db_path)
        with con:
            con.execute("DROP TABLE flights")   # force the next write to fail
        con.close()
        with self.assertRaises(sqlite3.Error):
            self.db.add_flight("N12345", date(2026, 12, 1), 4.5)
        self.assertEqual(self.db.aircraft["N12345"].total_hours, 1250.0)
        self.assertEqual(self.reopen().aircraft["N12345"].total_hours, 1250.0)


if __name__ == "__main__":
    unittest.main()
