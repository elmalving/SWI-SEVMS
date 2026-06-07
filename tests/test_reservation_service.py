"""
Tests for the Reservation Service.

Contains unit tests and integration tests for the core reservation component.
Uses a temporary SQLite database for each test to ensure isolation.
"""

import sys
import os
import pytest
import tempfile
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import Vehicle, VehicleStatus, ReservationStatus
from src.db import init_db
from src.db.vehicle_repository import VehicleRepository
from src.db.reservation_repository import ReservationRepository
from src.db.trip_repository import TripRepository
from src.services.vehicle_service import VehicleService
from src.services.reservation_service import ReservationService, ReservationError


# --- Fixtures ---

@pytest.fixture
def db_path(tmp_path):
    """Create a temporary database for each test."""
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


@pytest.fixture
def vehicle_service(db_path):
    """Create a VehicleService with test vehicles using a temp database."""
    repo = VehicleRepository(db_path)
    service = VehicleService(repository=repo)

    vehicles = [
        Vehicle(id="v-001", license_plate="EV-1234", model="Tesla Model 3",
                battery_level=85.0, latitude=50.0755, longitude=14.4378,
                status=VehicleStatus.AVAILABLE, range_km=255.0),
        Vehicle(id="v-002", license_plate="EV-5678", model="VW ID.3",
                battery_level=60.0, latitude=50.0800, longitude=14.4200,
                status=VehicleStatus.AVAILABLE, range_km=180.0),
        Vehicle(id="v-003", license_plate="EV-9012", model="Skoda Enyaq",
                battery_level=15.0, latitude=50.0700, longitude=14.4500,
                status=VehicleStatus.AVAILABLE, range_km=45.0),
        Vehicle(id="v-004", license_plate="EV-3456", model="BMW iX3",
                battery_level=92.0, latitude=50.0850, longitude=14.4100,
                status=VehicleStatus.MAINTENANCE, range_km=276.0),
    ]
    for v in vehicles:
        service.add_vehicle(v)
    return service


@pytest.fixture
def reservation_service(vehicle_service, db_path):
    """Create a ReservationService with the test VehicleService."""
    repo = ReservationRepository(db_path)
    return ReservationService(vehicle_service, repository=repo)


# --- Unit Tests ---

class TestReservationCreation:
    """Tests for creating reservations."""

    def test_create_reservation_success(self, reservation_service, vehicle_service):
        """Test successful reservation creation."""
        reservation = reservation_service.create_reservation("user-001", "v-001")

        assert reservation is not None
        assert reservation.user_id == "user-001"
        assert reservation.vehicle_id == "v-001"
        assert reservation.status == ReservationStatus.ACTIVE
        assert reservation.expires_at is not None
        assert reservation.expires_at > datetime.now()

        # Vehicle should be marked as reserved
        vehicle = vehicle_service.get_vehicle("v-001")
        assert vehicle.status == VehicleStatus.RESERVED

    def test_create_reservation_vehicle_not_found(self, reservation_service):
        """Test reservation fails when vehicle doesn't exist."""
        with pytest.raises(ReservationError, match="not found"):
            reservation_service.create_reservation("user-001", "v-nonexistent")

    def test_create_reservation_vehicle_not_available(self, reservation_service):
        """Test reservation fails when vehicle is in maintenance."""
        with pytest.raises(ReservationError, match="not available"):
            reservation_service.create_reservation("user-001", "v-004")

    def test_create_reservation_low_battery(self, reservation_service):
        """Test reservation fails when vehicle battery is below threshold."""
        with pytest.raises(ReservationError, match="not available"):
            reservation_service.create_reservation("user-001", "v-003")

    def test_create_reservation_duplicate_user(self, reservation_service):
        """Test that a user cannot have two active reservations."""
        reservation_service.create_reservation("user-001", "v-001")

        with pytest.raises(ReservationError, match="already has an active reservation"):
            reservation_service.create_reservation("user-001", "v-002")

    def test_create_reservation_already_reserved_vehicle(self, reservation_service):
        """Test that a reserved vehicle cannot be reserved by another user."""
        reservation_service.create_reservation("user-001", "v-001")

        with pytest.raises(ReservationError, match="not available"):
            reservation_service.create_reservation("user-002", "v-001")


class TestReservationCancellation:
    """Tests for cancelling reservations."""

    def test_cancel_reservation_success(self, reservation_service, vehicle_service):
        """Test successful reservation cancellation."""
        reservation = reservation_service.create_reservation("user-001", "v-001")
        cancelled = reservation_service.cancel_reservation(reservation.id, "user-001")

        assert cancelled.status == ReservationStatus.CANCELLED
        assert cancelled.cancelled_at is not None

        # Vehicle should be available again
        vehicle = vehicle_service.get_vehicle("v-001")
        assert vehicle.status == VehicleStatus.AVAILABLE

    def test_cancel_reservation_wrong_user(self, reservation_service):
        """Test that a user cannot cancel another user's reservation."""
        reservation = reservation_service.create_reservation("user-001", "v-001")

        with pytest.raises(ReservationError, match="another user"):
            reservation_service.cancel_reservation(reservation.id, "user-002")

    def test_cancel_reservation_not_found(self, reservation_service):
        """Test cancellation of non-existent reservation."""
        with pytest.raises(ReservationError, match="not found"):
            reservation_service.cancel_reservation("nonexistent-id", "user-001")

    def test_cancel_already_cancelled_reservation(self, reservation_service):
        """Test that a cancelled reservation cannot be cancelled again."""
        reservation = reservation_service.create_reservation("user-001", "v-001")
        reservation_service.cancel_reservation(reservation.id, "user-001")

        with pytest.raises(ReservationError, match="not active"):
            reservation_service.cancel_reservation(reservation.id, "user-001")


