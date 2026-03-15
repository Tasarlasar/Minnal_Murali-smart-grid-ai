#!/usr/bin/env python3
"""
Dynamic Grid Simulator
Converts user inputs into realistic grid states grounded in training data ranges.

Real data ranges (smart_grid_master_dataset.csv, 50,401 hourly records 2014-2020):
  grid_demand : median 55,092  p5 39,862   p95 70,849   max 77,549  MW
  solar       : median    164  p5      0   p95 20,267   max 32,947  MW
  wind        : median  9,018  p5  1,527   p95 30,592   max 46,064  MW
  EV_load     : median     30  p5      5   p95     70   max     75  MW
  grid_stress : median 39,780  p5 18,149   p95 58,791   max 73,410  MW
"""

import numpy as np
from datetime import datetime
from typing import Dict, List


# Hard ceilings derived from real data (p99 + small buffer)
_CAPS = {
    'demand': 80000,
    'solar':  34000,
    'wind':   48000,
    'ev':        80,   # real max is 75 MW
}

# Noise as fraction of value — kept small so steps are smooth
_NOISE = {
    'demand': 0.015,   # 1.5%
    'solar':  0.10,    # 10%  (weather variability)
    'wind':   0.15,    # 15%  (wind is more volatile)
    'ev':     0.08,    # 8%
}

# Inertia: how much of the previous value carries forward
_INERTIA = {
    'demand': 0.80,
    'solar':  0.75,
    'wind':   0.65,
    'ev':     0.85,
}


