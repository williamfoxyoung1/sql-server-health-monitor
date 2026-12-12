# SQL Server Health Monitor

A Python-based, read-only SQL Server monitoring tool that checks database availability, storage, backup age, sessions and blocking every 30 seconds.

![Illustrative health monitor output](images/health-monitor-demo.png)

## Prerequisites

- [SQL Server Developer Edition](https://www.microsoft.com/en-us/sql-server/sql-server-downloads)
- [SQL Server Management Studio](https://learn.microsoft.com/en-us/ssms/install/install)
- [Python](https://www.python.org/downloads/)
- [Microsoft ODBC Driver 18](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)

```powershell
python -m pip install -r requirements.txt
```

## How to use

1. Execute `setup.sql` in SSMS to create LibraryDB (skip if it already exists).
2. Edit `SERVER` in `health_monitor.py` to match your instance, e.g. `r"localhost\SQLEXPRESS"`.
3. Run:

```powershell
python health_monitor.py
```

Uses Windows authentication. For the local lab, an existing administrator account can run all checks; for least-privilege deployment, arrange appropriate database metadata, backup history and server DMV read permissions with a DBA. Missing permissions may cause unavailable or incomplete results. TrustServerCertificate is enabled for this local lab only.

## Example output

```text
[OK] Server connectivity: Connected
[OK] Database status: ONLINE
[OK] Database size: 16.00 MB
[OK] Disk space (C:\): 68.4% free
[WARN] Last full backup: 28.0 hours ago
[OK] User sessions (server-wide): 3
[OK] Blocked requests (server-wide): 0
Health status: WARNING
Next health check in 30 seconds...
```

Results are logged to `health.log`. Press Ctrl+C to stop.

## Test the monitor

- Change `MAX_BACKUP_HOURS` to a small value to test backup-age alerts, then restore the original setting.
- Run a full backup using your backup project and verify the age updates.
- Change `DATABASE` to a nonexistent test name to test missing database warnings, then change it back.
- Change `MIN_FREE_PERCENT` to 100 to test disk alerts, then reset it to 15.

## Limitations

This is a polling-based learning lab, not a production monitoring system. Database size includes allocated data and log files; free disk space measures database file volumes. Backup history does not prove recoverability. Session and blocking counts are server-wide and depend on permissions. No automatic corrective action is taken. Example output is illustrative, not a live screenshot.