class TestReservationExpiry:
    """Tests for reservation expiry logic."""

    def test_reservation_expiry(self, reservation_service, vehicle_service, db_path):
        """Test that expired reservations are properly handled."""
        reservation = reservation_service.create_reservation("user-001", "v-001")

        # Manually set expiry to the past in the database
        reservation.expires_at = datetime.now() - timedelta(minutes=1)
        repo = ReservationRepository(db_path)
        repo.save(reservation)

        # Getting active reservation should trigger expiry
        active = reservation_service.get_active_reservation("user-001")
        assert active is None

        # Vehicle should be available again
        vehicle = vehicle_service.get_vehicle("v-001")
        assert vehicle.status == VehicleStatus.AVAILABLE

    def test_check_and_expire_all(self, reservation_service, db_path):
        """Test batch expiry check."""
        res1 = reservation_service.create_reservation("user-001", "v-001")
        res2 = reservation_service.create_reservation("user-002", "v-002")

        # Expire only the first one
        res1.expires_at = datetime.now() - timedelta(minutes=1)
        repo = ReservationRepository(db_path)
        repo.save(res1)

        expired = reservation_service.check_and_expire_all()
        assert res1.id in expired
        assert res2.id not in expired

    def test_reservation_not_expired_within_timeout(self, reservation_service):
        """Test that reservation within timeout is still active."""
        reservation = reservation_service.create_reservation("user-001", "v-001")

        active = reservation_service.get_active_reservation("user-001")
        assert active is not None
        assert active.id == reservation.id
        assert active.status == ReservationStatus.ACTIVE


class TestReservationQueries:
    """Tests for querying reservations."""

    def test_get_user_reservations(self, reservation_service):
        """Test getting all reservations for a user."""
        res1 = reservation_service.create_reservation("user-001", "v-001")
        reservation_service.cancel_reservation(res1.id, "user-001")
        res2 = reservation_service.create_reservation("user-001", "v-002")

        user_reservations = reservation_service.get_user_reservations("user-001")
        assert len(user_reservations) == 2

    def test_get_reservation_by_id(self, reservation_service):
        """Test getting a specific reservation by ID."""
        reservation = reservation_service.create_reservation("user-001", "v-001")

        fetched = reservation_service.get_reservation(reservation.id)
        assert fetched is not None
        assert fetched.id == reservation.id
        assert fetched.user_id == "user-001"

    def test_get_nonexistent_reservation(self, reservation_service):
        """Test getting a reservation that doesn't exist."""
        fetched = reservation_service.get_reservation("nonexistent")
        assert fetched is None


# --- Integration Tests ---

class TestReservationIntegration:
    """Integration tests that verify interaction between services."""

    def test_full_reservation_lifecycle(self, reservation_service, vehicle_service):
        """Test the complete lifecycle: create -> vehicle locked -> cancel -> vehicle available."""
        # Create
        reservation = reservation_service.create_reservation("user-001", "v-001")
        assert vehicle_service.get_vehicle("v-001").status == VehicleStatus.RESERVED

        # Cancel
        reservation_service.cancel_reservation(reservation.id, "user-001")
        assert vehicle_service.get_vehicle("v-001").status == VehicleStatus.AVAILABLE

        # Can reserve again
        res2 = reservation_service.create_reservation("user-002", "v-001")
        assert res2 is not None
        assert vehicle_service.get_vehicle("v-001").status == VehicleStatus.RESERVED

    def test_multiple_users_different_vehicles(self, reservation_service, vehicle_service):
        """Test that multiple users can reserve different vehicles simultaneously."""
        res1 = reservation_service.create_reservation("user-001", "v-001")
        res2 = reservation_service.create_reservation("user-002", "v-002")

        assert res1.vehicle_id == "v-001"
        assert res2.vehicle_id == "v-002"
        assert vehicle_service.get_vehicle("v-001").status == VehicleStatus.RESERVED
        assert vehicle_service.get_vehicle("v-002").status == VehicleStatus.RESERVED

    def test_reservation_after_expiry_allows_new_reservation(
            self, reservation_service, vehicle_service, db_path):
        """Test that after expiry, the same vehicle can be reserved by another user."""
        reservation = reservation_service.create_reservation("user-001", "v-001")

        # Force expiry
        reservation.expires_at = datetime.now() - timedelta(minutes=1)
        repo = ReservationRepository(db_path)
        repo.save(reservation)
        reservation_service.expire_reservation(reservation.id)

        # Another user can now reserve
        res2 = reservation_service.create_reservation("user-002", "v-001")
        assert res2 is not None
        assert res2.user_id == "user-002"

    def test_data_persists_across_service_instances(self, vehicle_service, db_path):
        """Test that data persists when creating a new service instance."""
        # Add a vehicle with the first service instance
        vehicle_service.add_vehicle(Vehicle(
            id="v-persist", license_plate="EV-PERSIST", model="Persist Test",
            battery_level=50.0, latitude=1.0, longitude=2.0,
            status=VehicleStatus.AVAILABLE, range_km=150.0
        ))

        # Create a new service instance pointing to the same database
        new_repo = VehicleRepository(db_path)
        new_service = VehicleService(repository=new_repo)

        # Data should still be there
        vehicle = new_service.get_vehicle("v-persist")
        assert vehicle is not None
        assert vehicle.model == "Persist Test"
        assert vehicle.battery_level == 50.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
