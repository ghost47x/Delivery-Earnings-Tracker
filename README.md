# Delivery Earnings Tracker

A local-first Windows desktop application for delivery drivers to track earnings, expenses, working hours, and net profit.

Built as a computer science portfolio project inspired by real delivery work. The application uses Python, Tkinter, and SQLite; no account or cloud service is required.

![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Windows](https://img.shields.io/badge/Platform-Windows-0078D4)

## Application preview

![Delivery Earnings Tracker dashboard in demo mode with fictional data](dashboard.png)

*Dashboard running in demo mode; no personal delivery data is shown.*

## Features

- **Dashboard:** earnings, fuel and other expenses, net profit, and profit per hour.
- **Reporting:** today, this week (Monday through today), this month, and all-time summaries; comparison charts for earnings, expenses, and profit.
- **Delivery records:** create, edit, delete, search by date, filter, and export records to CSV.
- **Monthly goals:** set a recurring net-profit target and view progress and remaining earnings.
- **Local data:** SQLite persistence, one-time migration from legacy JSON, and independent database backups.
- **Demo mode:** fictional records in an in-memory database for demonstrations without exposing personal data.

All-time summary cards include all historical records through today; the all-time chart shows the latest 12 calendar months.

## Quick start

Requirements: Python 3.10 or later with Tkinter, Git, and Windows. The application itself uses only Python standard-library modules.

```powershell
git clone --branch development/v2 https://github.com/ghost47x/Delivery-Earnings-Tracker.git
cd Delivery-Earnings-Tracker
py desktop_release.py --demo
```

For normal use:

```powershell
py desktop_release.py
```

Normal mode creates or opens `deliveries.db` next to the script. Demo data is discarded at exit, except exports or backups you explicitly save.

## Architecture

| File | Responsibility |
| --- | --- |
| `desktop_release.py` | Tkinter dashboard, record editor, and SQLite persistence |
| `tracker_core.py` | UI-independent reporting, date filtering, chart aggregation, and goal calculations |
| `tests/test_tracker.py` | Automated reporting and storage regression tests |
| `build_windows.ps1` | Run tests and package the Windows executable |
| `app.py`, `app_sqlite.py`, `app_dashboard.py`, `main.py` | Earlier prototypes retained for development history |

Net profit = earnings − fuel costs − other expenses.

Profit per hour = net profit ÷ total hours worked (zero when total hours are zero).

## Testing

```powershell
py -m unittest discover -s tests -v
```

The 15-test suite covers calculations, loss and zero-hour cases, date windows, CRUD operations, validation, JSON migration, monthly goals, and SQLite backup independence. Tests use temporary databases rather than real delivery records.

## Build a Windows executable

Install the packaging tool, then run the build script:

```powershell
py -m pip install pyinstaller
powershell -NoProfile -ExecutionPolicy Bypass -File .\build_windows.ps1
```

If all tests pass and packaging succeeds, the executable is generated at `dist\DeliveryEarningsTracker.exe`.

To smoke-test the packaged app using fictional data:

```powershell
.\dist\DeliveryEarningsTracker.exe --demo
```

The executable stores normal-mode records beside itself, so keep it in a writable folder. It does not bundle any delivery databases or JSON records.

## Data privacy and backups

Personal records remain local. The repository excludes database files, legacy personal JSON, and generated executables. Do not upload personal records or backups to GitHub. To restore a backup, close the application and preserve a copy of the current database before replacing it.

## Release status

Version 2.0 is in release preparation on `development/v2`. A downloadable executable has not yet been published. See [GitHub Releases](https://github.com/ghost47x/Delivery-Earnings-Tracker/releases) for published versions.

## Author

Jonathan Molina · Computer Science and Information Engineering student

[GitHub profile](https://github.com/ghost47x)
