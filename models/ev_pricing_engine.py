#!/usr/bin/env python3
"""
EV Pricing Engine
Dynamic pricing for EV charging based on grid stress levels,
renewable availability, and time-of-day factors.
"""

from datetime import datetime
from typing import Dict, Optional, List
from enum import Enum

# Import Groq agent if available
try:
    from models.groq_agent import GroqAgenticController
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False


class PricingTier(Enum):
    """EV pricing tiers based on grid conditions."""
    NORMAL = ("NORMAL", 0.12, "Low stress, good renewables")
    ELEVATED = ("ELEVATED", 0.18, "Moderate stress")
    HIGH = ("HIGH", 0.28, "High stress or peak hours")
    CRITICAL = ("CRITICAL", 0.45, "Critical stress, emergency")
    
    def __init__(self, label: str, price: float, description: str):
        self.label = label
        self.price = price
        self.description = description


class EVPricingEngine:
    """
    Dynamic EV pricing engine that adjusts rates based on grid conditions.
    Uses both rule-based logic and Groq AI for edge cases.
    """
    
    # Base prices by tier (USD per kWh)
    BASE_PRICES = {
        PricingTier.NORMAL: 0.12,
        PricingTier.ELEVATED: 0.18,
        PricingTier.HIGH: 0.28,
        PricingTier.CRITICAL: 0.45,
    }
    
    # Multipliers for various factors
    PEAK_HOUR_MULTIPLIER = 1.3
    LOW_RENEWABLE_MULTIPLIER = 1.2
    WEEKEND_DISCOUNT = 0.9
    
    def __init__(self, groq_controller: Optional['GroqAgenticController'] = None):
        """
        Initialize the pricing engine.
        
        Args:
            groq_controller: Optional Groq AI for advanced pricing decisions
        """
        self.groq = groq_controller
        self.current_tier = PricingTier.NORMAL
        self.current_price = self.BASE_PRICES[PricingTier.NORMAL]
        self.pricing_history: List[Dict] = []
        self.last_update = datetime.now()
        
    def calculate_price(
        self,
        grid_stress: float,
        risk_score: float,
        renewable_share: float,
        hour: Optional[int] = None,
        is_weekend: Optional[bool] = None,
        ev_load_mw: float = 0,
        use_ai: bool = True
    ) -> Dict:
        """
        Calculate dynamic EV pricing based on grid conditions.
        
        Args:
            grid_stress: Current grid stress in MW
            risk_score: Risk score (0-100)
            renewable_share: Renewable energy share (0-1)
            hour: Current hour (0-23), defaults to now
            is_weekend: Whether it's weekend, defaults to now
            ev_load_mw: Current EV load in MW
            use_ai: Whether to use Groq AI for pricing
            
        Returns:
            dict with tier, price, and reasoning
        """
        hour = hour if hour is not None else datetime.now().hour
        is_weekend = is_weekend if is_weekend is not None else (datetime.now().weekday() >= 5)
        
        # Determine base tier from risk score
        if risk_score > 90:
            tier = PricingTier.CRITICAL
        elif risk_score > 75:
            tier = PricingTier.HIGH
        elif risk_score > 60 or renewable_share < 0.15:
            tier = PricingTier.ELEVATED
        else:
            tier = PricingTier.NORMAL
        
        # Apply multipliers
        price = self.BASE_PRICES[tier]
        multipliers_applied = []
        
        # Peak hour multiplier (7-10 AM, 5-10 PM)
        if self._is_peak_hour(hour):
            price *= self.PEAK_HOUR_MULTIPLIER
            multipliers_applied.append("peak_hour")
        
        # Low renewable multiplier
        if renewable_share < 0.20:
            price *= self.LOW_RENEWABLE_MULTIPLIER
            multipliers_applied.append("low_renewable")
        
        # Weekend discount
        if is_weekend:
            price *= self.WEEKEND_DISCOUNT
            multipliers_applied.append("weekend_discount")
        
        # Cap at critical price
        price = min(price, self.BASE_PRICES[PricingTier.CRITICAL])
        
        # Use Groq for edge cases if available
        if use_ai and self.groq and self.groq.is_available():
            ai_pricing = self.groq.determine_ev_pricing(
                risk_score,
                {
                    'hour': hour,
                    'renewable_share': renewable_share,
                    'is_peak': self._is_peak_hour(hour),
                    'is_weekend': is_weekend,
                    'ev_load': ev_load_mw
                }
            )
            
            # Blend AI recommendation with rule-based (70% rule, 30% AI)
            ai_price = ai_pricing.get('price_per_kwh', price)
            price = price * 0.7 + ai_price * 0.3
            
            reasoning = f"{tier.description}. AI-assisted adjustment applied."
        else:
            reasoning = self._generate_reasoning(tier, multipliers_applied, risk_score, renewable_share)
        
        # Round to 2 decimal places
        price = round(price, 2)
        
        # Update current state
        self.current_tier = tier
        self.current_price = price
        self.last_update = datetime.now()
        
        # Record in history
        pricing_record = {
            'timestamp': datetime.now().isoformat(),
            'tier': tier.label,
            'price': price,
            'grid_stress': grid_stress,
            'risk_score': risk_score,
            'renewable_share': renewable_share,
            'hour': hour,
            'reasoning': reasoning,
            'multipliers': multipliers_applied
        }
        self.pricing_history.append(pricing_record)
        
        # Keep only last 1000 records
        if len(self.pricing_history) > 1000:
            self.pricing_history = self.pricing_history[-1000:]
        
        return {
            'tier': tier.label,
            'price_per_kwh': price,
            'currency': 'USD',
            'reasoning': reasoning,
            'factors': {
                'risk_score': risk_score,
                'renewable_share': renewable_share,
                'is_peak_hour': self._is_peak_hour(hour),
                'is_weekend': is_weekend
            },
            'multipliers_applied': multipliers_applied,
            'effective_from': datetime.now().isoformat(),
            'estimated_duration_minutes': 30
        }
    
    def get_current_pricing(self) -> Dict:
        """Get current pricing information."""
        return {
            'tier': self.current_tier.label,
            'price_per_kwh': self.current_price,
            'last_updated': self.last_update.isoformat(),
            'currency': 'USD'
        }
    
    def forecast_pricing(
        self,
        current_state: Dict,
        hours_ahead: int = 24
    ) -> List[Dict]:
        """
        Forecast EV pricing for the next N hours.
        
        Args:
            current_state: Current grid state
            hours_ahead: Number of hours to forecast
            
        Returns:
            List of hourly pricing forecasts
        """
        forecasts = []
        base_hour = datetime.now().hour
        base_stress = current_state.get('grid_stress', 50000)
        base_renewable = current_state.get('renewable_share', 0.3)
        
        for i in range(hours_ahead):
            future_hour = (base_hour + i) % 24
            
            # Simulate time-of-day patterns
            if 7 <= future_hour <= 10 or 17 <= future_hour <= 22:
                # Peak hours - higher stress
                stress_factor = 1.15
                renewable_factor = 0.9
            elif 0 <= future_hour <= 5:
                # Night - lower stress
                stress_factor = 0.85
                renewable_factor = 0.5
            else:
                # Normal hours
                stress_factor = 1.0
                renewable_factor = 1.0
            
            forecasted_stress = base_stress * stress_factor
            forecasted_renewable = min(1.0, base_renewable * renewable_factor)
            forecasted_risk = min(100, (forecasted_stress / 73410) * 100)
            
            pricing = self.calculate_price(
                grid_stress=forecasted_stress,
                risk_score=forecasted_risk,
                renewable_share=forecasted_renewable,
                hour=future_hour,
                use_ai=False  # Use rule-based for forecasts
            )
            
            forecasts.append({
                'hour': future_hour,
                'hour_formatted': f"{future_hour:02d}:00",
                **pricing
            })
        
        return forecasts
    
    def get_pricing_history(
        self,
        hours: int = 24,
        aggregate_by_hour: bool = True
    ) -> List[Dict]:
        """
        Get pricing history.
        
        Args:
            hours: Number of hours to look back
            aggregate_by_hour: Whether to aggregate by hour
            
        Returns:
            List of pricing records
        """
        cutoff = datetime.now() - __import__('datetime').timedelta(hours=hours)
        recent = [
            p for p in self.pricing_history
            if datetime.fromisoformat(p['timestamp']) > cutoff
        ]
        
        if not aggregate_by_hour:
            return recent
        
        # Aggregate by hour
        hourly = {}
        for record in recent:
            hour_key = record['hour']
            if hour_key not in hourly:
                hourly[hour_key] = {'prices': [], 'tiers': []}
            hourly[hour_key]['prices'].append(record['price'])
            hourly[hour_key]['tiers'].append(record['tier'])
        
        return [
            {
                'hour': hour,
                'avg_price': sum(data['prices']) / len(data['prices']),
                'min_price': min(data['prices']),
                'max_price': max(data['prices']),
                'most_common_tier': max(set(data['tiers']), key=data['tiers'].count),
                'records_count': len(data['prices'])
            }
            for hour, data in sorted(hourly.items())
        ]
    
    def should_notify_users(self, new_pricing: Dict, old_pricing: Optional[Dict] = None) -> bool:
        """
        Determine if users should be notified of pricing change.
        
        Args:
            new_pricing: New pricing dict
            old_pricing: Previous pricing dict
            
        Returns:
            True if notification should be sent
        """
        if not old_pricing:
            return False
        
        new_tier = new_pricing.get('tier')
        old_tier = old_pricing.get('tier')
        
        # Notify on tier change
        if new_tier != old_tier:
            return True
        
        # Notify on significant price change (>20%)
        new_price = new_pricing.get('price_per_kwh', 0)
        old_price = old_pricing.get('price_per_kwh', 0)
        if old_price > 0 and abs(new_price - old_price) / old_price > 0.20:
            return True
        
        return False
    
    def get_price_recommendations(self, user_type: str = "residential") -> Dict:
        """
        Get charging recommendations based on current pricing.
        
        Args:
            user_type: "residential" or "commercial"
            
        Returns:
            dict with recommendations
        """
        tier = self.current_tier
        
        if tier == PricingTier.NORMAL:
            return {
                'recommendation': 'OPTIMAL',
                'message': 'Great time to charge! Prices are at their lowest.',
                'estimated_savings': 'Up to 70% vs peak hours',
                'best_charging_window': 'Now - prices may rise later'
            }
        elif tier == PricingTier.ELEVATED:
            return {
                'recommendation': 'ACCEPTABLE',
                'message': 'Moderate pricing. Consider delaying non-essential charging.',
                'estimated_savings': '30-40% if you wait for off-peak hours',
                'best_charging_window': 'Late night (11 PM - 6 AM)'
            }
        elif tier == PricingTier.HIGH:
            return {
                'recommendation': 'DELAY',
                'message': 'High prices due to grid stress. Delay charging if possible.',
                'estimated_savings': '50-60% by waiting',
                'best_charging_window': 'After 10 PM or before 7 AM'
            }
        else:  # CRITICAL
            return {
                'recommendation': 'AVOID',
                'message': 'CRITICAL: Grid under severe stress. Charging paused or extremely expensive.',
                'estimated_savings': 'N/A - charging not recommended',
                'best_charging_window': 'Wait for grid stabilization'
            }
    
    def _is_peak_hour(self, hour: int) -> bool:
        """Check if hour is peak time."""
        return (7 <= hour <= 10) or (17 <= hour <= 22)
    
    def _generate_reasoning(
        self,
        tier: PricingTier,
        multipliers: List[str],
        risk_score: float,
        renewable_share: float
    ) -> str:
        """Generate human-readable reasoning for pricing."""
        parts = [tier.description]
        
        if "peak_hour" in multipliers:
            parts.append("Peak hour surcharge applied")
        if "low_renewable" in multipliers:
            parts.append("Low renewable generation")
        if "weekend_discount" in multipliers:
            parts.append("Weekend discount applied")
        
        parts.append(f"Risk: {risk_score:.1f}/100, Renewables: {renewable_share*100:.1f}%")
        
        return ". ".join(parts) + "."


# Convenience function
def create_pricing_engine(groq_api_key: Optional[str] = None) -> EVPricingEngine:
    """
    Create a configured EV pricing engine.
    
    Args:
        groq_api_key: Optional Groq API key for AI-enhanced pricing
        
    Returns:
        Configured EVPricingEngine
    """
    groq = None
    if groq_api_key and GROQ_AVAILABLE:
        groq = GroqAgenticController(api_key=groq_api_key)
    
    return EVPricingEngine(groq_controller=groq)
