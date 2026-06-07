# Testing Plan

## 1. Test Types

### 1.1 Unit Tests
**Scope:** Individual functions and methods in isolation.
**Tools:** pytest, unittest.mock
**Coverage target:** ≥ 80% line coverage for service layer.

**What we test:**
- `ReservationService` – creation, cancellation, expiry logic
- `VehicleService` – availability filtering, status updates, distance calculation
- `BillingService` – cost calculation with various pricing configs
- `TripService` – trip lifecycle, distance calculation
- Model validation (e.g., `Vehicle.is_available` property)

**Example (implemented):**
- `test_create_reservation_success` – verifies reservation is created with correct fields
- `test_create_reservation_low_battery` – verifies business rule enforcement
- `test_cancel_reservation_wrong_user` – verifies authorization check

### 1.2 Integration Tests
**Scope:** Interaction between multiple services.
**Tools:** pytest with real service instances (no mocks).

**What we test:**
- Reservation → Vehicle status synchronization
- Trip start → Reservation completion → Vehicle status change
- Trip end → Billing calculation → Payment processing
- Expiry timer → Vehicle release

**Example (implemented):**
- `test_full_reservation_lifecycle` – create → cancel → re-reserve
- `test_reservation_after_expiry_allows_new_reservation`

### 1.3 API/End-to-End Tests
**Scope:** Full HTTP request/response cycle through the REST API.
**Tools:** pytest + Flask test client, or requests library.

**What we test:**
- All REST endpoints return correct status codes
- Request validation (missing fields → 400)
- Error responses (not found → 404, conflict → 409)
- Full workflow via API: register → search → reserve → start trip → end trip

**Example test plan:**
```python
def test_api_create_reservation(client):
    response = client.post("/api/v1/reservations", json={
        "user_id": "user-001", "vehicle_id": "v-001"
    })
    assert response.status_code == 201
    assert response.json["status"] == "active"
```

### 1.4 Acceptance Tests
**Scope:** Business requirements validation from user perspective.
**Approach:** Scenario-based testing aligned with use cases.

**Scenarios:**
1. As a user, I can find and reserve a nearby vehicle within 30 seconds.
2. As a user, my reservation expires after 15 minutes and I'm notified.
3. As an admin, I can add a vehicle and it appears on the map immediately.
4. As a technician, I can mark a vehicle as charged and it becomes available.
5. As a user, I cannot reserve a vehicle with less than 20% battery.

---

## 2. Test Design Methods

### 2.1 Black-Box Testing
Used for API and acceptance tests where we test behavior without knowledge of internals.

**Techniques applied:**
- **Equivalence partitioning:** Battery levels (0-19% = unavailable, 20-100% = available)
- **Boundary value analysis:** Battery at exactly 20% (edge case), reservation at exactly 15 minutes
- **Decision tables:** Vehicle status × battery level → availability matrix
- **State transition testing:** Vehicle states (Available → Reserved → In Use → Available)

### 2.2 White-Box Testing
Used for unit tests where we have full code visibility.

**Techniques applied:**
- **Statement coverage:** Ensure all code paths in service methods are executed
- **Branch coverage:** Test both branches of every if/else (e.g., vehicle found/not found)
- **Path coverage:** Test all paths through `create_reservation` (success, no vehicle, not available, duplicate)

---

## 3. Quality Assurance Techniques

### 3.1 Static Analysis
- **Linting:** `flake8` or `ruff` for Python style enforcement
- **Type checking:** `mypy` for static type verification
- **Security scanning:** `bandit` for common security issues
- **Dependency audit:** `pip-audit` for known vulnerabilities

### 3.2 CI/CD Pipeline

```yaml
# .github/workflows/ci.yml (conceptual)
stages:
  - lint:        # flake8, mypy, ruff
  - unit-test:   # pytest tests/ -m "not integration"
  - integration: # pytest tests/ -m integration
  - security:    # bandit, pip-audit
  - build:       # Docker image build
  - deploy-staging:
  - e2e-test:    # API tests against staging
  - deploy-prod: # Blue-green deployment
```

### 3.3 Shift-Left Strategy
- **Early testing:** Unit tests written alongside code (TDD where practical)
- **Pre-commit hooks:** Run linting and fast unit tests before commit
- **Code review:** All PRs require review with focus on test coverage
- **Design reviews:** Architecture decisions reviewed before implementation
- **Threat modeling:** Security considerations during design phase

### 3.4 Additional Techniques
- **Code coverage monitoring:** Track coverage trends, fail CI if below threshold
- **Mutation testing:** Use `mutmut` to verify test quality
- **Load testing:** `locust` for API performance under load (NFR-01 validation)
- **Contract testing:** Verify API contracts between services (for future microservice extraction)

---

## 4. Test Environment Strategy

| Environment | Purpose                   | Data                        |
|-------------|---------------------------|-----------------------------|
| Local       | Developer testing         | In-memory, seeded           |
| CI          | Automated pipeline        | Fresh per run               |
| Staging     | Pre-production validation | Anonymized production copy  |
| Production  | Smoke tests only          | Real data (read-only tests) |

---

## 5. Test Priority Matrix

| Component          | Unit      | Integration | E2E       | Priority |
|--------------------|-----------|-------------|-----------|----------|
| ReservationService | ✅ High   | ✅ High     | ✅ High   | Critical |
| VehicleService     | ✅ High   | ✅ Medium   | ✅ Medium | High     |
| BillingService     | ✅ High   | ✅ High     | ✅ Medium | Critical |
| TripService        | ✅ Medium | ✅ High     | ✅ High   | High     |
| API Layer          | ✅ Low    | ✅ Medium   | ✅ High   | Medium   |
| Auth/Permissions   | ✅ High   | ✅ High     | ✅ High   | Critical |
