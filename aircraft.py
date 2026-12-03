"""Aircraft class for AirTrack.

Holds the data for one aircraft and the methods that change it.
"""


from datetime import date


class Aircraft:
    """One aircraft in the fleet."""

    def __init__(self, tail_number: str, make: str, model: str, total_hours: float,
                 last_annual_date: date, last_100hr_hours: float):
        self.tail_number = tail_number
        self.make = make
        self.model = model
        self.total_hours = round(total_hours, 1)
        self.last_annual_date = last_annual_date
        self.last_100hr_hours = round(last_100hr_hours, 1)

    def log_flight(self, hours: float) -> None:
        """Add flight time to the total hours."""
        self.total_hours = round(self.total_hours + hours, 1)

    def record_annual(self, done_on: date) -> None:
        """Save the date of a finished annual inspection."""
        self.last_annual_date = done_on

    def next_100hr_due(self) -> float:
        """Return the total hours when the next 100-hour inspection is due."""
        return round(self.last_100hr_hours + 100, 1)

    def record_100hr(self, done_at: float) -> None:
        """Save a finished 100-hour inspection.

        The FAA lets the 100-hour limit run over by up to 10 hours to fly
        the aircraft to where the inspection can be done. That extra time
        counts against the next interval, so the next one is still due 100
        hours after the old due point (14 CFR 91.409). Any other inspection
        resets the count from the hours when it was done.
        """
        due = self.next_100hr_due()
        if due < done_at <= due + 10:
            self.last_100hr_hours = due
        else:
            self.last_100hr_hours = round(done_at, 1)

    def __repr__(self):
        return f"Aircraft({self.tail_number}, {self.make} {self.model})"
