"""Trip Service - manages trip lifecycle with SQLite persistence."""

from datetime import datetime
from typing import List, Optional
import math

from src.models import Trip, TripStatus, VehicleStatus
from src.services.vehicle_service import VehicleService
from src.services.reservation_service import ReservationService, ReservationError
from src.services.billing_service import BillingService
from src.db.trip_repository import TripRepository


class TripError(Exception):
    """Custom exception for trip-related errors."""
    pass


class TripService:
    """Service for managing trips (start, end, history). Data persisted in SQLite."""

    def __init__(self, vehicle_service: VehicleService,
                 reservation_service: ReservationService,
                 billing_service: BillingService,
                 repository: Optional[TripRepository] = None):
        self._vehicle_service = vehicle_service
        self._reservation_service = reservation_service
        self._billing_service = billing_service
        self._repo = repository or TripRepository()

    def start_trip(self, user_id: str, reservation_id: str) -> Trip:
        """
        Start a trip from an active reservation.
        
        Workflow:
        1. Validate reservation belongs to user and is active
        2. Mark reservation as completed
        3. Update vehicle status to IN_USE
        4. Create trip record and persist to database
        5. Simulate vehicle unlock via IoT
        """
        reservation = self._reservation_service.get_reservation(reservation_id)
        if reservation is None:
            raise TripError(f"Reservation {reservation_id} not found.")
        if reservation.user_id != user_id:
            raise TripError("Reservation does not belong to this user.")
        if reservation.is_expired:
            self._reservation_service.expire_reservation(reservation_id)
            raise TripError("Reservation has expired.")

        # Get vehicle info for start location
        vehicle = self._vehicle_service.get_vehicle(reservation.vehicle_id)
        if vehicle is None:
            raise TripError("Vehicle not found.")

        # Complete reservation and update vehicle status
        self._reservation_service.complete_reservation(reservation_id)
        self._vehicle_service.update_status(vehicle.id, VehicleStatus.IN_USE)

        # Create trip and persist
        trip = Trip(
            user_id=user_id,
            vehicle_id=vehicle.id,
            reservation_id=reservation_id,
            status=TripStatus.IN_PROGRESS,
            start_time=datetime.now(),
            start_lat=vehicle.latitude,
            start_lon=vehicle.longitude
        )
        self._repo.save(trip)

        print(f"[IoTService] Sending UNLOCK command to vehicle {vehicle.id}...")
        print(f"[IoTService] Vehicle {vehicle.id} unlocked successfully.")
        print(f"[TripService] Trip {trip.id} started.")

        return trip

    def end_trip(self, trip_id: str, user_id: str,
                 end_lat: float, end_lon: float) -> Trip:
        """
        End an active trip.
        
        Workflow:
        1. Validate trip belongs to user and is in progress
        2. Calculate distance
        3. Lock vehicle via IoT
        4. Calculate cost via BillingService
        5. Process payment
        6. Update vehicle status and location
        7. Persist all changes to database
        """
        trip = self._repo.find_by_id(trip_id)
        if trip is None:
            raise TripError(f"Trip {trip_id} not found.")
        if trip.user_id != user_id:
            raise TripError("Trip does not belong to this user.")
        if trip.status != TripStatus.IN_PROGRESS:
            raise TripError("Trip is not in progress.")

        # End the trip
        trip.end_time = datetime.now()
        trip.end_lat = end_lat
        trip.end_lon = end_lon
        trip.distance_km = self._calculate_distance(
            trip.start_lat, trip.start_lon, end_lat, end_lon
        )
        trip.status = TripStatus.COMPLETED

        # Lock vehicle
        print(f"[IoTService] Sending LOCK command to vehicle {trip.vehicle_id}...")
        print(f"[IoTService] Vehicle {trip.vehicle_id} locked successfully.")

        # Calculate and process payment
        trip.cost = self._billing_service.calculate_trip_cost(trip)
        self._billing_service.process_payment(user_id, trip.cost)

        # Persist trip changes
        self._repo.save(trip)

        # Update vehicle
        self._vehicle_service.update_status(trip.vehicle_id, VehicleStatus.AVAILABLE)
        self._vehicle_service.update_location(trip.vehicle_id, end_lat, end_lon)

        # Simulate battery drain
        vehicle = self._vehicle_service.get_vehicle(trip.vehicle_id)
        if vehicle:
            new_battery = max(0, vehicle.battery_level - trip.distance_km * 2)
            self._vehicle_service.update_battery(trip.vehicle_id, new_battery)

        print(f"[TripService] Trip {trip.id} completed. Cost: €{trip.cost:.2f}")
        return trip

    def get_trip(self, trip_id: str) -> Optional[Trip]:
        """Get a trip by ID from the database."""
        return self._repo.find_by_id(trip_id)

    def get_user_trips(self, user_id: str) -> List[Trip]:
        """Get all trips for a user from the database."""
        return self._repo.find_by_user(user_id)

    def get_active_trip(self, user_id: str) -> Optional[Trip]:
        """Get the active trip for a user."""
        return self._repo.find_active_by_user(user_id)

    @staticmethod
    def _calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points using Haversine formula."""
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return round(R * c, 2)
