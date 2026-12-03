# AirTrack

AirTrack tracks the annual and 100-hour inspections for a small flight school or charter fleet. It shows every aircraft in a table with the hours left until its next 100-hour inspection and the days left until its next annual, and colors each row green, yellow, or red.

CSC480 Computer Science Capstone, Colorado State University Global. Kendrick Keits.

## Requirements

- Python 3.10 or newer
- Tkinter, which comes with the Python installer from python.org (on Linux, install the `python3-tk` package)

No other packages are needed. AirTrack only uses the Python standard library.

## How to Run

```
python main.py
```

The first time it runs, AirTrack creates `airtrack.db` in the same folder and starts a new fleet.

## How to Use

1. Click **Add Aircraft** and enter the tail number, make, model, total hours, last annual date, and the total hours at the last 100-hour inspection.
2. Click a row, then **Log Flight** to add flight time.
3. Click **Record Inspection** when a mechanic finishes an annual or 100-hour inspection.

Dates use the format YYYY-MM-DD, for example 2026-12-01.

## Color Rules

| Color | 100-hour inspection | Annual inspection |
|-------|---------------------|-------------------|
| Green | More than 10 hours left | More than 30 days left |
| Yellow | 10 hours or less | 30 days or less |
| Red | Due or overdue | Due or overdue |

The row shows the worse of the two colors. The annual is due on the last day of the 12th calendar month after the last one. If a 100-hour inspection is done up to 10 hours late, the next one is still due 100 hours after the old due point, so the extra time counts against the next interval (14 CFR 91.409). Any other inspection resets the count from the hours when it was done.

## Running the Tests

```
python -m unittest
```

The tests cover the inspection math, the color boundaries, input checks, the database, and the performance targets from the test plan.

## Files

| File | What it does |
|------|--------------|
| `main.py` | Starts the program and sets up the log file |
| `aircraft.py` | `Aircraft` class |
| `checkers.py` | `InspectionChecker`, `AnnualChecker`, `HundredHourChecker`, and `Status` |
| `database.py` | `DatabaseManager`, the only file that runs SQL |
| `gui.py` | `AirTrackGUI` main window and the three forms |
| `validation.py` | Input checks for the forms |
| `tests/` | Unit, integration, and performance tests |

## Error Handling

- Bad input shows a message on the form and nothing is saved.
- Each save runs in one transaction, so a flight and the new total hours save together or not at all.
- AirTrack copies the database to `airtrack_backup.db` each time it starts.
- If the database is damaged, AirTrack offers to restore the backup. The damaged file is kept as `airtrack.db.damaged`.
- If the database can't be opened, AirTrack opens in read-only mode.
- Unexpected errors are written to `airtrack.log` and the window stays open.

## Known Limits

- AirTrack uses the computer's clock to count days. If the clock is wrong, the annual days and colors will be wrong too. A clock set a year ahead would make every annual look overdue.
- AirTrack is for one user on one computer. Two copies open at the same time can lock the database.
- AirTrack is a tracking aid. The aircraft logbooks are still the official record.

## Version

v1.0.0
