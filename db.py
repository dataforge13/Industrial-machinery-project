import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "industrial_guard.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    schema_path = Path(__file__).resolve().parent / "schema.sql"

    with get_connection() as conn:
        conn.executescript(schema_path.read_text(encoding="utf-8"))


def save_prediction(
    machine_id,
    machine_type,
    probability,
    risk_level,
    status,
    recommendation
):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO machines (machine_id, machine_type)
            VALUES (?, ?)
            ON CONFLICT(machine_id)
            DO UPDATE SET machine_type = excluded.machine_type
            """,
            (machine_id, machine_type)
        )

        conn.execute(
            """
            INSERT INTO prediction_history
            (machine_id, failure_probability, risk_level,
             predicted_status, recommendation)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                machine_id,
                probability,
                risk_level,
                status,
                recommendation
            )
        )


def get_dashboard_stats():
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM prediction_history"
        ).fetchone()[0]

        risks = conn.execute(
            """
            SELECT risk_level, COUNT(*) AS total
            FROM prediction_history
            GROUP BY risk_level
            """
        ).fetchall()

        statuses = conn.execute(
            """
            SELECT predicted_status, COUNT(*) AS total
            FROM prediction_history
            GROUP BY predicted_status
            """
        ).fetchall()

        machines = conn.execute(
            """
            SELECT machine_id, COUNT(*) AS total
            FROM prediction_history
            GROUP BY machine_id
            ORDER BY total DESC
            LIMIT 10
            """
        ).fetchall()

        trends = conn.execute(
            """
            SELECT DATE(created_at) AS day, COUNT(*) AS total
            FROM prediction_history
            GROUP BY DATE(created_at)
            ORDER BY day
            LIMIT 30
            """
        ).fetchall()

    return {
        "total_predictions": total,
        "risk_distribution": {
            row["risk_level"]: row["total"] for row in risks
        },
        "status_distribution": {
            row["predicted_status"]: row["total"] for row in statuses
        },
        "machine_comparison": [
            dict(row) for row in machines
        ],
        "prediction_trend": [
            dict(row) for row in trends
        ]
    }
