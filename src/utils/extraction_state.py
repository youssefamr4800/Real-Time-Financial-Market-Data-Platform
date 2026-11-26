
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = PROJECT_ROOT / "data" / "state"
DB_PATH = STATE_DIR / "extraction_state.db"


def get_connection():
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    with get_connection() as connection:

        table = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'extraction_state'
        """).fetchone()

        if table:
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(extraction_state)"
                ).fetchall()
            }

            # Migrate the existing two-column primary key.
            if "task_partition" not in columns:

                connection.execute("""
                    CREATE TABLE extraction_state_new (
                        endpoint TEXT NOT NULL,
                        symbol TEXT NOT NULL,
                        task_partition TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'pending',
                        attempts INTEGER NOT NULL DEFAULT 0,
                        last_attempt TEXT,
                        completed_at TEXT,
                        error_message TEXT,
                        PRIMARY KEY (
                            endpoint,
                            symbol,
                            task_partition
                        )
                    )
                """)

                connection.execute("""
                    INSERT INTO extraction_state_new (
                        endpoint,
                        symbol,
                        task_partition,
                        status,
                        attempts,
                        last_attempt,
                        completed_at,
                        error_message
                    )
                    SELECT
                        endpoint,
                        symbol,
                        '',
                        status,
                        attempts,
                        last_attempt,
                        completed_at,
                        error_message
                    FROM extraction_state
                """)

                connection.execute(
                    "DROP TABLE extraction_state"
                )

                connection.execute("""
                    ALTER TABLE extraction_state_new
                    RENAME TO extraction_state
                """)

        else:
            connection.execute("""
                CREATE TABLE extraction_state (
                    endpoint TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    task_partition TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'pending',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_attempt TEXT,
                    completed_at TEXT,
                    error_message TEXT,
                    PRIMARY KEY (
                        endpoint,
                        symbol,
                        task_partition
                    )
                )
            """)


def initialize_tasks(endpoints, symbols, task_partition=""):
    tasks = [
        (endpoint, symbol, task_partition, "pending")
        for endpoint in endpoints
        for symbol in symbols
    ]

    with get_connection() as connection:
        connection.executemany("""
            INSERT OR IGNORE INTO extraction_state (
                endpoint,
                symbol,
                task_partition,
                status
            )
            VALUES (?, ?, ?, ?)
        """, tasks)

    print(f"Registered {len(tasks):,} candidate tasks")


def get_pending_tasks(
    endpoint=None,
    limit=None,
    task_partition=None
):
    query = """
        SELECT
            endpoint,
            symbol,
            task_partition,
            status,
            attempts
        FROM extraction_state
        WHERE status = 'pending'
    """

    params = []

    if endpoint:
        query += " AND endpoint = ?"
        params.append(endpoint)

    if task_partition is not None:
        query += " AND task_partition = ?"
        params.append(task_partition)

    query += " ORDER BY endpoint, symbol"

    if limit is not None:
        if limit <= 0:
            raise ValueError("limit must be greater than zero")

        query += " LIMIT ?"
        params.append(limit)

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    return [dict(row) for row in rows]


def mark_attempt_started(
    endpoint,
    symbol,
    task_partition=""
):
    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE extraction_state
            SET
                attempts = attempts + 1,
                last_attempt = ?,
                error_message = NULL
            WHERE endpoint = ?
              AND symbol = ?
              AND task_partition = ?
              AND status = 'pending'
        """, (
            timestamp,
            endpoint,
            symbol,
            task_partition
        ))

        if cursor.rowcount == 0:
            raise ValueError(
                f"Pending task not found: "
                f"{endpoint} - {symbol} - {task_partition}"
            )


def mark_completed(
    endpoint,
    symbol,
    task_partition=""
):
    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE extraction_state
            SET
                status = 'completed',
                completed_at = ?,
                error_message = NULL
            WHERE endpoint = ?
              AND symbol = ?
              AND task_partition = ?
              AND status = 'pending'
        """, (
            timestamp,
            endpoint,
            symbol,
            task_partition
        ))

        if cursor.rowcount == 0:
            raise ValueError(
                f"Pending task not found: "
                f"{endpoint} - {symbol} - {task_partition}"
            )


def mark_failed(
    endpoint,
    symbol,
    error_message,
    task_partition=""
):
    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE extraction_state
            SET
                status = 'failed',
                error_message = ?
            WHERE endpoint = ?
              AND symbol = ?
              AND task_partition = ?
              AND status = 'pending'
        """, (
            str(error_message)[:2000],
            endpoint,
            symbol,
            task_partition
        ))

        if cursor.rowcount == 0:
            raise ValueError(
                f"Pending task not found: "
                f"{endpoint} - {symbol} - {task_partition}"
            )

    print(f"Failed: {endpoint} - {symbol}")


def reset_failed_tasks(
    endpoint=None,
    task_partition=None
):
    query = """
        UPDATE extraction_state
        SET
            status = 'pending',
            error_message = NULL
        WHERE status = 'failed'
    """

    params = []

    if endpoint:
        query += " AND endpoint = ?"
        params.append(endpoint)

    if task_partition is not None:
        query += " AND task_partition = ?"
        params.append(task_partition)

    with get_connection() as connection:
        cursor = connection.execute(query, params)

    print(f"Reset {cursor.rowcount} failed tasks to pending")


def get_extraction_progress(
    endpoint=None,
    task_partition=None
):
    query = """
        SELECT status, COUNT(*) AS total
        FROM extraction_state
    """

    conditions = []
    params = []

    if endpoint:
        conditions.append("endpoint = ?")
        params.append(endpoint)

    if task_partition is not None:
        conditions.append("task_partition = ?")
        params.append(task_partition)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " GROUP BY status"

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    progress = {
        "pending": 0,
        "completed": 0,
        "failed": 0,
    }

    for row in rows:
        progress[row["status"]] = row["total"]

    total = sum(progress.values())

    return {
        **progress,
        "total": total,
        "completion_percentage": (
            round(progress["completed"] / total * 100, 2)
            if total else 0
        ),
    }


if __name__ == "__main__":
    initialize_database()
    print("Extraction state database is ready.")
