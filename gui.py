"""AirTrackGUI: the main window and the three forms.

The GUI only talks to DatabaseManager and the checkers. It never runs SQL
or does inspection math itself.
"""

import copy
import logging
import os
import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from aircraft import Aircraft
from checkers import AnnualChecker, HundredHourChecker, Status
from database import DatabaseManager
from validation import (parse_date, parse_flight_hours, parse_hours,
                        parse_tail_number, parse_text)

ROW_COLORS = {
    "GREEN": "#c8f7c5",
    "YELLOW": "#fff3b0",
    "RED": "#f8c4c4",
}


class FormWindow(tk.Toplevel):
    """A small pop-up form with labeled boxes and Save / Cancel buttons.

    fields is a list of (key, label, default, options). If options is a
    list, the field becomes a drop-down instead of a text box.
    """

    def __init__(self, parent, title, fields, on_save):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.on_save = on_save
        self.entries = {}

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        for row, (key, label, default, options) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=3)
            if options is None:
                box = ttk.Entry(frame, width=28)
                box.insert(0, default)
            else:
                box = ttk.Combobox(frame, values=options, state="readonly", width=26)
                if default in options:
                    box.set(default)
            box.grid(row=row, column=1, pady=3, padx=(8, 0))
            self.entries[key] = box

        # validation messages show up here in red
        self.error_label = ttk.Label(frame, text="", foreground="red", wraplength=320)
        self.error_label.grid(row=len(fields), column=0, columnspan=2, pady=(6, 0))

        buttons = ttk.Frame(frame)
        buttons.grid(row=len(fields) + 1, column=0, columnspan=2, pady=(10, 0))
        self.save_button = ttk.Button(buttons, text="Save", command=self.save)
        self.save_button.pack(side="left", padx=4)
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=4)

        # keep the form on top of the main window until it closes
        self.transient(parent)
        self.grab_set()

    def values(self):
        return {key: box.get() for key, box in self.entries.items()}

    def save(self):
        # turn Save off so a double click can't save the same thing twice
        self.save_button.config(state="disabled")
        try:
            self.on_save(self.values())
        except ValueError as err:
            # bad input: show the message and keep the form open
            self.error_label.config(text=str(err))
            self.save_button.config(state="normal")
            return
        except sqlite3.Error as err:
            # database problem: keep the form open so nothing typed is lost
            logging.error("Database write failed: %s", err)
            messagebox.showerror("Database Error",
                                 f"AirTrack could not save to the database.\n\n{err}\n\n"
                                 "Your entry was not saved. Close any other program "
                                 "using airtrack.db and try again.", parent=self)
            self.save_button.config(state="normal")
            return
        self.destroy()


