"""Database module - SQLite persistence layer."""

import sqlite3
import os
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sevms.db")


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Get a database connection with row factory enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DB_PATH):
    """Initialize the database schema."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id TEXT PRIMARY KEY,
            license_plate TEXT NOT NULL UNIQUE,
            model TEXT NOT NULL,
            battery_level REAL NOT NULL DEFAULT 100.0,
            latitude REAL NOT NULL DEFAULT 0.0,
            longitude REAL NOT NULL DEFAULT 0.0,
            status TEXT NOT NULL DEFAULT 'available',
            range_km REAL NOT NULL DEFAULT 0.0,
            last_updated TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL DEFAULT '',
            role TEXT NOT NULL DEFAULT 'regular',
            created_at TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS reservations (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            vehicle_id TEXT NOT NULL REFERENCES vehicles(id),
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            expires_at TEXT,
            cancelled_at TEXT
        );

        CREATE TABLE IF NOT EXISTS trips (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            vehicle_id TEXT NOT NULL REFERENCES vehicles(id),
            reservation_id TEXT NOT NULL REFERENCES reservations(id),
            status TEXT NOT NULL DEFAULT 'in_progress',
            start_time TEXT NOT NULL,
            end_time TEXT,
            start_lat REAL NOT NULL DEFAULT 0.0,
            start_lon REAL NOT NULL DEFAULT 0.0,
            end_lat REAL,
            end_lon REAL,
            distance_km REAL NOT NULL DEFAULT 0.0,
            cost REAL NOT NULL DEFAULT 0.0
        );

        CREATE INDEX IF NOT EXISTS idx_reservations_user ON reservations(user_id);
        CREATE INDEX IF NOT EXISTS idx_reservations_status ON reservations(status);
        CREATE INDEX IF NOT EXISTS idx_trips_user ON trips(user_id);
        CREATE INDEX IF NOT EXISTS idx_vehicles_status ON vehicles(status);
    """)

    conn.commit()
    conn.close()
    print(f"[Database] Initialized at {db_path}")
