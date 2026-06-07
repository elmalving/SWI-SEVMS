"""Repository for Reservation persistence using SQLite."""

import sqlite3
from datetime import datetime
from typing import List, Optional

from src.models import Reservation, ReservationStatus
from src.db import get_connection, DB_PATH


class ReservationRepository:
    """Handles reservation CRUD operations against SQLite."""

    def __init__(self, db_path: str = DB_PATH):
        self._db_path = db_path

    def save(self, reservation: Reservation) -> Reservation:
        """Insert or update a reservation."""
        conn = get_connection(self._db_path)
        conn.execute(
            """INSERT INTO reservations (id, user_id, vehicle_id, status,
               created_at, expires_at, cancelled_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                   status=excluded.status,
                   expires_at=excluded.expires_at,
                   cancelled_at=excluded.cancelled_at
            """,
            (reservation.id, reservation.user_id, reservation.vehicle_id,
             reservation.status.value, reservation.created_at.isoformat(),
             reservation.expires_at.isoformat() if reservation.expires_at else None,
             reservation.cancelled_at.isoformat() if reservation.cancelled_at else None)
        )
        conn.commit()
        conn.close()
        return reservation

    def find_by_id(self, reservation_id: str) -> Optional[Reservation]:
        """Find a reservation by ID."""
        conn = get_connection(self._db_path)
        row = conn.execute(
            "SELECT * FROM reservations WHERE id = ?", (reservation_id,)
        ).fetchone()
        conn.close()
        if row:
            return self._row_to_reservation(row)
        return None

    def find_active_by_user(self, user_id: str) -> Optional[Reservation]:
        """Find the active reservation for a user."""
        conn = get_connection(self._db_path)
        row = conn.execute(
            "SELECT * FROM reservations WHERE user_id = ? AND status = 'active'",
            (user_id,)
        ).fetchone()
        conn.close()
        if row:
            return self._row_to_reservation(row)
        return None

    def find_by_user(self, user_id: str) -> List[Reservation]:
        """Get all reservations for a user."""
        conn = get_connection(self._db_path)
        rows = conn.execute(
            "SELECT * FROM reservations WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        ).fetchall()
        conn.close()
        return [self._row_to_reservation(r) for r in rows]

    def find_expired(self) -> List[Reservation]:
        """Find all active reservations that have passed their expiry time."""
        now = datetime.now().isoformat()
        conn = get_connection(self._db_path)
        rows = conn.execute(
            "SELECT * FROM reservations WHERE status = 'active' AND expires_at < ?",
            (now,)
        ).fetchall()
        conn.close()
        return [self._row_to_reservation(r) for r in rows]

    def find_all(self) -> List[Reservation]:
        """Get all reservations."""
        conn = get_connection(self._db_path)
        rows = conn.execute(
            "SELECT * FROM reservations ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return [self._row_to_reservation(r) for r in rows]

    @staticmethod
    def _row_to_reservation(row: sqlite3.Row) -> Reservation:
        """Convert a database row to a Reservation object."""
        return Reservation(
            id=row["id"],
            user_id=row["user_id"],
            vehicle_id=row["vehicle_id"],
            status=ReservationStatus(row["status"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            expires_at=datetime.fromisoformat(row["expires_at"]) if row["expires_at"] else None,
            cancelled_at=datetime.fromisoformat(row["cancelled_at"]) if row["cancelled_at"] else None,
        )
