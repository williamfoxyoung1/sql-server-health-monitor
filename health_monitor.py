import time
import logging
import pyodbc

SERVER = 'localhost'
DATABASE = 'LibraryDB'
CHECK_INTERVAL = 30
MAX_BACKUP_HOURS = 24
MIN_FREE_PERCENT = 15

logging.basicConfig(filename='health.log', level=logging.INFO,
                    format='%(asctime)s | %(levelname)s | %(message)s')


def check_health():
    warnings = []
    connection = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        f'SERVER={SERVER};DATABASE=master;'
        'Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;',
        timeout=5, autocommit=True)
    connection.timeout = 10
    try:
        cursor = connection.cursor()
        def report(label, value, warning=False):
            message = f'{label}: {value}'
            print(f'[{"WARN" if warning else "OK"}] {message}')
            if warning:
                warnings.append(message)
            logging.log(logging.WARNING if warning else logging.INFO, message)

        def query(label, sql, params, handler):
            try:
                cursor.execute(sql, *params)
                handler(cursor.fetchall())
            except pyodbc.Error as error:
                report(label, f'Unavailable ({error})', True)

        report('Server connectivity', 'Connected')
        def database(rows):
            state = rows[0][0] if rows else 'NOT FOUND OR NOT VISIBLE'
            report('Database status', state, state != 'ONLINE')
        query('Database status', 'SELECT state_desc FROM sys.databases WHERE name = ?', (DATABASE,), database)

        def size(rows):
            value = rows[0][0]
            report('Database size', f'{value:.2f} MB' if value is not None else 'Unknown', value is None)
        query('Database size', 'SELECT SUM(CAST(size AS bigint))*8.0/1024 FROM sys.master_files WHERE database_id = DB_ID(?)', (DATABASE,), size)

        def volumes(rows):
            if not rows:
                report('Disk space', 'No volume information', True)
            for mount, free in rows:
                report(f'Disk space ({mount})', f'{free:.1f}% free' if free is not None else 'Unknown', free is None or free < MIN_FREE_PERCENT)
        query('Disk space', '''SELECT DISTINCT v.volume_mount_point,
            100.0*v.available_bytes/NULLIF(v.total_bytes,0)
            FROM sys.master_files AS f
            CROSS APPLY sys.dm_os_volume_stats(f.database_id,f.file_id) AS v
            WHERE f.database_id = DB_ID(?)''', (DATABASE,), volumes)

        def backup(rows):
            age = rows[0][0]
            report('Last full backup', 'No backup history' if age is None else f'{age:.1f} hours ago', age is None or age > MAX_BACKUP_HOURS or age < 0)
        query('Last full backup', '''SELECT DATEDIFF_BIG(second, MAX(backup_finish_date), GETDATE())/3600.0
            FROM msdb.dbo.backupset WHERE database_name = ? AND type = 'D' ''', (DATABASE,), backup)

        query('User sessions', 'SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE is_user_process = 1 AND session_id <> @@SPID', (), lambda rows: report('User sessions (server-wide)', rows[0][0]))
        query('Blocked requests', 'SELECT COUNT(*) FROM sys.dm_exec_requests WHERE blocking_session_id <> 0', (), lambda rows: report('Blocked requests (server-wide)', rows[0][0], rows[0][0] > 0))
        print('Health status:', 'WARNING' if warnings else 'HEALTHY')
    finally:
        connection.close()


def main():
    print('SQL SERVER HEALTH MONITOR')
    print(f'Server: {SERVER} | Database: {DATABASE}')
    print('Press Ctrl+C to stop.')
    try:
        while True:
            print('\n' + time.strftime('%Y-%m-%d %H:%M:%S'))
            try:
                check_health()
            except pyodbc.Error as error:
                print(f'[ERROR] SQL Server connection/check failed: {error}')
                logging.error('SQL Server connection/check failed: %s', error)
            print(f'Next health check in {CHECK_INTERVAL} seconds...')
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        print('\nMonitoring stopped.')


if __name__ == '__main__':
    main()
