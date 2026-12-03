"""DatabaseManager for AirTrack.

Reads and writes the SQLite file. This is the only file that runs SQL.
"""

import logging
import os
import shutil
import sqlite3
from datetime import date

from aircraft import Aircraft

DB_FILE = "airtrack.db"
BACKUP_FILE = "airtrack_backup.db"


class DatabaseManager:
    """Saves and loads aircraft and flights."""

    def __init__(self, db_path: str = DB_FILE, backup_path: str = BACKUP_FILE):
        self.db_path = db_path
        self.backup_path = backup_path
        self.aircraft = {}       # tail number -> Aircraft
        self.bad_rows = []       # tail numbers that failed to load

    def connect(self):
        # timeout=5 makes SQLite keep retrying for 5 seconds if another
        # program has the file locked
        return sqlite3.connect(self.db_path, timeout=5)

    def create_tables(self):
        """Make both tables if they don't exist yet."""
        con = self.connect()
        try:
            with con:
                con.execute("""
                    CREATE TABLE IF NOT EXISTS aircraft (
                        tail_number      TEXT PRIMARY KEY,
                        make             TEXT NOT NULL,
                        model            TEXT NOT NULL,
                        total_hours      REAL NOT NULL,
                        last_annual_date TEXT NOT NULL,
                        last_100hr_hours REAL NOT NULL
                    )""")
                con.execute("""
                    CREATE TABLE IF NOT EXISTS flights (
                        flight_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                        tail_number TEXT NOT NULL,
                        flight_date TEXT NOT NULL,
                        hours       REAL NOT NULL,
                        FOREIGN KEY (tail_number) REFERENCES aircraft (tail_number)
                    )""")
        finally:
            con.close()

    def load_all(self) -> dict:
        """Load every aircraft into the dictionary and return it.

        A row with bad data gets skipped and logged so the rest of the
        fleet still loads. sqlite3 errors (missing tables, locked or
        corrupt file) are passed up to the GUI to handle.
        """
        self.create_tables()
        self.aircraft = {}
        self.bad_rows = []

        con = self.connect()
        try:
            rows = con.execute("SELECT tail_number, make, model, total_hours, "
                               "last_annual_date, last_100hr_hours FROM aircraft").fetchall()
        finally:
            con.close()

        for row in rows:
            try:
                tail, make, model, total, annual, last_100 = row
                plane = Aircraft(tail, make, model, float(total),
                                 date.fromisoformat(annual), float(last_100))
                self.aircraft[tail] = plane
            except (TypeError, ValueError) as err:
                logging.warning("Skipped bad aircraft row %s: %s", row[0], err)
                self.bad_rows.append(str(row[0]))
        return self.aircraft

    def make_backup(self):
        """Copy the database to the backup file using sqlite3's backup method."""
        if not os.path.exists(self.db_path):
            return
        src = self.connect()
        dst = sqlite3.connect(self.backup_path)
        try:
            src.backup(dst)
        finally:
            src.close()
            dst.close()

    def restore_backup(self) -> None:
        """Replace the database file with the backup copy.

        The damaged file is kept as airtrack.db.damaged in case it is needed later.
        """
        if os.path.exists(self.db_path):
            shutil.copyfile(self.db_path, self.db_path + ".damaged")
        shutil.copyfile(self.backup_path, self.db_path)

    def save_aircraft(self, plane: Aircraft) -> None:
        """Add a new aircraft."""
        if plane.tail_number in self.aircraft:
            raise ValueError(f"{plane.tail_number} is already in the fleet.")
        con = self.connect()
        try:
            with con:   # commits if it works, rolls back if it fails
                con.execute("INSERT INTO aircraft VALUES (?, ?, ?, ?, ?, ?)",
                            (plane.tail_number, plane.make, plane.model,
                             plane.total_hours, plane.last_annual_date.isoformat(),
                             plane.last_100hr_hours))
        finally:
            con.close()
        self.aircraft[plane.tail_number] = plane

    def update_aircraft(self, plane: Aircraft) -> None:
        """Save changes to an aircraft that already exists (used for inspections)."""
        con = self.connect()
        try:
            with con:
                con.execute("""UPDATE aircraft
                               SET make = ?, model = ?, total_hours = ?,
                                   last_annual_date = ?, last_100hr_hours = ?
                               WHERE tail_number = ?""",
                            (plane.make, plane.model, plane.total_hours,
                             plane.last_annual_date.isoformat(),
                             plane.last_100hr_hours, plane.tail_number))
        finally:
            con.close()
        self.aircraft[plane.tail_number] = plane

    def add_flight(self, tail: str, flight_date: date, hours: float) -> None:
        """Save a flight and the aircraft's new total hours together.

        Both changes run in one transaction, so if something fails
        neither one is saved. The Aircraft object only changes after
        the database write works.
        """
        plane = self.aircraft[tail]
        new_total = round(plane.total_hours + hours, 1)
        con = self.connect()
        try:
            with con:
                con.execute("INSERT INTO flights (tail_number, flight_date, hours) "
                            "VALUES (?, ?, ?)", (tail, flight_date.isoformat(), hours))
                con.execute("UPDATE aircraft SET total_hours = ? WHERE tail_number = ?",
                            (new_total, tail))
        finally:
            con.close()
        plane.log_flight(hours)

    def flight_count(self, tail: str) -> int:
        """Number of logged flights for one aircraft."""
        con = self.connect()
        try:
            return con.execute("SELECT COUNT(*) FROM flights WHERE tail_number = ?",
                               (tail,)).fetchone()[0]
        finally:
            con.close()
