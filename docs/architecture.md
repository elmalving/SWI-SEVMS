# Software Architecture

## 1. Architecture Decision: Layered Monolith with Service Separation

### Chosen Architecture: Modular Layered Architecture

For this system, I chose a **modular layered architecture** (with clear service boundaries that can be extracted into microservices later) over a pure microservices approach.

### Justification

| Factor             | Layered Monolith           | Microservices               |
|--------------------|----------------------------|-----------------------------|
| Initial complexity | Low                        | High                        |
| Deployment         | Simple                     | Complex (K8s, service mesh) |
| Team size needed.  | Small (1-5 devs)           | Large (multiple teams)      |
| Data consistency   | Easy (single DB)           | Hard (eventual consistency) |
| Performance        | No network overhead        | Inter-service latency       |
| Evolution          | Can extract services later | Already distributed         |

**Key reasons:**
1. **Startup phase** – The company is launching a new product; speed to market matters more than infinite scalability.
2. **Small team** – A monolith is easier to develop, test, and deploy with a small team.
3. **Clear boundaries** – By organizing code into well-defined service modules with interfaces, we can extract microservices later when scale demands it.
4. **Transactional integrity** – Reservation + billing must be consistent; easier in a single process.

---

## 2. Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐   │
│  │  Mobile App  │  │   Web App    │  │  Admin Dashboard         │   │
│  └──────┬───────┘  └───────┬──────┘  └──────────┬───────────────┘   │
└─────────┼──────────────────┼────────────────────┼───────────────────┘
          │                  │                    │
          ▼                  ▼                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         API LAYER (REST)                            │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  API Gateway / Router                                        │   │
│  │  - Authentication middleware (JWT)                           │   │
│  │  - Rate limiting                                             │   │
│  │  - Request validation                                        │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      SERVICE LAYER (Business Logic)                 │
│                                                                     │
│  ┌────────────────┐  ┌─────────────────┐  ┌────────────────────┐    │
│  │  User Service  │  │ Vehicle Service │  │ Reservation Service│    │
│  │                │  │                 │  │                    │    │
│  │ - register()   │  │ - getAvailable()│  │ - create()         │    │
│  │ - login()      │  │ - updateStatus()│  │ - cancel()         │    │
│  │ - getProfile() │  │ - getById()     │  │ - expire()         │    │
│  │ - updateRole() │  │ - addVehicle()  │  │ - getActive()      │    │
│  └────────────────┘  └─────────────────┘  └────────────────────┘    │
│                                                                     │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐     │
│  │  Trip Service  │  │Billing Service │  │  Map Service       │     │
│  │                │  │                │  │  (Integration)     │     │
│  │ - startTrip()  │  │ - calculate()  │  │                    │     │
│  │ - endTrip()    │  │ - charge()     │  │ - getNearby()      │     │
│  │ - getHistory() │  │ - getInvoice() │  │ - getDistance()    │     │
│  └────────────────┘  └────────────────┘  └────────────────────┘     │
│                                                                     │
│  ┌────────────────────────────────────────────────────────────┐     │
│  │  Notification Service                                      │     │
│  │  - sendEmail() / sendPush() / sendSMS()                    │     │
│  └────────────────────────────────────────────────────────────┘     │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      DATA LAYER (Persistence)                       │
│                                                                     │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐     │
│  │  PostgreSQL    │  │     Redis      │  │  Event Queue       │     │
│  │  (Main DB)     │  │  (Cache/       │  │  (Async tasks)     │     │
│  │                │  │   Sessions)    │  │                    │     │
│  │ - Users        │  │ - Vehicle      │  │ - Notifications    │     │
│  │ - Vehicles     │  │   locations    │  │ - Report gen       │     │
│  │ - Reservations │  │ - Active       │  │ - Expiry timers    │     │
│  │ - Trips        │  │   sessions     │  │                    │     │
│  │ - Invoices     │  │                │  │                    │     │
│  └────────────────┘  └────────────────┘  └────────────────────┘     │
└─────────────────────────────────────────────────────────────────────┘

                    
┌─────────────────────────────────────────────────────────────────────┐
│                      EXTERNAL INTEGRATIONS                          |
|                                                                     |
|  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐     │
│  │  Map Provider  │  │Payment Gateway │  │  Vehicle IoT       │     │
│  │(OpenStreet Map)│  |    (Stripe)    │  │  (MQTT/HTTP)       │     │
│  │                │  │                │  │                    │     │
│  └────────────────┘  └────────────────┘  └────────────────────┘     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Component Interactions