class DynamicGridSimulator:

    def __init__(self):
        self.time_step = 0
        self.history: List[Dict] = []
        self.previous_state = None

    # ------------------------------------------------------------------
    def simulate_step(self, user_inputs: Dict, time_of_day: int = None) -> Dict:
        """
        Convert user slider inputs into a realistic grid state.

        Processing order:
          1. Apply time-of-day pattern (additive offset, not a multiplier)
          2. Apply inertia (smooth transition from previous step)
          3. Add small random noise
          4. Apply disturbance (one-shot, called from main.py)
          5. Clamp to real-data ceilings
          6. Derive net_load, grid_stress, renewable_share
        """
        if time_of_day is None:
            time_of_day = datetime.now().hour

        base_demand = float(user_inputs.get('grid_demand', 55000))
        base_solar  = float(user_inputs.get('solar_generation', 5000))
        base_wind   = float(user_inputs.get('wind_generation', 9000))
        base_ev     = float(user_inputs.get('ev_load', 30))

        # 1. Time-of-day offset (additive, bounded)
        demand = self._time_offset(base_demand, time_of_day, 'demand')
        solar  = self._time_offset(base_solar,  time_of_day, 'solar')
        wind   = self._time_offset(base_wind,   time_of_day, 'wind')
        ev     = self._time_offset(base_ev,     time_of_day, 'ev')

        # 2. Inertia
        if self.previous_state:
            demand = self._inertia(demand, self.previous_state['grid_demand'], 'demand')
            solar  = self._inertia(solar,  self.previous_state['solar_generation'], 'solar')
            wind   = self._inertia(wind,   self.previous_state['wind_generation'], 'wind')
            ev     = self._inertia(ev,     self.previous_state['ev_load'], 'ev')

        # 3. Noise
        demand = self._noise(demand, 'demand')
        solar  = self._noise(solar,  'solar')
        wind   = self._noise(wind,   'wind')
        ev     = self._noise(ev,     'ev')

        # 4. Disturbance (one-shot from main.py)
        disturbance = user_inputs.get('disturbance_type')
        magnitude   = float(user_inputs.get('disturbance_magnitude', 1.0))
        if disturbance:
            solar, wind, ev, demand = self._disturbance(
                solar, wind, ev, demand, disturbance, magnitude
            )

        # 5. Clamp to real-data ceilings
        demand = max(30000, min(demand, _CAPS['demand']))
        solar  = max(0,     min(solar,  _CAPS['solar']))
        wind   = max(0,     min(wind,   _CAPS['wind']))
        ev     = max(0,     min(ev,     _CAPS['ev']))

        # 6. Derived values
        net_load        = demand - (solar + wind)
        grid_stress     = net_load + ev
        renewable_share = (solar + wind) / demand if demand > 0 else 0.0

        state = {
            'timestamp':        datetime.now().isoformat(),
            'time_step':        self.time_step,
            'hour':             time_of_day,
            'grid_demand':      round(demand, 1),
            'solar_generation': round(solar, 1),
            'wind_generation':  round(wind, 1),
            'ev_load':          round(ev, 2),
            'net_load':         round(net_load, 1),
            'grid_stress':      round(grid_stress, 1),
            'renewable_share':  round(renewable_share, 4),
            'disturbance_active': disturbance is not None,
        }

        self.previous_state = state.copy()
        self.history.append(state)
        self.time_step += 1
        return state

    # ------------------------------------------------------------------
    def _time_offset(self, base: float, hour: int, param: str) -> float:
        """
        Additive time-of-day adjustment.
        Uses a fixed MW offset so the base value stays in range regardless
        of what the user set — no multiplicative blowup.
        """
        if param == 'demand':
            # Morning ramp +5%, evening peak +10%, night valley -15%
            if 7 <= hour <= 9:
                offset = base * 0.05
            elif 17 <= hour <= 21:
                offset = base * 0.10
            elif 0 <= hour <= 5:
                offset = -base * 0.15
            else:
                offset = 0.0

        elif param == 'solar':
            # Solar only exists between 6-18; sine curve, max at noon
            if 6 <= hour <= 18:
                angle = (hour - 6) / 12 * np.pi
                # Offset is a fraction of base, not a multiplier
                offset = base * (np.sin(angle) - 1.0)   # shifts base down at edges
            else:
                # Night: target is near-zero, but let inertia smooth the transition
                # rather than snapping instantly (which causes a stress spike)
                offset = -base * 0.95   # pull strongly toward zero, inertia does the rest

        elif param == 'wind':
            # Wind slightly higher at night, otherwise flat
            offset = base * 0.05 if 0 <= hour <= 6 else 0.0

        elif param == 'ev':
            # EV peaks in evening, lower during day
            if 18 <= hour <= 23:
                offset = base * 0.40    # +40% in evening
            elif 7 <= hour <= 9:
                offset = base * 0.15    # +15% morning commute
            elif 0 <= hour <= 5:
                offset = -base * 0.30   # -30% overnight
            else:
                offset = 0.0

        else:
            offset = 0.0

        return max(0.0, base + offset)

    def _inertia(self, new: float, old: float, param: str) -> float:
        f = _INERTIA.get(param, 0.80)
        return old * f + new * (1 - f)

    def _noise(self, value: float, param: str) -> float:
        level = _NOISE.get(param, 0.02)
        return max(0.0, value + np.random.normal(0, level * value))

    def _disturbance(self, solar, wind, ev, demand,
                     disturbance_type: str, magnitude: float):
        """
        Apply a one-shot disturbance. Magnitudes are capped at 1.0 internally
        so even magnitude=2.0 from the UI doesn't produce impossible values.
        """
        m = min(magnitude, 1.0)   # cap effective magnitude

        if disturbance_type == 'solar_drop':
            solar  *= max(0.0, 1 - 0.60 * m)

        elif disturbance_type == 'wind_drop':
            wind   *= max(0.0, 1 - 0.50 * m)

        elif disturbance_type == 'ev_surge':
            # EV surge: add up to 30 MW (real-world scale), not a multiplier
            ev = min(ev + 30 * m, _CAPS['ev'])

        elif disturbance_type == 'demand_spike':
            demand *= min(1 + 0.12 * m, 1.12)   # max +12%

        elif disturbance_type == 'combined':
            solar  *= max(0.0, 1 - 0.40 * m)
            ev      = min(ev + 20 * m, _CAPS['ev'])

        elif disturbance_type == 'blackout_risk':
            solar  *= max(0.0, 1 - 0.70 * m)
            wind   *= max(0.0, 1 - 0.50 * m)
            ev      = min(ev + 30 * m, _CAPS['ev'])
            demand *= min(1 + 0.10 * m, 1.10)

        return solar, wind, ev, demand

    # ------------------------------------------------------------------
    def reset(self):
        self.time_step = 0
        self.history = []
        self.previous_state = None

    def get_history(self, last_n: int = None) -> List[Dict]:
        return self.history[-last_n:] if last_n else self.history
