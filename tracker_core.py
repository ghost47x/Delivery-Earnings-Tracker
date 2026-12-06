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
    if period not in ("All dates", "Today", "This week", "This month"):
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
        if period == "Today" and entry_date != today:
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


def report_series(records, period, today=None):
    """Return (label, summary) buckets for the chosen dashboard period.

    Today/week/month use calendar days through today; all dates shows the
    most recent 12 calendar months. Future records never enter the chart.
    """
    today = today if today is not None else date.today()
    if period == "All dates":
        months = []
        current = today.replace(day=1)
        for _ in range(12):
            months.append(current)
            if current == date.min:
                break
            current = (current - timedelta(days=1)).replace(day=1)
        buckets = {m.isoformat()[:7]: [] for m in reversed(months)}
        labels = {m.isoformat()[:7]: m.strftime("%b %y") for m in months}
    else:
        starts = {"Today": today, "This week": today - timedelta(days=today.weekday()),
                  "This month": today.replace(day=1)}
        if period not in starts:
            raise ValueError("Unknown reporting period")
        start = starts[period]
        dates = [start + timedelta(days=i) for i in range((today - start).days + 1)]
        buckets = {d.isoformat(): [] for d in dates}
        labels = {d.isoformat(): d.strftime("%m/%d") for d in dates}
    for row in records:
        try:
            day = date.fromisoformat(row["date"])
        except ValueError:
            continue
        if day > today:
            continue
        key = day.isoformat()[:7] if period == "All dates" else day.isoformat()
        if key in buckets:
            buckets[key].append(row)
    return [(labels[key], summarize(rows)) for key, rows in buckets.items()]


def monthly_goal_progress(records, target, today=None):
    """Compare current calendar month's net profit with a recurring target."""
    profit = summarize(filter_records(records, period="This month", today=today))["profit"]
    percent = 100 * profit / target if target > 0 else 0
    return profit, max(0, target - profit) if target > 0 else 0, percent
