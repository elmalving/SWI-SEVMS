"""Domain models for the Shared Electric Vehicle Management System."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid


class UserRole(Enum):
    REGULAR = "regular"
    ADMIN = "admin"
    TECHNICIAN = "technician"


class VehicleStatus(Enum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    IN_USE = "in_use"
    CHARGING = "charging"
    MAINTENANCE = "maintenance"
    OUT_OF_SERVICE = "out_of_service"


class ReservationStatus(Enum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    COMPLETED = "completed"


class TripStatus(Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


@dataclass
class User:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    email: str = ""
    name: str = ""
    password_hash: str = ""
    role: UserRole = UserRole.REGULAR
    created_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True


@dataclass
class Vehicle:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    license_plate: str = ""
    model: str = ""
    battery_level: float = 100.0  # percentage 0-100
    latitude: float = 0.0
    longitude: float = 0.0
    status: VehicleStatus = VehicleStatus.AVAILABLE
    range_km: float = 0.0  # estimated range in km
    last_updated: datetime = field(default_factory=datetime.now)

    @property
    def is_available(self) -> bool:
        return self.status == VehicleStatus.AVAILABLE and self.battery_level >= 20.0


@dataclass
class Reservation:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    vehicle_id: str = ""
    status: ReservationStatus = ReservationStatus.ACTIVE
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None

    @property
    def is_expired(self) -> bool:
        if self.expires_at and self.status == ReservationStatus.ACTIVE:
            return datetime.now() > self.expires_at
        return False


@dataclass
class Trip:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    vehicle_id: str = ""
    reservation_id: str = ""
    status: TripStatus = TripStatus.IN_PROGRESS
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    start_lat: float = 0.0
    start_lon: float = 0.0
    end_lat: Optional[float] = None
    end_lon: Optional[float] = None
    distance_km: float = 0.0
    cost: float = 0.0


@dataclass
class PricingConfig:
    per_minute_rate: float = 0.25  # EUR per minute
    per_km_rate: float = 0.15  # EUR per km
    minimum_charge: float = 1.00  # EUR minimum
    unlock_fee: float = 0.50  # EUR one-time unlock fee
