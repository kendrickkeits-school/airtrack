"""Inspection checkers for AirTrack.

InspectionChecker is the abstract base class. AnnualChecker and
HundredHourChecker each work out how much time is left before an
inspection is due.
"""

import calendar
from abc import ABC, abstractmethod
from datetime import date
from enum import Enum

from aircraft import Aircraft


class Status(Enum):
    """Row colors. A higher value means more urgent."""
    GREEN = 1
    YELLOW = 2
    RED = 3


class InspectionChecker(ABC):
    """Base class for every inspection checker."""

    warn_limit = 0

    @abstractmethod
    def remaining(self, aircraft: Aircraft, today: date | None = None) -> float:
        """Return how much time is left before the inspection is due."""

    def status(self, aircraft: Aircraft, today: date | None = None) -> Status:
        """Turn the time left into a GREEN, YELLOW, or RED status."""
        left = self.remaining(aircraft, today)
        if left <= 0:
            return Status.RED
        if left <= self.warn_limit:
            return Status.YELLOW
        return Status.GREEN


class AnnualChecker(InspectionChecker):
    """Checks the annual inspection. Works in days."""

    warn_limit = 30

    def due_date(self, aircraft: Aircraft) -> date:
        """The annual is due on the last day of the 12th calendar month
        after the last one."""
        last = aircraft.last_annual_date
        year = last.year + 1
        month = last.month
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, last_day)

    def remaining(self, aircraft: Aircraft, today: date | None = None) -> int:
        if today is None:
            today = date.today()
        return (self.due_date(aircraft) - today).days


class HundredHourChecker(InspectionChecker):
    """Checks the 100-hour inspection. Works in flight hours."""

    warn_limit = 10

    def remaining(self, aircraft: Aircraft, today: date | None = None) -> float:
        # today is not used here. It is only in the signature so both
        # checkers can be called the same way.
        return round(aircraft.next_100hr_due() - aircraft.total_hours, 1)