class AirTrackGUI(tk.Tk):
    """Main AirTrack window."""

    def __init__(self, db=None):
        super().__init__()
        self.title("AirTrack - Inspection Tracker")
        self.geometry("820x420")
        self.minsize(700, 300)

        self.db = db if db is not None else DatabaseManager()
        self.hundred_checker = HundredHourChecker()
        self.annual_checker = AnnualChecker()
        self.checkers = [self.hundred_checker, self.annual_checker]
        self.read_only = False

        self.build_widgets()
        self.load_fleet()

    # ---------- layout ----------

    def build_widgets(self):
        style = ttk.Style(self)
        style.theme_use("clam")   # this theme shows row colors on every OS

        # yellow banner that only appears in read-only mode
        self.banner = tk.Label(self, text="", bg="#ffd966", anchor="w", padx=8)

        columns = ("tail", "aircraft", "total", "hours_left", "days_left", "status")
        headings = ("Tail Number", "Make and Model", "Total Hours",
                    "Hours to 100-Hour", "Days to Annual", "Status")
        widths = (100, 190, 100, 140, 120, 80)

        table_frame = ttk.Frame(self, padding=(10, 10, 10, 0))
        table_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                 selectmode="browse")
        for col, text, width in zip(columns, headings, widths):
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="center")
        for name, color in ROW_COLORS.items():
            self.tree.tag_configure(name, background=color)

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        button_frame = ttk.Frame(self, padding=10)
        button_frame.pack(fill="x")
        self.add_button = ttk.Button(button_frame, text="Add Aircraft",
                                     command=lambda: self.open_form("add"))
        self.flight_button = ttk.Button(button_frame, text="Log Flight",
                                        command=lambda: self.open_form("flight"))
        self.inspect_button = ttk.Button(button_frame, text="Record Inspection",
                                         command=lambda: self.open_form("inspection"))
        self.add_button.pack(side="left", padx=4)
        self.flight_button.pack(side="left", padx=4)
        self.inspect_button.pack(side="left", padx=4)
        ttk.Button(button_frame, text="Exit", command=self.destroy).pack(side="right", padx=4)
        self.edit_buttons = [self.add_button, self.flight_button, self.inspect_button]

        # confirmation messages show up in this bar at the bottom
        self.status_bar = ttk.Label(self, text="", anchor="w", padding=(10, 0, 10, 6))
        self.status_bar.pack(fill="x")

    # ---------- start-up ----------

    def load_fleet(self):
        """Load the database at start-up and handle any problems."""
        new_file = not os.path.exists(self.db.db_path)
        try:
            self.db.load_all()
        except sqlite3.OperationalError as err:
            # usually a locked file, so don't touch it
            logging.error("Could not open database: %s", err)
            messagebox.showerror("Database Error",
                                 f"AirTrack could not open the database.\n\n{err}")
            self.set_read_only("The database could not be opened.")
            return
        except sqlite3.DatabaseError as err:
            # the file exists but is not a working database
            logging.error("Database looks corrupted: %s", err)
            self.handle_corrupt_database(err)
            return

        self.refresh_table()

        # only back up a database that loaded, so the backup is always good
        try:
            self.db.make_backup()
        except sqlite3.Error as err:
            logging.warning("Backup failed: %s", err)

        if new_file:
            messagebox.showinfo("New Fleet",
                                "No database was found, so AirTrack started a new fleet.")
        if self.db.bad_rows:
            messagebox.showwarning("Some Records Skipped",
                                   "These aircraft had bad data and were skipped:\n"
                                   + ", ".join(self.db.bad_rows)
                                   + "\n\nDetails are in airtrack.log.")

    def handle_corrupt_database(self, err):
        if os.path.exists(self.db.backup_path):
            restore = messagebox.askyesno(
                "Database Problem",
                f"AirTrack could not read the database.\n\n{err}\n\n"
                "Do you want to restore the backup copy from the last start-up?")
            if restore:
                try:
                    self.db.restore_backup()
                    self.db.load_all()
                    self.refresh_table()
                    self.show_message("Restored the database from the backup copy.")
                    return
                except (sqlite3.Error, OSError) as err2:
                    logging.error("Restore failed: %s", err2)
                    messagebox.showerror("Restore Failed", f"The restore did not work.\n\n{err2}")
        else:
            messagebox.showerror("Database Problem",
                                 f"AirTrack could not read the database and no backup "
                                 f"was found.\n\n{err}")
        self.set_read_only("The database file is damaged.")

    def set_read_only(self, reason):
        """Turn off the Save features but keep the window working."""
        self.read_only = True
        for button in self.edit_buttons:
            button.config(state="disabled")
        self.banner.config(text=f"Read-only mode. {reason} Changes can't be saved.")
        self.banner.pack(fill="x", before=self.tree.master)
        self.refresh_table()

    # ---------- table ----------

    def row_status(self, plane):
        """The row takes the worse color of the two inspections."""
        statuses = [checker.status(plane) for checker in self.checkers]
        return max(statuses, key=lambda s: s.value)

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for tail in sorted(self.db.aircraft):
            plane = self.db.aircraft[tail]
            hours_left = self.hundred_checker.remaining(plane)
            days_left = self.annual_checker.remaining(plane)
            status = self.row_status(plane)

            if hours_left < 0:
                hours_text = f"{-hours_left:.1f} overdue"
            else:
                hours_text = f"{hours_left:.1f}"
            if days_left < 0:
                days_text = f"{-days_left} overdue"
            else:
                days_text = str(days_left)

            self.tree.insert("", "end", iid=tail, tags=(status.name,),
                             values=(tail, f"{plane.make} {plane.model}",
                                     f"{plane.total_hours:.1f}", hours_text,
                                     days_text, status.name))

    def selected_tail(self):
        selection = self.tree.selection()
        return selection[0] if selection else ""

    def show_message(self, text):
        self.status_bar.config(text=text)

    # ---------- forms ----------

    def open_form(self, kind):
        """Open one of the three forms. kind is "add", "flight", or "inspection"."""
        if self.read_only:
            return
        if kind == "add":
            self.open_add_aircraft()
        elif kind == "flight":
            self.open_log_flight()
        elif kind == "inspection":
            self.open_record_inspection()

    # ---------- Add Aircraft ----------

    def open_add_aircraft(self):
        fields = [
            ("tail", "Tail number", "", None),
            ("make", "Make", "", None),
            ("model", "Model", "", None),
            ("total", "Total hours", "", None),
            ("annual", "Last annual (YYYY-MM-DD)", "", None),
            ("last100", "Hours at last 100-hour", "", None),
        ]
        FormWindow(self, "Add Aircraft", fields, self.save_new_aircraft)

    def save_new_aircraft(self, values):
        tail = parse_tail_number(values["tail"], self.db.aircraft)
        make = parse_text(values["make"], "Make")
        model = parse_text(values["model"], "Model")
        total = parse_hours(values["total"], "Total hours", allow_zero=True)
        annual = parse_date(values["annual"], "Last annual date")
        last100 = parse_hours(values["last100"], "Hours at last 100-hour", allow_zero=True)
        if last100 > total:
            raise ValueError("Hours at the last 100-hour can't be more than total hours.")

        self.db.save_aircraft(Aircraft(tail, make, model, total, annual, last100))
        self.refresh_table()
        self.show_message(f"Added {tail}.")

    # ---------- Log Flight ----------

    def open_log_flight(self):
        if not self.db.aircraft:
            messagebox.showinfo("No Aircraft", "Add an aircraft first.")
            return
        fields = [
            ("tail", "Tail number", self.selected_tail(), sorted(self.db.aircraft)),
            ("date", "Flight date (YYYY-MM-DD)", date.today().isoformat(), None),
            ("hours", "Flight hours", "", None),
        ]
        FormWindow(self, "Log Flight", fields, self.save_flight)

    def save_flight(self, values):
        tail = values["tail"]
        if tail not in self.db.aircraft:
            raise ValueError("Pick an aircraft.")
        flight_date = parse_date(values["date"], "Flight date")
        hours = parse_flight_hours(values["hours"])

        self.db.add_flight(tail, flight_date, hours)
        self.refresh_table()
        self.show_message(f"Logged {hours:.1f} hours for {tail}.")

    # ---------- Record Inspection ----------

    def open_record_inspection(self):
        if not self.db.aircraft:
            messagebox.showinfo("No Aircraft", "Add an aircraft first.")
            return
        tail = self.selected_tail()
        hours_default = ""
        if tail in self.db.aircraft:
            hours_default = f"{self.db.aircraft[tail].total_hours:.1f}"
        fields = [
            ("tail", "Tail number", tail, sorted(self.db.aircraft)),
            ("kind", "Inspection type", "Annual", ["Annual", "100-hour"]),
            ("date", "Date done, for annual (YYYY-MM-DD)", date.today().isoformat(), None),
            ("hours", "Total hours when done, for 100-hour", hours_default, None),
        ]
        FormWindow(self, "Record Inspection", fields, self.save_inspection)

    def save_inspection(self, values):
        tail = values["tail"]
        if tail not in self.db.aircraft:
            raise ValueError("Pick an aircraft.")
        plane = self.db.aircraft[tail]

        # change a copy first, so the real object only changes if the save works
        updated = copy.copy(plane)
        if values["kind"] == "Annual":
            done_on = parse_date(values["date"], "Date done")
            if done_on < plane.last_annual_date:
                raise ValueError("That date is before the last annual on file.")
            updated.record_annual(done_on)
            message = f"Recorded annual for {tail}."
        elif values["kind"] == "100-hour":
            done_at = parse_hours(values["hours"], "Total hours when done", allow_zero=True)
            if done_at < plane.last_100hr_hours:
                raise ValueError("That is less than the hours at the last 100-hour.")
            if done_at > plane.total_hours:
                raise ValueError("That is more than the aircraft's total hours.")
            updated.record_100hr(done_at)
            message = (f"Recorded 100-hour for {tail}. Next due at "
                       f"{updated.next_100hr_due():.1f} hours.")
        else:
            raise ValueError("Pick an inspection type.")

        self.db.update_aircraft(updated)
        self.refresh_table()
        self.show_message(message)

    # ---------- unexpected errors ----------

    def report_callback_exception(self, exc_type, exc_value, exc_tb):
        """Tkinter calls this when a button handler crashes. Log it and keep
        the window open instead of closing."""
        logging.error("Unexpected error", exc_info=(exc_type, exc_value, exc_tb))
        messagebox.showerror("Unexpected Error",
                             f"Something went wrong.\n\n{exc_value}\n\n"
                             "Details were saved to airtrack.log.")
