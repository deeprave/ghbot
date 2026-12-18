"""Parse the supported user-facing activity cutoff expressions."""

import calendar
import re
from datetime import UTC, datetime, timedelta, tzinfo

_ROLLING = re.compile(r"([1-9][0-9]*)\s+(days?|weeks?|months?|years?)")
_ISO = re.compile(
    r"(?:\d{4}-\d{2}-\d{2}(?:[Tt ]\d{2}.*)?|\d{8}(?:[Tt ]\d{2}.*)?|"
    r"\d{4}-?w\d{2}(?:-?\d)?(?:[Tt ]\d{2}.*)?)"
)
_CALENDAR = re.compile(r"(this|last) (week|month|year)")
_TO_DATE = re.compile(r"(week|month|year) to date")


def _subtract_months(value: datetime, months: int) -> datetime:
    index = value.year * 12 + value.month - 1 - months
    year, month = divmod(index, 12)
    month += 1
    if not 1 <= year <= 9999:
        raise ValueError("date is outside the supported range")
    return value.replace(
        year=year, month=month, day=min(value.day, calendar.monthrange(year, month)[1])
    )


def parse_since(
    value: str, *, now: datetime | None = None, timezone: tzinfo | None = None
) -> datetime:
    """Return a UTC cutoff using the system timezone for local calendar values."""
    text = " ".join(value.strip().lower().split())
    current = now if now is not None else datetime.now(UTC)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("reference time must have a timezone")
    try:
        local = current.astimezone(timezone).replace(tzinfo=None)
        if match := _ROLLING.fullmatch(text):
            amount = int(match[1])
            unit = match[2].rstrip("s")
            if unit in ("day", "week"):
                return current.astimezone(UTC) - timedelta(**{f"{unit}s": amount})
            result = _subtract_months(local, amount * (12 if unit == "year" else 1))
        else:
            if match := _TO_DATE.fullmatch(text):
                text = f"this {match[1]}"
            if match := _CALENDAR.fullmatch(text):
                which, unit = match.groups()
                result = local.replace(hour=0, minute=0, second=0, microsecond=0)
                if unit == "week":
                    result -= timedelta(
                        days=result.weekday() + (7 if which == "last" else 0)
                    )
                elif unit == "month":
                    result = result.replace(day=1)
                    if which == "last":
                        result = _subtract_months(result, 1)
                else:
                    result = result.replace(month=1, day=1)
                    if which == "last":
                        result = _subtract_months(result, 12)
            elif _ISO.fullmatch(text):
                result = datetime.fromisoformat(text.upper())
            else:
                raise ValueError("unsupported expression")
        if result.tzinfo is None and timezone is not None:
            result = result.replace(tzinfo=timezone)
        return result.astimezone(UTC)
    except (ValueError, OverflowError, OSError) as error:
        raise ValueError(
            "--since must be an ISO-8601 date or timestamp or a supported past-period expression"
        ) from error
