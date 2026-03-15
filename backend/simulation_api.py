#!/usr/bin/env python3
"""
Simulation API
Generates simulated live data streams for testing the agentic AI system.
The simulation responds to agent actions - if the agent stabilizes the grid,
the data stream reflects this improvement.
"""

import asyncio
import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, AsyncGenerator
from dataclasses import dataclass, field

import numpy as np


@dataclass
class SimulationParameters:
    """Parameters for the simulation."""
    base_stress: float = 50000  # MW
    renewable_percentage: float = 0.3
    ev_load_mw: float = 40
    disturbance_frequency: str = "medium"  # low, medium, high
    volatility: float = 0.15
    grid_demand: float = 55000
    solar_generation: float = 5000
    wind_generation: float = 9000
    
    # Derived parameters
    @property
    def disturbance_probability(self) -> float:
        """Probability of disturbance per step based on frequency."""
        return {"low": 0.05, "medium": 0.15, "high": 0.30}[self.disturbance_frequency]


@dataclass
class SimulationState:
    """Current state of the simulation."""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    grid_stress: float = 50000
    risk_score: float = 68.0
    renewable_share: float = 0.3
    ev_load: float = 40.0
    grid_demand: float = 55000
    solar_generation: float = 5000
    wind_generation: float = 9000
    net_load: float = 41000
    pricing_tier: str = "NORMAL"
    pricing_per_kwh: float = 0.12
    circuit_status: Dict = field(default_factory=dict)
    disturbance_active: bool = False
    disturbance_type: Optional[str] = None
    agent_action: Optional[str] = None
    stability_score: float = 32.0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "timestamp": self.timestamp,
            "grid_stress": round(self.grid_stress, 1),
            "risk_score": round(self.risk_score, 2),
            "renewable_share": round(self.renewable_share, 4),
            "ev_load": round(self.ev_load, 2),
            "grid_demand": round(self.grid_demand, 1),
            "solar_generation": round(self.solar_generation, 1),
            "wind_generation": round(self.wind_generation, 1),
            "net_load": round(self.net_load, 1),
            "pricing_tier": self.pricing_tier,
            "pricing_per_kwh": self.pricing_per_kwh,
            "circuit_status": self.circuit_status,
            "disturbance_active": self.disturbance_active,
            "disturbance_type": self.disturbance_type,
            "agent_action": self.agent_action,
            "stability_score": round(self.stability_score, 2),
        }


