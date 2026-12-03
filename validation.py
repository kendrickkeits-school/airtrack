"""Input checks for the AirTrack forms.

Each function returns a clean value or raises ValueError with a message
the form can show to the user.
"""

import math
from datetime import date, datetime

MAX_FLIGHT_HOURS = 24      # one flight can't be longer than a day
MAX_TOTAL_HOURS = 100000
MAX_TEXT_LENGTH = 30


def parse_hours(text: str, field_name: str, allow_zero: bool = False,
                max_value: float = MAX_TOTAL_HOURS) -> float:
    """Check an hours value and return it as a float."""
    text = text.strip()
    if text == "":
        raise ValueError(f"{field_name} is required.")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"{field_name} must be a number.")

    # float() accepts things like "inf", "nan", and "1e309", so check for them
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a real number.")
    if value < 0:
        raise ValueError(f"{field_name} can't be negative.")
    if value == 0 and not allow_zero:
        raise ValueError(f"{field_name} must be more than zero.")
    if value > max_value:
        raise ValueError(f"{field_name} can't be more than {max_value}.")
    return round(value, 1)


def parse_flight_hours(text: str) -> float:
    """Flight time has to be more than 0 and no more than 24 hours."""
    return parse_hours(text, "Flight hours", max_value=MAX_FLIGHT_HOURS)


def parse_date(text: str, field_name: str, today: date | None = None) -> date:
    """Check a date typed as YYYY-MM-DD. It can't be in the future."""
    if today is None:
        today = date.today()
    text = text.strip()
    if text == "":
        raise ValueError(f"{field_name} is required.")
    try:
        value = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"{field_name} must be a real date in YYYY-MM-DD format.")
    if value > today:
        raise ValueError(f"{field_name} can't be in the future.")
    return value


def parse_tail_number(text: str, existing_tails=()) -> str:
    """Tail numbers are 2 to 10 letters or digits, like N12345."""
    tail = text.strip().upper()
    if tail == "":
        raise ValueError("Tail number is required.")
    if len(tail) < 2 or len(tail) > 10:
        raise ValueError("Tail number must be 2 to 10 characters.")
    if not tail.isalnum():
        raise ValueError("Tail number can only use letters and numbers.")
    if tail in existing_tails:
        raise ValueError(f"{tail} is already in the fleet.")
    return tail


def parse_text(text: str, field_name: str) -> str:
    """Make and model can't be blank or longer than 30 characters."""
    text = text.strip()
    if text == "":
        raise ValueError(f"{field_name} is required.")
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"{field_name} can't be longer than {MAX_TEXT_LENGTH} characters.")
    return text
