"""Pure delivery-report calculations, independent of the desktop UI."""

from datetime import date, timedelta


def summarize(records):
    """Return earnings, combined expenses, profit and profit per hour."""
    earnings = expenses = hours = 0
    for record in records:
        earnings += record["earnings"]
        expenses += record["fuel"] + record["expenses"]
        hours += record["hours"]
    profit = earnings - expenses
    return {
        "earnings": earnings,
        "expenses": expenses,
        "profit": profit,
        "hourly": profit / hours if hours else 0,
    }


def daily_earnings(records, today=None, days=7):
    """Return date-keyed earnings totals for a rolling window ending today."""
    if days < 1:
        raise ValueError("days must be positive")
    today = today if today is not None else date.today()
    totals = {
        (today - timedelta(days=offset)).isoformat(): 0.0
        for offset in range(days - 1, -1, -1)
    }
    for record in records:
        if record["date"] in totals:
            totals[record["date"]] += record["earnings"]
    return totals


def filter_records(records, query="", period="All dates", today=None):
    """Filter and sort records without depending on Tkinter or system time."""
    if period not in ("All dates", "This week", "This month"):
        raise ValueError("Unknown reporting period")
    today = today if today is not None else date.today()
    start_week = today - timedelta(days=today.weekday())
    query = query.strip().lower()
    selected = []
    for record in records:
        if query and query not in record["date"].lower():
            continue
        try:
            entry_date = date.fromisoformat(record["date"])
        except ValueError:
            continue
        if period == "This week" and not start_week <= entry_date <= today:
            continue
        if period == "This month" and not (
            entry_date.replace(day=1) == today.replace(day=1)
            and entry_date <= today
        ):
            continue
        selected.append(record)
    return sorted(selected, key=lambda r: (r["date"], r["id"]), reverse=True)