### Reservation Flow (Key Interaction)

```
User → API Layer → ReservationService → VehicleService (check availability)
                                       → VehicleService (lock vehicle)
                                       → Repository (save reservation)
                                       → NotificationService (confirm to user)
                                       → EventQueue (schedule expiry timer)
```

### Trip Flow

```
User → API Layer → TripService → ReservationService (validate reservation)
                                → VehicleService (unlock command via IoT)
                                → Repository (create trip record)
                                ... [user drives] ...
User → API Layer → TripService → VehicleService (lock command via IoT)
                                → BillingService (calculate & charge)
                                → Repository (update trip, create invoice)
                                → VehicleService (update status to available)
```

---

## 4. API Design (REST)

### Reservation Endpoints

| Method | Endpoint                    | Description                      | Auth       |
|--------|-----------------------------|----------------------------------|------------|
| POST   | /api/v1/reservations        | Create a new reservation         | User       |
| GET    | /api/v1/reservations/{id}   | Get reservation details          | User/Admin |
| DELETE | /api/v1/reservations/{id}   | Cancel a reservation             | User/Admin |
| GET    | /api/v1/reservations/active | Get user's active reservation    | User       |
| GET    | /api/v1/reservations        | List all reservations (filtered) | Admin      |

### Vehicle Endpoints

| Method | Endpoint                                     | Description                    | Auth       |
|--------|----------------------------------------------|--------------------------------|------------|
| GET    | /api/v1/vehicles                             | List vehicles (with filters)   | User       |
| GET    | /api/v1/vehicles/{id}                        | Get vehicle details            | User       |
| POST   | /api/v1/vehicles                             | Add new vehicle                | Admin      |
| PUT    | /api/v1/vehicles/{id}                        | Update vehicle                 | Admin/Tech |
| PATCH  | /api/v1/vehicles/{id}/status                 | Update vehicle status          | Tech       |
| GET    | /api/v1/vehicles/nearby?lat=X&lon=Y&radius=Z | Find nearby available vehicles | User       |

### Trip Endpoints

| Method | Endpoint               | Description                     | Auth       |
|--------|------------------------|---------------------------------|------------|
| POST   | /api/v1/trips/start    | Start a trip (from reservation) | User       |
| POST   | /api/v1/trips/{id}/end | End an active trip              | User       |
| GET    | /api/v1/trips          | Get trip history                | User/Admin |
| GET    | /api/v1/trips/{id}     | Get trip details                | User/Admin |

### User Endpoints

| Method | Endpoint                | Description              | Auth   |
|--------|-------------------------|--------------------------|--------|
| POST   | /api/v1/auth/register   | Register new user        | Public |
| POST   | /api/v1/auth/login      | Login                    | Public |
| GET    | /api/v1/users/me        | Get current user profile | User   |
| PUT    | /api/v1/users/me        | Update profile           | User   |
| GET    | /api/v1/users           | List all users           | Admin  |
| PATCH  | /api/v1/users/{id}/role | Change user role         | Admin  |

---

## 5. Sample curl Calls

### Register
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "SecurePass123!", "name": "John Doe"}'
```

### Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "SecurePass123!"}'
```

### Create Reservation
```bash
curl -X POST http://localhost:8000/api/v1/reservations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -d '{"vehicle_id": "v-001"}'
```

### Get Nearby Vehicles
```bash
curl -X GET "http://localhost:8000/api/v1/vehicles/nearby?lat=50.0755&lon=14.4378&radius=1000" \
  -H "Authorization: Bearer <JWT_TOKEN>"
```

### End Trip
```bash
curl -X POST http://localhost:8000/api/v1/trips/trip-001/end \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -d '{"end_lat": 50.0800, "end_lon": 14.4400}'
```
