"""Vehicle Service - manages vehicle fleet and status with SQLite persistence."""

from datetime import datetime
from typing import List, Optional
import math

from src.models import Vehicle, VehicleStatus
from src.db.vehicle_repository import VehicleRepository


class VehicleService:
    """Service for managing vehicles in the fleet. Data is persisted in SQLite."""

    def __init__(self, repository: Optional[VehicleRepository] = None):
        self._repo = repository or VehicleRepository()

    def add_vehicle(self, vehicle: Vehicle) -> Vehicle:
        """Add a new vehicle to the fleet (persisted to database)."""
        vehicle.last_updated = datetime.now()
        self._repo.save(vehicle)
        print(f"[VehicleService] Vehicle {vehicle.id} ({vehicle.model}) added to fleet.")
        return vehicle

    def get_vehicle(self, vehicle_id: str) -> Optional[Vehicle]:
        """Get a vehicle by ID from the database."""
        return self._repo.find_by_id(vehicle_id)

    def get_all_vehicles(self) -> List[Vehicle]:
        """Get all vehicles from the database."""
        return self._repo.find_all()

    def get_available_vehicles(self) -> List[Vehicle]:
        """Get all available vehicles (sufficient battery and available status)."""
        return self._repo.find_available()

    def get_nearby_vehicles(self, lat: float, lon: float, radius_km: float) -> List[Vehicle]:
        """
        Find available vehicles within a given radius.
        Simulates integration with map service.
        """
        nearby = []
        for vehicle in self.get_available_vehicles():
            distance = self._haversine_distance(lat, lon, vehicle.latitude, vehicle.longitude)
            if distance <= radius_km:
                nearby.append(vehicle)

        print(f"[MapService] Found {len(nearby)} available vehicles within {radius_km}km "
              f"of ({lat}, {lon}).")
        return nearby

    def update_status(self, vehicle_id: str, new_status: VehicleStatus) -> Optional[Vehicle]:
        """Update vehicle status (persisted to database)."""
        vehicle = self._repo.find_by_id(vehicle_id)
        if vehicle:
            old_status = vehicle.status
            vehicle.status = new_status
            vehicle.last_updated = datetime.now()
            self._repo.save(vehicle)
            print(f"[VehicleService] Vehicle {vehicle_id} status: "
                  f"{old_status.value} → {new_status.value}")
            return vehicle
        return None

    def update_battery(self, vehicle_id: str, battery_level: float) -> Optional[Vehicle]:
        """Update vehicle battery level (persisted to database)."""
        vehicle = self._repo.find_by_id(vehicle_id)
        if vehicle:
            vehicle.battery_level = battery_level
            vehicle.range_km = battery_level * 3.0  # Simple estimate: 3km per 1% battery
            vehicle.last_updated = datetime.now()
            self._repo.save(vehicle)
            print(f"[VehicleService] Vehicle {vehicle_id} battery: {battery_level}%, "
                  f"range: {vehicle.range_km}km")
            return vehicle
        return None

    def update_location(self, vehicle_id: str, lat: float, lon: float) -> Optional[Vehicle]:
        """Update vehicle location (persisted to database)."""
        vehicle = self._repo.find_by_id(vehicle_id)
        if vehicle:
            vehicle.latitude = lat
            vehicle.longitude = lon
            vehicle.last_updated = datetime.now()
            self._repo.save(vehicle)
            return vehicle
        return None

    def remove_vehicle(self, vehicle_id: str) -> bool:
        """Remove a vehicle from the fleet."""
        deleted = self._repo.delete(vehicle_id)
        if deleted:
            print(f"[VehicleService] Vehicle {vehicle_id} removed from fleet.")
        return deleted

    @staticmethod
    def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in km using Haversine formula."""
        R = 6371  # Earth's radius in km
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c
