"""Billing Service - handles cost calculation and payment processing."""

from src.models import Trip, PricingConfig


class BillingService:
    """Service for calculating trip costs and processing payments."""

    def __init__(self, pricing_config: PricingConfig = None):
        self._pricing = pricing_config or PricingConfig()

    def calculate_trip_cost(self, trip: Trip) -> float:
        """
        Calculate the cost of a completed trip.
        
        Formula: unlock_fee + max(per_minute * duration + per_km * distance, minimum_charge)
        """
        if trip.end_time is None:
            return 0.0

        duration_minutes = (trip.end_time - trip.start_time).total_seconds() / 60.0
        distance_km = trip.distance_km

        time_cost = self._pricing.per_minute_rate * duration_minutes
        distance_cost = self._pricing.per_km_rate * distance_km
        base_cost = time_cost + distance_cost

        total = self._pricing.unlock_fee + max(base_cost, self._pricing.minimum_charge)
        total = round(total, 2)

        print(f"[BillingService] Trip {trip.id} cost breakdown:")
        print(f"  Unlock fee: €{self._pricing.unlock_fee:.2f}")
        print(f"  Time ({duration_minutes:.1f} min × €{self._pricing.per_minute_rate}): "
              f"€{time_cost:.2f}")
        print(f"  Distance ({distance_km:.1f} km × €{self._pricing.per_km_rate}): "
              f"€{distance_cost:.2f}")
        print(f"  Total: €{total:.2f}")

        return total

    def process_payment(self, user_id: str, amount: float) -> bool:
        """
        Process payment for a user.
        In production, this would integrate with a payment gateway (e.g., Stripe).
        """
        print(f"[PaymentGateway] Processing payment of €{amount:.2f} for user {user_id}...")
        print(f"[PaymentGateway] Payment successful.")
        return True

    @property
    def pricing(self) -> PricingConfig:
        return self._pricing

    @pricing.setter
    def pricing(self, config: PricingConfig):
        self._pricing = config
        print(f"[BillingService] Pricing updated: "
              f"€{config.per_minute_rate}/min, €{config.per_km_rate}/km, "
              f"min €{config.minimum_charge}, unlock €{config.unlock_fee}")
