"""
REST API Server for the Shared Electric Vehicle Management System.

Implements a simple REST API using Flask for the reservation and vehicle services.
All data is persisted in SQLite.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from flask import Flask, request, jsonify
from datetime import datetime

from src.models import Vehicle, VehicleStatus, PricingConfig
from src.services.vehicle_service import VehicleService
from src.services.reservation_service import ReservationService, ReservationError
from src.services.billing_service import BillingService
from src.services.trip_service import TripService, TripError
from src.db import init_db

# --- Initialize Application ---

app = Flask(__name__)

# Initialize database
init_db()

# Initialize services (in production, these would use dependency injection)
vehicle_service = VehicleService()
reservation_service = ReservationService(vehicle_service)
billing_service = BillingService(PricingConfig())
trip_service = TripService(vehicle_service, reservation_service, billing_service)

# Seed demo data if database is empty
if not vehicle_service.get_all_vehicles():
    demo_vehicles = [
        Vehicle(id="v-001", license_plate="EV-1234", model="Tesla Model 3",
                battery_level=85.0, latitude=50.0755, longitude=14.4378,
                status=VehicleStatus.AVAILABLE, range_km=255.0),
        Vehicle(id="v-002", license_plate="EV-5678", model="VW ID.3",
                battery_level=60.0, latitude=50.0800, longitude=14.4200,
                status=VehicleStatus.AVAILABLE, range_km=180.0),
        Vehicle(id="v-003", license_plate="EV-9012", model="Skoda Enyaq",
                battery_level=92.0, latitude=50.0700, longitude=14.4500,
                status=VehicleStatus.AVAILABLE, range_km=276.0),
    ]
    for v in demo_vehicles:
        vehicle_service.add_vehicle(v)


# --- Helper Functions ---

def vehicle_to_dict(v: Vehicle) -> dict:
    return {
        "id": v.id,
        "license_plate": v.license_plate,
        "model": v.model,
        "battery_level": v.battery_level,
        "latitude": v.latitude,
        "longitude": v.longitude,
        "status": v.status.value,
        "range_km": v.range_km,
        "is_available": v.is_available,
        "last_updated": v.last_updated.isoformat()
    }


def reservation_to_dict(r) -> dict:
    return {
        "id": r.id,
        "user_id": r.user_id,
        "vehicle_id": r.vehicle_id,
        "status": r.status.value,
        "created_at": r.created_at.isoformat(),
        "expires_at": r.expires_at.isoformat() if r.expires_at else None,
    }


def trip_to_dict(t) -> dict:
    return {
        "id": t.id,
        "user_id": t.user_id,
        "vehicle_id": t.vehicle_id,
        "reservation_id": t.reservation_id,
        "status": t.status.value,
        "start_time": t.start_time.isoformat(),
        "end_time": t.end_time.isoformat() if t.end_time else None,
        "start_lat": t.start_lat,
        "start_lon": t.start_lon,
        "end_lat": t.end_lat,
        "end_lon": t.end_lon,
        "distance_km": t.distance_km,
        "cost": t.cost,
    }


# --- Vehicle Endpoints ---

@app.route("/api/v1/vehicles", methods=["GET"])
def get_vehicles():
    """List all vehicles, optionally filtered by status."""
    status_filter = request.args.get("status")
    vehicles = vehicle_service.get_all_vehicles()

    if status_filter:
        try:
            status_enum = VehicleStatus(status_filter)
            vehicles = [v for v in vehicles if v.status == status_enum]
        except ValueError:
            return jsonify({"error": f"Invalid status: {status_filter}"}), 400

    return jsonify({"vehicles": [vehicle_to_dict(v) for v in vehicles]}), 200


@app.route("/api/v1/vehicles/<vehicle_id>", methods=["GET"])
def get_vehicle(vehicle_id):
    """Get a specific vehicle by ID."""
    vehicle = vehicle_service.get_vehicle(vehicle_id)
    if vehicle is None:
        return jsonify({"error": "Vehicle not found"}), 404
    return jsonify(vehicle_to_dict(vehicle)), 200


@app.route("/api/v1/vehicles/nearby", methods=["GET"])
def get_nearby_vehicles():
    """Find available vehicles near a location."""
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    radius = request.args.get("radius", default=1.0, type=float)  # km

    if lat is None or lon is None:
        return jsonify({"error": "lat and lon parameters are required"}), 400

    vehicles = vehicle_service.get_nearby_vehicles(lat, lon, radius)
    return jsonify({
        "vehicles": [vehicle_to_dict(v) for v in vehicles],
        "search": {"lat": lat, "lon": lon, "radius_km": radius}
    }), 200


# --- Reservation Endpoints ---

@app.route("/api/v1/reservations", methods=["POST"])
def create_reservation():
    """Create a new reservation."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    user_id = data.get("user_id")
    vehicle_id = data.get("vehicle_id")

    if not user_id or not vehicle_id:
        return jsonify({"error": "user_id and vehicle_id are required"}), 400

    try:
        reservation = reservation_service.create_reservation(user_id, vehicle_id)
        return jsonify(reservation_to_dict(reservation)), 201
    except ReservationError as e:
        return jsonify({"error": str(e)}), 409


