# ============================================================
# INDUSTRIAL GUARD AI
# SQLITE DATABASE
# ============================================================

import sqlite3
from pathlib import Path
from datetime import datetime


# DATABASE LOCATION

BASE_DIR = Path(__file__).resolve().parent

DATABASE_PATH = BASE_DIR / "industrial_guard.db"


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# ============================================================
# CREATE DATABASE TABLE
# ============================================================

def initialize_database():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            machine_id TEXT NOT NULL,

            failure_probability REAL NOT NULL,

            risk_level TEXT NOT NULL,

            prediction INTEGER NOT NULL,

            threshold REAL NOT NULL,

            recommendation TEXT NOT NULL,

            created_at TEXT NOT NULL

        )
    """)

    connection.commit()

    connection.close()

    print("Industrial Guard AI database initialized!")


# ============================================================
# SAVE MACHINE PREDICTION
# ============================================================

def save_prediction(machine_id, result):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO predictions (

            machine_id,
            failure_probability,
            risk_level,
            prediction,
            threshold,
            recommendation,
            created_at

        )

        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (

        machine_id,

        result["failure_probability"],

        result["risk_level"],

        result["prediction"],

        result["threshold"],

        result["recommendation"],

        datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    ))

    connection.commit()

    connection.close()


# ============================================================
# GET PREDICTION HISTORY
# ============================================================

def get_prediction_history():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM predictions
        ORDER BY id DESC
    """)

    records = cursor.fetchall()

    connection.close()

    return [dict(record) for record in records]


# ============================================================
# GET TOTAL PREDICTIONS
# ============================================================

def get_total_predictions():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*) FROM predictions
    """)

    total = cursor.fetchone()[0]

    connection.close()

    return total