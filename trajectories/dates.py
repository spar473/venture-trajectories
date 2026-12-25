"""Date parsing, month arithmetic and plain-English formatting for day, month or year dates."""

import calendar
import re
from datetime import date

FORMS = {"day": r"\d{4}-\d{2}-\d{2}", "month": r"\d{4}-\d{2}", "year": r"\d{4}"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LONG_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
DAYS_IN_A_MONTH = 30.4375  # 365.25 / 12


def precision(text: str | None) -> str | None:
    """Return 'day', 'month' or 'year', or None when text is not a valid date."""
    for name, form in FORMS.items():
        if re.fullmatch(form, text or "", re.ASCII):
            try:
                as_day(text or "")
            except ValueError:
                return None
            return name
    return None


def as_day(text: str) -> date:
    """Turn a partial date into a day: year alone is 1 July, month alone is the 15th."""
    parts = [int(part) for part in text.split("-")]
    if len(parts) == 1:
        return date(parts[0], 7, 1)
    if len(parts) == 2:
        return date(parts[0], parts[1], 15)
    return date(parts[0], parts[1], parts[2])


def months_between(start: date, end: date) -> float:
    """Return elapsed months between two dates, rounded to one decimal place."""
    return round((end - start).days / DAYS_IN_A_MONTH, 1)


def add_months(start: date, months: int) -> date:
    """Add a whole number of calendar months, clamping to the end of shorter months."""
    index = start.month - 1 + months
    year = start.year + index // 12
    month = index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day))


def in_words(text: str | None, long: bool = False) -> str | None:
    """Format '2026-12-16' as '16 Dec 2026', keeping only the known parts."""
    if not text:
        return None
    parts = text.split("-")
    words = [parts[0]]
    if len(parts) > 1:
        words.insert(0, (LONG_MONTHS if long else MONTHS)[int(parts[1]) - 1])
    if len(parts) > 2:
        words.insert(0, str(int(parts[2])))
    return " ".join(words)