@app.route("/api/v1/reservations/<reservation_id>", methods=["GET"])
def get_reservation(reservation_id):
    """Get reservation details."""
    reservation = reservation_service.get_reservation(reservation_id)
    if reservation is None:
        return jsonify({"error": "Reservation not found"}), 404
    return jsonify(reservation_to_dict(reservation)), 200


@app.route("/api/v1/reservations/<reservation_id>", methods=["DELETE"])
def cancel_reservation(reservation_id):
    """Cancel a reservation."""
    data = request.get_json()
    user_id = data.get("user_id") if data else None

    if not user_id:
        return jsonify({"error": "user_id is required"}), 400

    try:
        reservation = reservation_service.cancel_reservation(reservation_id, user_id)
        return jsonify(reservation_to_dict(reservation)), 200
    except ReservationError as e:
        return jsonify({"error": str(e)}), 409


@app.route("/api/v1/reservations/active/<user_id>", methods=["GET"])
def get_active_reservation(user_id):
    """Get user's active reservation."""
    reservation = reservation_service.get_active_reservation(user_id)
    if reservation is None:
        return jsonify({"message": "No active reservation"}), 404
    return jsonify(reservation_to_dict(reservation)), 200


# --- Trip Endpoints ---

@app.route("/api/v1/trips/start", methods=["POST"])
def start_trip():
    """Start a trip from a reservation."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    user_id = data.get("user_id")
    reservation_id = data.get("reservation_id")

    if not user_id or not reservation_id:
        return jsonify({"error": "user_id and reservation_id are required"}), 400

    try:
        trip = trip_service.start_trip(user_id, reservation_id)
        return jsonify(trip_to_dict(trip)), 201
    except TripError as e:
        return jsonify({"error": str(e)}), 409


@app.route("/api/v1/trips/<trip_id>/end", methods=["POST"])
def end_trip(trip_id):
    """End an active trip."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    user_id = data.get("user_id")
    end_lat = data.get("end_lat")
    end_lon = data.get("end_lon")

    if not user_id or end_lat is None or end_lon is None:
        return jsonify({"error": "user_id, end_lat, and end_lon are required"}), 400

    try:
        trip = trip_service.end_trip(trip_id, user_id, end_lat, end_lon)
        return jsonify(trip_to_dict(trip)), 200
    except TripError as e:
        return jsonify({"error": str(e)}), 409


@app.route("/api/v1/trips/<user_id>/history", methods=["GET"])
def get_trip_history(user_id):
    """Get trip history for a user."""
    trips = trip_service.get_user_trips(user_id)
    return jsonify({"trips": [trip_to_dict(t) for t in trips]}), 200


# --- Health Check ---

@app.route("/api/v1/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "persistence": "SQLite",
        "services": {
            "vehicle_service": "up",
            "reservation_service": "up",
            "billing_service": "up",
            "trip_service": "up"
        }
    }), 200


# --- Main ---

if __name__ == "__main__":
    print("=" * 60)
    print("  SEVMS REST API Server")
    print("  Starting on http://localhost:8000")
    print("  Database: SQLite (sevms.db)")
    print("=" * 60)
    print()
    print("Sample curl commands:")
    print()
    print('  # Health check')
    print('  curl http://localhost:8000/api/v1/health')
    print()
    print('  # Get all vehicles')
    print('  curl http://localhost:8000/api/v1/vehicles')
    print()
    print('  # Get nearby vehicles')
    print('  curl "http://localhost:8000/api/v1/vehicles/nearby?lat=50.0755&lon=14.4378&radius=2"')
    print()
    print('  # Create reservation')
    print('  curl -X POST http://localhost:8000/api/v1/reservations \\')
    print('    -H "Content-Type: application/json" \\')
    print('    -d \'{"user_id": "user-001", "vehicle_id": "v-001"}\'')
    print()
    print("=" * 60)
    app.run(host="0.0.0.0", port=8000, debug=True)
