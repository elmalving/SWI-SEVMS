# Requirements Engineering

## 1. User Types and Use Cases

### User Type 1: Regular User (Customer)
A person who registers to use shared electric vehicles for transportation.

**Use Cases:**
1. **UC-U1: Register and Manage Account** – User creates an account, updates profile, adds payment method.
2. **UC-U2: Search and Reserve Vehicle** – User searches for available vehicles on a map and makes a reservation.
3. **UC-U3: Start and End Trip** – User unlocks a reserved vehicle, drives it, and ends the trip.
4. **UC-U4: View Trip History and Invoices** – User reviews past trips, costs, and downloads invoices.
5. **UC-U5: Report Vehicle Issue** – User reports a problem with a vehicle (damage, low battery, etc.).

### User Type 2: Administrator
A system operator who manages the fleet, users, and system configuration.

**Use Cases:**
1. **UC-A1: Manage Vehicle Fleet** – Admin adds, removes, or updates vehicle information.
2. **UC-A2: Monitor Vehicle Status** – Admin views real-time status of all vehicles (location, battery, availability).
3. **UC-A3: Manage Users and Permissions** – Admin creates/disables user accounts, assigns roles.
4. **UC-A4: View System Reports** – Admin generates reports on usage, revenue, and fleet utilization.
5. **UC-A5: Configure Pricing** – Admin sets and updates pricing rules (per-minute, per-km, surge pricing).

### User Type 3: Maintenance Technician
A field worker responsible for vehicle maintenance, charging, and relocation.

**Use Cases:**
1. **UC-M1: View Assigned Maintenance Tasks** – Technician sees list of vehicles needing service.
2. **UC-M2: Update Vehicle Status** – Technician marks vehicle as charged, repaired, or out-of-service.
3. **UC-M3: Relocate Vehicle** – Technician moves vehicle to a high-demand zone and updates location.
4. **UC-M4: Log Maintenance Activity** – Technician records what maintenance was performed.

---

## 2. Activity Diagrams (Textual Representation)

### UC-U2: Search and Reserve Vehicle
```
[Start] → User opens app → System loads map with available vehicles
       → User selects vehicle → System shows vehicle details (battery, range, price)
       → User confirms reservation → System checks availability
       → [Decision: Available?]
           → Yes: System creates reservation, sets timer (15 min), notifies user → [End]
           → No: System suggests alternatives → User selects another or cancels → [End]
```

### UC-U3: Start and End Trip
```
[Start] → User approaches reserved vehicle → User sends unlock command
       → System verifies reservation validity → [Decision: Valid?]
           → No: Deny access → [End]
           → Yes: System unlocks vehicle → Trip timer starts
       → User drives vehicle → User parks vehicle in allowed zone
       → User sends end-trip command → System locks vehicle
       → System calculates cost → System charges user → System updates vehicle status → [End]
```

### UC-A1: Manage Vehicle Fleet
```
[Start] → Admin selects fleet management → [Decision: Action?]
       → Add: Admin enters vehicle details → System validates → System registers vehicle → [End]
       → Remove: Admin selects vehicle → System checks active reservations
           → [Decision: Has reservations?]
               → Yes: System warns admin → Admin confirms/cancels
               → No: System removes vehicle → [End]
       → Update: Admin modifies vehicle info → System saves changes → [End]
```

### UC-M2: Update Vehicle Status
```
[Start] → Technician selects vehicle → Technician updates status
       → [Decision: New status?]
           → Charged: System marks available, updates battery level → [End]
           → Under repair: System marks unavailable, notifies admin → [End]
           → Out of service: System removes from map → [End]
```

### UC-U1: Register and Manage Account
```
[Start] → User provides email/password → System validates uniqueness
       → [Decision: Email exists?]
           → Yes: System shows error → [End]
           → No: System creates account → User adds payment method
               → System validates payment → User verified → [End]
```

### UC-A3: Manage Users and Permissions
```
[Start] → Admin searches for user → System displays user details
       → Admin selects action → [Decision: Action?]
           → Disable: System deactivates account, cancels active reservations → [End]
           → Change role: System updates permissions → [End]
           → Delete: System anonymizes data, removes account → [End]
```

---

## 3. Functional Requirements

