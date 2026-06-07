"""Reservation Service - core component for managing vehicle reservations with SQLite persistence."""

from datetime import datetime, timedelta
from typing import List, Optional

from src.models import Reservation, ReservationStatus, VehicleStatus
from src.services.vehicle_service import VehicleService
from src.db.reservation_repository import ReservationRepository


class ReservationError(Exception):
    """Custom exception for reservation-related errors."""
    pass


class ReservationService:
    """
    Service for managing vehicle reservations.
    
    This is the key component that orchestrates the reservation workflow,
    communicating with VehicleService for availability checks and status updates.
    Data is persisted in SQLite via ReservationRepository.
    """

    RESERVATION_TIMEOUT_MINUTES = 15

    def __init__(self, vehicle_service: VehicleService,
                 repository: Optional[ReservationRepository] = None):
        self._vehicle_service = vehicle_service
        self._repo = repository or ReservationRepository()

    def create_reservation(self, user_id: str, vehicle_id: str) -> Reservation:
        """
        Create a new reservation for a vehicle.
        
        Workflow:
        1. Check if user already has an active reservation
        2. Check if vehicle exists and is available
        3. Lock the vehicle (set status to RESERVED)
        4. Create reservation record with expiry time
        5. Persist to database
        6. Return reservation details
        
        Raises:
            ReservationError: If reservation cannot be created.
        """
        # Step 1: Check for existing active reservation
        active = self.get_active_reservation(user_id)
        if active:
            raise ReservationError(
                f"User {user_id} already has an active reservation: {active.id}"
            )

        # Step 2: Check vehicle availability
        vehicle = self._vehicle_service.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ReservationError(f"Vehicle {vehicle_id} not found.")
        if not vehicle.is_available:
            raise ReservationError(
                f"Vehicle {vehicle_id} is not available. "
                f"Status: {vehicle.status.value}, Battery: {vehicle.battery_level}%"
            )

        # Step 3: Lock the vehicle
        self._vehicle_service.update_status(vehicle_id, VehicleStatus.RESERVED)

        # Step 4: Create reservation
        reservation = Reservation(
            user_id=user_id,
            vehicle_id=vehicle_id,
            status=ReservationStatus.ACTIVE,
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(minutes=self.RESERVATION_TIMEOUT_MINUTES)
        )

        # Step 5: Persist to database
        self._repo.save(reservation)

        print(f"[ReservationService] Reservation {reservation.id} created. "
              f"User: {user_id}, Vehicle: {vehicle_id}. "
              f"Expires at: {reservation.expires_at.strftime('%H:%M:%S')}")
        print(f"[NotificationService] Sending confirmation to user {user_id}...")

        return reservation

    def cancel_reservation(self, reservation_id: str, user_id: str) -> Reservation:
        """
        Cancel an active reservation.
        
        Releases the vehicle back to available status.
        
        Raises:
            ReservationError: If reservation cannot be cancelled.
        """
        reservation = self._repo.find_by_id(reservation_id)
        if reservation is None:
            raise ReservationError(f"Reservation {reservation_id} not found.")
        if reservation.user_id != user_id:
            raise ReservationError("Cannot cancel another user's reservation.")
        if reservation.status != ReservationStatus.ACTIVE:
            raise ReservationError(
                f"Reservation is not active. Status: {reservation.status.value}"
            )

        # Release the vehicle
        self._vehicle_service.update_status(reservation.vehicle_id, VehicleStatus.AVAILABLE)

        # Update reservation
        reservation.status = ReservationStatus.CANCELLED
        reservation.cancelled_at = datetime.now()
        self._repo.save(reservation)

        print(f"[ReservationService] Reservation {reservation_id} cancelled.")
        return reservation

    def expire_reservation(self, reservation_id: str) -> Optional[Reservation]:
        """
        Expire a reservation that has passed its timeout.
        Called by the expiry scheduler/timer.
        """
        reservation = self._repo.find_by_id(reservation_id)
        if reservation is None:
            return None
        if reservation.status != ReservationStatus.ACTIVE:
            return None

        # Release the vehicle
        self._vehicle_service.update_status(reservation.vehicle_id, VehicleStatus.AVAILABLE)

        # Update reservation
        reservation.status = ReservationStatus.EXPIRED
        self._repo.save(reservation)

        print(f"[ReservationService] Reservation {reservation_id} expired.")
        print(f"[NotificationService] Notifying user {reservation.user_id} "
              f"that reservation has expired.")
        return reservation

    def complete_reservation(self, reservation_id: str) -> Optional[Reservation]:
        """Mark a reservation as completed (trip started)."""
        reservation = self._repo.find_by_id(reservation_id)
        if reservation and reservation.status == ReservationStatus.ACTIVE:
            reservation.status = ReservationStatus.COMPLETED
            self._repo.save(reservation)
            print(f"[ReservationService] Reservation {reservation_id} completed (trip started).")
            return reservation
        return None

    def get_reservation(self, reservation_id: str) -> Optional[Reservation]:
        """Get a reservation by ID from the database."""
        return self._repo.find_by_id(reservation_id)

    def get_active_reservation(self, user_id: str) -> Optional[Reservation]:
        """Get the active reservation for a user (if any)."""
        reservation = self._repo.find_active_by_user(user_id)
        if reservation:
            # Check if it should be expired
            if reservation.is_expired:
                self.expire_reservation(reservation.id)
                return None
            return reservation
        return None

    def get_user_reservations(self, user_id: str) -> List[Reservation]:
        """Get all reservations for a user."""
        return self._repo.find_by_user(user_id)

    def check_and_expire_all(self) -> List[str]:
        """Check all active reservations and expire those past timeout."""
        expired_reservations = self._repo.find_expired()
        expired_ids = []
        for reservation in expired_reservations:
            self.expire_reservation(reservation.id)
            expired_ids.append(reservation.id)
        return expired_ids
