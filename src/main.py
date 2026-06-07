"""
Shared Electric Vehicle Management System - Console Application

This demonstrates the key component (Reservation Service) and its communication
with other parts of the system (Vehicle Service, Trip Service, Billing Service).
All data is persisted in a SQLite database (sevms.db).
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import Vehicle, VehicleStatus, User, UserRole, PricingConfig
from src.services.vehicle_service import VehicleService
from src.services.reservation_service import ReservationService, ReservationError
from src.services.billing_service import BillingService
from src.services.trip_service import TripService, TripError
from src.db import init_db


def print_separator(title: str = ""):
    print("\n" + "=" * 70)
    if title:
        print(f"  {title}")
        print("=" * 70)
    print()


def demo_full_workflow():
    """Demonstrate the complete workflow: search -> reserve -> trip -> billing."""

    print_separator("SHARED ELECTRIC VEHICLE MANAGEMENT SYSTEM - DEMO")

    # --- Initialize Database and Services ---
    print_separator("1. SYSTEM INITIALIZATION (SQLite Database)")

    init_db()

    vehicle_service = VehicleService()
    reservation_service = ReservationService(vehicle_service)
    billing_service = BillingService(PricingConfig(
        per_minute_rate=0.25,
        per_km_rate=0.15,
        minimum_charge=1.00,
        unlock_fee=0.50
    ))
    trip_service = TripService(vehicle_service, reservation_service, billing_service)

    print("All services initialized with SQLite persistence.")

    # --- Setup: Add vehicles to fleet ---
    print_separator("2. FLEET SETUP (Admin adds vehicles)")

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
        vehicle_service.add_vehicle(v)

    # --- User searches for nearby vehicles ---
    print_separator("3. USER SEARCHES FOR NEARBY VEHICLES")

    user = User(id="user-001", email="jan@example.com", name="Jan Novak",
                role=UserRole.REGULAR)
    print(f"User: {user.name} ({user.email}), Role: {user.role.value}")
    print(f"User location: (50.0760, 14.4350)")
    print()

    nearby = vehicle_service.get_nearby_vehicles(50.0760, 14.4350, radius_km=2.0)
    print(f"\nAvailable vehicles nearby:")
    for v in nearby:
        print(f"  - {v.model} ({v.license_plate}) - Battery: {v.battery_level}%, "
              f"Range: {v.range_km}km, Status: {v.status.value}")

    # --- User makes a reservation ---
    print_separator("4. USER CREATES A RESERVATION")

    try:
        reservation = reservation_service.create_reservation(
            user_id=user.id,
            vehicle_id="v-001"
        )
        print(f"\nReservation details:")
        print(f"  ID: {reservation.id}")
        print(f"  Vehicle: v-001 (Tesla Model 3)")
        print(f"  Status: {reservation.status.value}")
        print(f"  Expires: {reservation.expires_at.strftime('%Y-%m-%d %H:%M:%S')}")
    except ReservationError as e:
        print(f"Reservation failed: {e}")
        return

    # --- Demonstrate error handling: double reservation ---
    print_separator("5. ERROR HANDLING: DOUBLE RESERVATION ATTEMPT")

    try:
        reservation_service.create_reservation(user_id=user.id, vehicle_id="v-002")
    except ReservationError as e:
        print(f"Expected error: {e}")

    # --- Demonstrate error handling: reserve unavailable vehicle ---
    print_separator("6. ERROR HANDLING: RESERVE UNAVAILABLE VEHICLE")

    user2 = User(id="user-002", email="petra@example.com", name="Petra Svobodova")
    try:
        reservation_service.create_reservation(user_id=user2.id, vehicle_id="v-001")
    except ReservationError as e:
        print(f"Expected error: {e}")

    # --- User starts a trip ---
    print_separator("7. USER STARTS A TRIP")

    try:
        trip = trip_service.start_trip(
            user_id=user.id,
            reservation_id=reservation.id
        )
        print(f"\nTrip details:")
        print(f"  ID: {trip.id}")
        print(f"  Vehicle: {trip.vehicle_id}")
        print(f"  Start location: ({trip.start_lat}, {trip.start_lon})")
        print(f"  Status: {trip.status.value}")
    except TripError as e:
        print(f"Trip start failed: {e}")
        return

    # --- User ends the trip ---
    print_separator("8. USER ENDS THE TRIP (simulating some time passed)")

    # Simulate time passing by modifying start_time in the database
    from datetime import timedelta
    from src.db.trip_repository import TripRepository
    trip.start_time = trip.start_time - timedelta(minutes=23)
    TripRepository().save(trip)  # persist the modified start time

    try:
        completed_trip = trip_service.end_trip(
            trip_id=trip.id,
            user_id=user.id,
            end_lat=50.0900,
            end_lon=14.4600
        )
        print(f"\nTrip summary:")
        print(f"  Duration: 23 minutes")
        print(f"  Distance: {completed_trip.distance_km} km")
        print(f"  Total cost: EUR {completed_trip.cost:.2f}")
        print(f"  Status: {completed_trip.status.value}")
    except TripError as e:
        print(f"Trip end failed: {e}")
        return

    # --- View trip history ---
    print_separator("9. USER VIEWS TRIP HISTORY")

    user_trips = trip_service.get_user_trips(user.id)
    print(f"Trip history for {user.name}:")
    for t in user_trips:
        print(f"  - Trip {t.id[:8]}... | {t.start_time.strftime('%Y-%m-%d %H:%M')} | "
              f"{t.distance_km}km | EUR {t.cost:.2f} | {t.status.value}")

    # --- Admin views fleet status ---
    print_separator("10. ADMIN VIEWS FLEET STATUS")

    all_vehicles = vehicle_service.get_all_vehicles()
    print(f"Fleet status ({len(all_vehicles)} vehicles):")
    for v in all_vehicles:
        print(f"  - {v.id} | {v.model:15s} | Battery: {v.battery_level:5.1f}% | "
              f"Status: {v.status.value:12s} | Location: ({v.latitude:.4f}, {v.longitude:.4f})")

    # --- Technician updates vehicle ---
    print_separator("11. TECHNICIAN UPDATES VEHICLE STATUS")

    tech = User(id="tech-001", email="tech@company.com", name="Karel Technik",
                role=UserRole.TECHNICIAN)
    print(f"Technician: {tech.name}")
    print(f"Action: Charging vehicle v-003 (low battery)")
    print()

    vehicle_service.update_status("v-003", VehicleStatus.CHARGING)
    vehicle_service.update_battery("v-003", 95.0)
    vehicle_service.update_status("v-003", VehicleStatus.AVAILABLE)

    print(f"\nVehicle v-003 is now available with 95% battery.")

    # --- Reservation cancellation flow ---
    print_separator("12. RESERVATION CANCELLATION FLOW")

    res2 = reservation_service.create_reservation(user_id=user2.id, vehicle_id="v-002")
    print(f"\nUser {user2.name} reserved vehicle v-002.")
    print(f"Now cancelling...")
    print()
    reservation_service.cancel_reservation(res2.id, user2.id)
    print(f"\nVehicle v-002 is available again: "
          f"{vehicle_service.get_vehicle('v-002').status.value}")

    # --- Verify persistence ---
    print_separator("13. DATA PERSISTENCE VERIFICATION")

    print("All data has been persisted to SQLite database (sevms.db).")
    print("Restarting the application will retain all vehicles, reservations, and trips.")
    print()

    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sevms.db")
    if os.path.exists(db_path):
        size_kb = os.path.getsize(db_path) / 1024
        print(f"  Database file: {db_path}")
        print(f"  Database size: {size_kb:.1f} KB")

    print_separator("DEMO COMPLETE")
    print("This demonstration showed the interaction between:")
    print("  - VehicleService (fleet management, availability, map integration)")
    print("  - ReservationService (create, cancel, expire reservations)")
    print("  - TripService (start/end trips, coordinate with other services)")
    print("  - BillingService (cost calculation, payment processing)")
    print("  - SQLite Database (persistent storage for all entities)")
    print("  - NotificationService (simulated - confirmation messages)")
    print("  - IoTService (simulated - vehicle lock/unlock commands)")
    print("  - MapService (simulated - nearby vehicle search)")
    print()


if __name__ == "__main__":
    demo_full_workflow()
