# Software Evolution

## Proposed Changes for Next Development Iteration

### Change 1: Corporate/Fleet User Type

**Description:** Add support for corporate accounts where a company can manage a fleet of reservations for their employees. Corporate users get bulk pricing, centralized billing, and an admin can manage employee access.

**Impact on Architecture:**
- **User Service:** Add `CORPORATE_ADMIN` and `CORPORATE_USER` roles to the role hierarchy.
- **Billing Service:** Add corporate pricing tiers, monthly invoicing instead of per-trip charging, and cost center allocation.
- **New Component:** `CorporateAccountService` to manage company accounts, employee lists, and usage limits.
- **Database:** New tables for `corporate_accounts`, `corporate_memberships`, `corporate_pricing_plans`.

**Impact on Implemented Component (ReservationService):**
- **Moderate impact.** The `create_reservation` method needs to check if the user is a corporate user and apply corporate-specific rules:
  - Corporate users may have higher reservation limits (e.g., 3 simultaneous reservations per company).
  - Reservation validation needs to check corporate account standing (active, within budget).
  - The service interface remains the same, but internal logic adds a corporate validation step.

```python
# Conceptual change in ReservationService
def create_reservation(self, user_id: str, vehicle_id: str) -> Reservation:
    # ... existing checks ...
    # NEW: Check corporate constraints if applicable
    corporate_account = self._corporate_service.get_user_corporate_account(user_id)
    if corporate_account:
        self._validate_corporate_limits(corporate_account, user_id)
    # ... rest of creation logic ...
```

---

### Change 2: Integration with Public Transit API

**Description:** Integrate with the city's public transportation API to offer multimodal trip planning. Users can see how to combine electric vehicle trips with metro/bus/tram for optimal routes.

**Impact on Architecture:**
- **New Component:** `MultimodalRoutingService` that aggregates data from our vehicle availability and external transit APIs.
- **Map Service:** Extended to overlay transit stops and routes alongside available vehicles.
- **API Layer:** New endpoint `GET /api/v1/routes/multimodal?from=X&to=Y` that returns combined routing options.
- **External Integration:** New adapter for city transit API (GTFS format or proprietary).

**Impact on Implemented Component (ReservationService):**
- **No direct impact.** The ReservationService remains unchanged. The multimodal routing service would call `VehicleService.get_nearby_vehicles()` to find vehicles near transit stops, but the reservation flow itself doesn't change. This demonstrates good separation of concerns in the architecture.

---

### Change 3: Dynamic/Surge Pricing Based on Demand

**Description:** Implement dynamic pricing that adjusts rates based on real-time demand, time of day, weather conditions, and vehicle scarcity in an area. Similar to ride-hailing surge pricing.

**Impact on Architecture:**
- **Billing Service:** Major refactoring from static `PricingConfig` to a `DynamicPricingEngine` that considers:
  - Current demand (active reservations / available vehicles ratio)
  - Time of day (rush hour multiplier)
  - Zone-based pricing (city center vs. suburbs)
  - Weather API integration (rain → higher demand)
- **New Component:** `DemandAnalyticsService` that tracks real-time demand metrics.
- **Database:** New tables for pricing zones, demand history, pricing rules.
- **API Layer:** New endpoint to show current pricing before reservation.

**Impact on Implemented Component (ReservationService):**
- **Minor impact.** The reservation creation flow should display the estimated price to the user before confirming. This requires:
  - Adding a `get_price_estimate(vehicle_id, user_id)` call during reservation.
  - Storing the quoted price with the reservation (price lock for the duration of the reservation).
  - The core reservation logic (availability check, locking) remains unchanged.

```python
# Conceptual change in ReservationService
def create_reservation(self, user_id: str, vehicle_id: str) -> Reservation:
    # ... existing availability checks ...
    # NEW: Get and lock price estimate
    price_estimate = self._billing_service.get_dynamic_estimate(vehicle_id)
    reservation.locked_price = price_estimate
    # ... rest of creation logic ...
```

---

## Summary of Impact Analysis

| Change | Architecture Impact | ReservationService Impact | Effort |
|--------|-------------------|--------------------------|--------|
| Corporate Users | Medium (new service, role changes) | Moderate (new validation logic) | Medium |
| Transit Integration | Medium (new service, new API) | None (good separation) | Medium |
| Dynamic Pricing | High (pricing engine rewrite) | Minor (price estimate display) | High |

## Architectural Qualities Supporting Evolution

The current architecture supports these changes well because of:

1. **Service separation:** Each service has a single responsibility, so new features can be added as new services without modifying existing ones (Open/Closed Principle).
2. **Dependency injection:** Services receive their dependencies through constructors, making it easy to swap implementations (e.g., static pricing → dynamic pricing).
3. **Clear interfaces:** Services communicate through well-defined method signatures, so internal changes don't propagate.
4. **Modular monolith:** If any service (e.g., DynamicPricingEngine) becomes complex enough, it can be extracted into a separate microservice without changing the interface.
