"""Repository for Vehicle persistence using SQLite."""

import sqlite3
from datetime import datetime
from typing import List, Optional

from src.models import Vehicle, VehicleStatus
from src.db import get_connection, DB_PATH


class VehicleRepository:
    """Handles vehicle CRUD operations against SQLite."""

    def __init__(self, db_path: str = DB_PATH):
        self._db_path = db_path

    def save(self, vehicle: Vehicle) -> Vehicle:
        """Insert or update a vehicle."""
        conn = get_connection(self._db_path)
        conn.execute(
            """INSERT INTO vehicles (id, license_plate, model, battery_level,
               latitude, longitude, status, range_km, last_updated)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                   license_plate=excluded.license_plate,
                   model=excluded.model,
                   battery_level=excluded.battery_level,
                   latitude=excluded.latitude,
                   longitude=excluded.longitude,
                   status=excluded.status,
                   range_km=excluded.range_km,
                   last_updated=excluded.last_updated
            """,
            (vehicle.id, vehicle.license_plate, vehicle.model, vehicle.battery_level,
             vehicle.latitude, vehicle.longitude, vehicle.status.value,
             vehicle.range_km, vehicle.last_updated.isoformat())
        )
        conn.commit()
        conn.close()
        return vehicle

    def find_by_id(self, vehicle_id: str) -> Optional[Vehicle]:
        """Find a vehicle by ID."""
        conn = get_connection(self._db_path)
        row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        conn.close()
        if row:
            return self._row_to_vehicle(row)
        return None

    def find_all(self) -> List[Vehicle]:
        """Get all vehicles."""
        conn = get_connection(self._db_path)
        rows = conn.execute("SELECT * FROM vehicles").fetchall()
        conn.close()
        return [self._row_to_vehicle(r) for r in rows]

    def find_available(self) -> List[Vehicle]:
        """Get all available vehicles with sufficient battery."""
        conn = get_connection(self._db_path)
        rows = conn.execute(
            "SELECT * FROM vehicles WHERE status = 'available' AND battery_level >= 20.0"
        ).fetchall()
        conn.close()
        return [self._row_to_vehicle(r) for r in rows]

    def find_by_status(self, status: VehicleStatus) -> List[Vehicle]:
        """Get vehicles by status."""
        conn = get_connection(self._db_path)
        rows = conn.execute(
            "SELECT * FROM vehicles WHERE status = ?", (status.value,)
        ).fetchall()
        conn.close()
        return [self._row_to_vehicle(r) for r in rows]

    def delete(self, vehicle_id: str) -> bool:
        """Delete a vehicle by ID."""
        conn = get_connection(self._db_path)
        cursor = conn.execute("DELETE FROM vehicles WHERE id = ?", (vehicle_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted

    @staticmethod
    def _row_to_vehicle(row: sqlite3.Row) -> Vehicle:
        """Convert a database row to a Vehicle object."""
        return Vehicle(
            id=row["id"],
            license_plate=row["license_plate"],
            model=row["model"],
            battery_level=row["battery_level"],
            latitude=row["latitude"],
            longitude=row["longitude"],
            status=VehicleStatus(row["status"]),
            range_km=row["range_km"],
            last_updated=datetime.fromisoformat(row["last_updated"])
        )