| ID | Requirement | Priority | Source | Risks | Dependencies |
|----|-------------|----------|--------|-------|--------------|
| FR-01 | The system shall allow users to register with email and password, and verify their identity. | Must | UC-U1 | Identity fraud; invalid emails | None |
| FR-02 | The system shall display available vehicles on an interactive map based on user's location. | Must | UC-U2 | Map service downtime; GPS inaccuracy | FR-01, NFR-04 |
| FR-03 | The system shall allow users to reserve an available vehicle for up to 15 minutes. | Must | UC-U2 | Race conditions (double booking) | FR-01, FR-02 |
| FR-04 | The system shall unlock a vehicle when a valid reservation holder sends an unlock command. | Must | UC-U3 | Communication failure with vehicle IoT | FR-03 |
| FR-05 | The system shall calculate trip cost based on duration and distance, and charge the user's payment method. | Must | UC-U3 | Payment gateway failures; pricing disputes | FR-03, FR-10 |
| FR-06 | The system shall maintain a complete trip history for each user, including date, duration, distance, and cost. | Should | UC-U4 | Data storage growth; GDPR compliance | FR-05 |
| FR-07 | The system shall allow administrators to add, update, and remove vehicles from the fleet. | Must | UC-A1 | Accidental deletion of active vehicles | FR-01 (admin role) |
| FR-08 | The system shall track real-time vehicle status including battery level, location, and availability state. | Must | UC-A2 | IoT connectivity issues; stale data | FR-07 |
| FR-09 | The system shall support role-based access control with at least three roles: admin, user, technician. | Must | UC-A3 | Privilege escalation | FR-01 |
| FR-10 | The system shall allow administrators to configure pricing rules (per-minute rate, per-km rate, minimum charge). | Should | UC-A5 | Complex pricing leading to user confusion | FR-09 |
| FR-11 | The system shall allow maintenance technicians to update vehicle status (charged, under repair, out of service). | Must | UC-M2 | Unauthorized status changes | FR-09 |
| FR-12 | The system shall automatically expire reservations after the configured timeout period. | Must | UC-U2 | Timer synchronization issues | FR-03 |
| FR-13 | The system shall allow users to report vehicle issues with description and optional photo. | Could | UC-U5 | Spam/false reports | FR-01 |
| FR-14 | The system shall generate usage and revenue reports for administrators. | Could | UC-A4 | Report accuracy; performance impact | FR-05, FR-06 |
| FR-15 | The system shall prevent reservations of vehicles with battery level below a configurable threshold. | Should | UC-U2, UC-A2 | Threshold too aggressive reduces availability | FR-08 |

## 4. Non-Functional Requirements

| ID | Requirement | Priority | Source | Risks | Dependencies |
|----|-------------|----------|--------|-------|--------------|
| NFR-01 | The system shall handle at least 10,000 concurrent users with response time under 500ms for API calls. | Must | Scalability needs | Infrastructure cost; load balancing complexity | All FRs |
| NFR-02 | The system shall encrypt all data in transit (TLS 1.3) and at rest (AES-256). | Must | Security/GDPR | Performance overhead; key management | FR-01 |
| NFR-03 | The system shall achieve 99.9% uptime (max ~8.7 hours downtime/year). | Must | Business SLA | Single points of failure; deployment risks | All FRs |
| NFR-04 | The system shall integrate with at least one external map provider (e.g., Google Maps, OpenStreetMap). | Must | UC-U2 | API cost; provider lock-in; rate limits | FR-02 |
| NFR-05 | The system shall comply with GDPR, including right to erasure and data portability. | Must | Legal/Regulatory | Complex data relationships; audit requirements | FR-01, FR-06 |
| NFR-06 | The system shall support horizontal scaling of stateless services. | Should | Scalability | Session management complexity; data consistency | NFR-01 |
| NFR-07 | The system shall provide API documentation conforming to OpenAPI 3.0 specification. | Should | Developer experience | Documentation drift | All API endpoints |

---

## 5. Conflicting and Unclear Requirements

### Conflict 1: Real-time tracking vs. Battery life (FR-08 vs. operational cost)
**Issue:** Frequent GPS/status updates from vehicles drain their batteries faster, reducing available range for users.
**Resolution:** Implement adaptive reporting frequency – vehicles report every 30 seconds when in use, every 5 minutes when idle, and every 30 minutes when in low-power mode. This balances real-time accuracy with battery preservation.

### Conflict 2: Reservation timeout vs. User experience (FR-12 vs. FR-03)
**Issue:** A 15-minute reservation timeout may be too short for users far from the vehicle, but too long if it blocks other users from accessing a scarce vehicle.
**Resolution:** Implement dynamic timeout based on user's distance to vehicle (calculated via map service). Minimum 5 minutes, maximum 20 minutes. Show countdown to user and allow one extension of 5 minutes.

### Conflict 3: Data retention for trip history vs. GDPR right to erasure (FR-06 vs. NFR-05)
**Issue:** Business needs complete trip history for billing disputes and analytics, but GDPR requires deletion of personal data upon request.
**Resolution:** Implement data anonymization rather than deletion. When a user requests erasure, anonymize their trip records (remove PII, keep aggregated statistics). Retain financial records for the legally required period (typically 7 years) with minimal PII.

### Ambiguity 1: "Available vehicle" definition
**Issue:** It's unclear whether "available" means only fully charged vehicles or includes partially charged ones.
**Resolution:** After stakeholder discussion, defined as: A vehicle is "available" if its battery level is above the configurable minimum threshold (default: 20%) AND it is not reserved, in use, or under maintenance.

### Ambiguity 2: Allowed parking zones
**Issue:** Requirements don't specify where users can end trips – anywhere, or only in designated zones?
**Resolution:** After analysis, decided to support both models configurable per city: free-floating (end anywhere within city boundary) and station-based (end only at designated stations). The system will support geofencing to enforce this.