class SimulationDataGenerator:
    """
    Generates simulated grid data streams.
    The simulation responds to agent interventions - when the agent
    takes actions to stabilize the grid, the data reflects improvements.
    """
    
    # Time-of-day demand multipliers
    DEMAND_BY_HOUR = {
        0: 0.79, 1: 0.78, 2: 0.80, 3: 0.84, 4: 0.94, 5: 1.06,
        6: 1.13, 7: 1.15, 8: 1.17, 9: 1.19, 10: 1.18, 11: 1.16,
        12: 1.14, 13: 1.12, 14: 1.10, 15: 1.09, 16: 1.09, 17: 1.08,
        18: 1.05, 19: 1.00, 20: 0.95, 21: 0.89, 22: 0.83, 23: 0.80
    }
    
    # Solar generation by hour (normalized)
    SOLAR_BY_HOUR = {
        0: 0, 1: 0, 2: 0, 3: 0, 4: 0.02, 5: 0.15,
        6: 0.35, 7: 0.55, 8: 0.70, 9: 0.82, 10: 0.90, 11: 0.95,
        12: 1.00, 13: 0.95, 14: 0.85, 15: 0.70, 16: 0.50, 17: 0.30,
        18: 0.10, 19: 0, 20: 0, 21: 0, 22: 0, 23: 0
    }
    
    # Wind is more variable but generally higher at night
    WIND_BY_HOUR = {
        0: 1.2, 1: 1.25, 2: 1.3, 3: 1.25, 4: 1.15, 5: 1.05,
        6: 0.95, 7: 0.85, 8: 0.80, 9: 0.75, 10: 0.70, 11: 0.65,
        12: 0.60, 13: 0.65, 14: 0.70, 15: 0.75, 16: 0.80, 17: 0.85,
        18: 0.95, 19: 1.05, 20: 1.1, 21: 1.15, 22: 1.2, 23: 1.2
    }
    
    def __init__(self, params: Optional[SimulationParameters] = None):
        """
        Initialize simulation generator.
        
        Args:
            params: SimulationParameters or None for defaults
        """
        self.params = params or SimulationParameters()
        self.state = SimulationState()
        self._initialize_state()
        
        self.step_count = 0
        self.agent_interventions: List[Dict] = []
        self.is_running = False
        self._target_stress: Optional[float] = None  # Target stress after agent action
        self._stress_transition_steps = 0
        
    def _initialize_state(self):
        """Initialize simulation state from parameters."""
        hour = datetime.now().hour
        
        self.state.grid_demand = self.params.grid_demand * self.DEMAND_BY_HOUR.get(hour, 1.0)
        self.state.solar_generation = self.params.solar_generation * self.SOLAR_BY_HOUR.get(hour, 0)
        self.state.wind_generation = self.params.wind_generation * self.WIND_BY_HOUR.get(hour, 1.0)
        self.state.ev_load = self.params.ev_load_mw
        
        self._recalculate_derived_values()
        
    def _recalculate_derived_values(self):
        """Recalculate derived state values."""
        # Net load
        renewable_total = self.state.solar_generation + self.state.wind_generation
        self.state.net_load = self.state.grid_demand - renewable_total
        
        # Grid stress
        self.state.grid_stress = self.state.net_load + self.state.ev_load
        
        # Renewable share
        if self.state.grid_demand > 0:
            self.state.renewable_share = renewable_total / self.state.grid_demand
        else:
            self.state.renewable_share = 0
        
        # Risk score (0-100)
        self.state.risk_score = min(100, (self.state.grid_stress / 73410) * 100)
        
        # Stability score (inverse of risk)
        self.state.stability_score = 100 - self.state.risk_score
        
        # Pricing tier
        self.state.pricing_tier = self._determine_pricing_tier()
        self.state.pricing_per_kwh = self._get_price_for_tier(self.state.pricing_tier)
        
    def _determine_pricing_tier(self) -> str:
        """Determine pricing tier based on conditions."""
        if self.state.risk_score > 90:
            return "CRITICAL"
        elif self.state.risk_score > 75:
            return "HIGH"
        elif self.state.risk_score > 60 or self.state.renewable_share < 0.15:
            return "ELEVATED"
        return "NORMAL"
    
    def _get_price_for_tier(self, tier: str) -> float:
        """Get price for pricing tier."""
        prices = {"NORMAL": 0.12, "ELEVATED": 0.18, "HIGH": 0.28, "CRITICAL": 0.45}
        return prices.get(tier, 0.12)
    
    def set_parameters(self, params: SimulationParameters):
        """Update simulation parameters."""
        self.params = params
        self._initialize_state()
        
    def inject_agent_action(self, action: str, effectiveness: float = 0.8):
        """
        Inject an agent action that affects the simulation.
        The simulation will gradually move toward the target state.
        
        Args:
            action: Action taken by agent
            effectiveness: How effective the action is (0-1)
        """
        self.agent_interventions.append({
            "step": self.step_count,
            "action": action,
            "timestamp": datetime.now().isoformat(),
            "effectiveness": effectiveness
        })
        
        # Calculate target stress based on action
        current_stress = self.state.grid_stress
        
        action_effects = {
            "delay_ev_charging": -self.state.ev_load * 0.15 * effectiveness,
            "activate_battery_storage": -current_stress * 0.10 * effectiveness,
            "dynamic_price_signal": -current_stress * 0.08 * effectiveness,
            "load_shedding": -current_stress * 0.08 * effectiveness,
            "renewable_dispatch": -current_stress * 0.05 * effectiveness,
            "activate_backup_generation": -current_stress * 0.15 * effectiveness,
            "no_action": 0
        }
        
        stress_reduction = action_effects.get(action, 0)
        self._target_stress = max(30000, current_stress + stress_reduction)
        self._stress_transition_steps = 5  # Transition over 5 steps
        
        self.state.agent_action = action
        
    def step(self) -> SimulationState:
        """
        Advance simulation by one step (5 minutes).
        
        Returns:
            Updated SimulationState
        """
        self.step_count += 1
        hour = (datetime.now().hour + self.step_count // 12) % 24
        
        # Apply time-of-day patterns
        demand_multiplier = self.DEMAND_BY_HOUR.get(hour, 1.0)
        solar_multiplier = self.SOLAR_BY_HOUR.get(hour, 0)
        wind_multiplier = self.WIND_BY_HOUR.get(hour, 1.0)
        
        # Update base values with noise
        noise_factor = 1 + random.gauss(0, self.params.volatility)
        
        self.state.grid_demand = self.params.grid_demand * demand_multiplier * noise_factor
        self.state.solar_generation = self.params.solar_generation * solar_multiplier * noise_factor
        self.state.wind_generation = self.params.wind_generation * wind_multiplier * noise_factor
        
        # EV load with some variation
        ev_variation = 1 + random.gauss(0, 0.05)
        self.state.ev_load = self.params.ev_load_mw * ev_variation
        
        # Check for random disturbance
        if random.random() < self.params.disturbance_probability:
            self._inject_disturbance()
        else:
            self.state.disturbance_active = False
            self.state.disturbance_type = None
        
        # Apply agent action effects (gradual transition)
        if self._target_stress is not None and self._stress_transition_steps > 0:
            current = self.state.grid_stress
            diff = self._target_stress - current
            step_adjustment = diff / self._stress_transition_steps
            
            # Apply partial adjustment to demand to simulate effect
            self.state.grid_demand -= step_adjustment * 0.5
            
            self._stress_transition_steps -= 1
            if self._stress_transition_steps == 0:
                self._target_stress = None
                self.state.agent_action = None
        
        # Recalculate all derived values
        self._recalculate_derived_values()
        
        # Update timestamp
        self.state.timestamp = (datetime.now() + timedelta(minutes=5 * self.step_count)).isoformat()
        
        return self.state
    
    def _inject_disturbance(self):
        """Inject a random disturbance into the simulation."""
        disturbance_types = ["solar_drop", "wind_drop", "ev_surge", "demand_spike"]
        disturbance = random.choice(disturbance_types)
        
        magnitude = random.uniform(0.5, 1.0)
        
        if disturbance == "solar_drop":
            self.state.solar_generation *= (1 - 0.5 * magnitude)
        elif disturbance == "wind_drop":
            self.state.wind_generation *= (1 - 0.4 * magnitude)
        elif disturbance == "ev_surge":
            self.state.ev_load += 20 * magnitude
        elif disturbance == "demand_spike":
            self.state.grid_demand *= (1 + 0.1 * magnitude)
        
        self.state.disturbance_active = True
        self.state.disturbance_type = disturbance
    
    async def stream(
        self,
        interval_seconds: float = 5.0
    ) -> AsyncGenerator[str, None]:
        """
        Generate a stream of simulation data.
        
        Args:
            interval_seconds: Seconds between each data point
            
        Yields:
            JSON strings of simulation state
        """
        self.is_running = True
        
        while self.is_running:
            state = self.step()
            yield f"data: {json.dumps(state.to_dict())}\n\n"
            await asyncio.sleep(interval_seconds)
    
    def get_current_state(self) -> Dict:
        """Get current simulation state."""
        return self.state.to_dict()
    
    def get_status(self) -> Dict:
        """Get simulation status."""
        return {
            "is_running": self.is_running,
            "step_count": self.step_count,
            "parameters": {
                "base_stress": self.params.base_stress,
                "renewable_percentage": self.params.renewable_percentage,
                "ev_load_mw": self.params.ev_load_mw,
                "disturbance_frequency": self.params.disturbance_frequency,
                "volatility": self.params.volatility
            },
            "intervention_count": len(self.agent_interventions),
            "recent_interventions": self.agent_interventions[-5:]
        }
    
    def reset(self):
        """Reset simulation to initial state."""
        self.step_count = 0
        self.agent_interventions = []
        self._target_stress = None
        self._stress_transition_steps = 0
        self.state = SimulationState()
        self._initialize_state()
    
    def stop(self):
        """Stop the simulation stream."""
        self.is_running = False


# Global simulation instance (for stateful operations)
_simulation_instance: Optional[SimulationDataGenerator] = None


def get_simulation() -> SimulationDataGenerator:
    """Get or create global simulation instance."""
    global _simulation_instance
    if _simulation_instance is None:
        _simulation_instance = SimulationDataGenerator()
    return _simulation_instance


def create_simulation(params: Optional[Dict] = None) -> SimulationDataGenerator:
    """
    Create a new simulation with given parameters.
    
    Args:
        params: Dict with simulation parameters or None for defaults
        
    Returns:
        Configured SimulationDataGenerator
    """
    global _simulation_instance
    
    if params:
        sim_params = SimulationParameters(
            base_stress=params.get('base_stress', 50000),
            renewable_percentage=params.get('renewable_percentage', 0.3),
            ev_load_mw=params.get('ev_load_mw', 40),
            disturbance_frequency=params.get('disturbance_frequency', 'medium'),
            volatility=params.get('volatility', 0.15),
            grid_demand=params.get('grid_demand', 55000),
            solar_generation=params.get('solar_generation', 5000),
            wind_generation=params.get('wind_generation', 9000)
        )
    else:
        sim_params = SimulationParameters()
    
    _simulation_instance = SimulationDataGenerator(sim_params)
    return _simulation_instance


# Example usage and testing
if __name__ == "__main__":
    # Create simulation
    sim = create_simulation({
        "base_stress": 60000,
        "renewable_percentage": 0.25,
        "ev_load_mw": 50,
        "disturbance_frequency": "high"
    })
    
    print("Initial state:")
    print(json.dumps(sim.get_current_state(), indent=2))
    
    print("\n--- Running 10 steps ---")
    for i in range(10):
        state = sim.step()
        print(f"Step {i+1}: Stress={state.grid_stress:.0f} MW, Risk={state.risk_score:.1f}, Tier={state.pricing_tier}")
        
        # Simulate agent intervention at step 5
        if i == 4:
            print("  -> Agent action: activate_battery_storage")
            sim.inject_agent_action("activate_battery_storage", effectiveness=0.8)
    
    print("\nFinal status:")
    print(json.dumps(sim.get_status(), indent=2))
