"""Repository for Trip persistence using SQLite."""

import sqlite3
from datetime import datetime
from typing import List, Optional

from src.models import Trip, TripStatus
from src.db import get_connection, DB_PATH


class TripRepository:
    """Handles trip CRUD operations against SQLite."""

    def __init__(self, db_path: str = DB_PATH):
        self._db_path = db_path

    def save(self, trip: Trip) -> Trip:
        """Insert or update a trip."""
        conn = get_connection(self._db_path)
        conn.execute(
            """INSERT INTO trips (id, user_id, vehicle_id, reservation_id, status,
               start_time, end_time, start_lat, start_lon, end_lat, end_lon,
               distance_km, cost)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                   status=excluded.status,
                   start_time=excluded.start_time,
                   end_time=excluded.end_time,
                   start_lat=excluded.start_lat,
                   start_lon=excluded.start_lon,
                   end_lat=excluded.end_lat,
                   end_lon=excluded.end_lon,
                   distance_km=excluded.distance_km,
                   cost=excluded.cost
            """,
            (trip.id, trip.user_id, trip.vehicle_id, trip.reservation_id,
             trip.status.value, trip.start_time.isoformat(),
             trip.end_time.isoformat() if trip.end_time else None,
             trip.start_lat, trip.start_lon, trip.end_lat, trip.end_lon,
             trip.distance_km, trip.cost)
        )
        conn.commit()
        conn.close()
        return trip

    def find_by_id(self, trip_id: str) -> Optional[Trip]:
        """Find a trip by ID."""
        conn = get_connection(self._db_path)
        row = conn.execute("SELECT * FROM trips WHERE id = ?", (trip_id,)).fetchone()
        conn.close()
        if row:
            return self._row_to_trip(row)
        return None

    def find_by_user(self, user_id: str) -> List[Trip]:
        """Get all trips for a user."""
        conn = get_connection(self._db_path)
        rows = conn.execute(
            "SELECT * FROM trips WHERE user_id = ? ORDER BY start_time DESC",
            (user_id,)
        ).fetchall()
        conn.close()
        return [self._row_to_trip(r) for r in rows]

    def find_active_by_user(self, user_id: str) -> Optional[Trip]:
        """Find the active trip for a user."""
        conn = get_connection(self._db_path)
        row = conn.execute(
            "SELECT * FROM trips WHERE user_id = ? AND status = 'in_progress'",
            (user_id,)
        ).fetchone()
        conn.close()
        if row:
            return self._row_to_trip(row)
        return None

    def find_all(self) -> List[Trip]:
        """Get all trips."""
        conn = get_connection(self._db_path)
        rows = conn.execute("SELECT * FROM trips ORDER BY start_time DESC").fetchall()
        conn.close()
        return [self._row_to_trip(r) for r in rows]

    @staticmethod
    def _row_to_trip(row: sqlite3.Row) -> Trip:
        """Convert a database row to a Trip object."""
        return Trip(
            id=row["id"],
            user_id=row["user_id"],
            vehicle_id=row["vehicle_id"],
            reservation_id=row["reservation_id"],
            status=TripStatus(row["status"]),
            start_time=datetime.fromisoformat(row["start_time"]),
            end_time=datetime.fromisoformat(row["end_time"]) if row["end_time"] else None,
            start_lat=row["start_lat"],
            start_lon=row["start_lon"],
            end_lat=row["end_lat"],
            end_lon=row["end_lon"],
            distance_km=row["distance_km"],
            cost=row["cost"],
        )
