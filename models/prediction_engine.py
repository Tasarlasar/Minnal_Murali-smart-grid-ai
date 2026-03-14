#!/usr/bin/env python3
"""
AGSE Prediction Engine
Real-time grid stress prediction and risk assessment
"""

import pandas as pd
import numpy as np
import pickle
import os
from datetime import datetime


class GridStabilityEngine:
    def __init__(self, model_path='models/saved'):
        self.model_path = model_path
        self.load_models()

    def load_models(self):
        with open(f'{self.model_path}/xgb_model.pkl', 'rb') as f:
            self.xgb_model = pickle.load(f)
        with open(f'{self.model_path}/rf_model.pkl', 'rb') as f:
            self.rf_model = pickle.load(f)
        with open(f'{self.model_path}/iso_forest.pkl', 'rb') as f:
            self.iso_forest = pickle.load(f)
        with open(f'{self.model_path}/feature_names.pkl', 'rb') as f:
            self.feature_names = pickle.load(f)

    # ------------------------------------------------------------------
    # Feature builder — maps simulator state → model feature vector
    # ------------------------------------------------------------------
    def build_features(self, state: dict, history: list = None) -> pd.DataFrame:
        """
        Convert a simulator state dict into the 16-feature DataFrame the
        XGBoost model expects.

        Simulator keys          → Model feature names
        solar_generation        → solar
        wind_generation         → wind
        ev_load                 → EV_load
        hour (from state/now)   → hour, is_peak_hour
        timestamp               → day_of_week, month, is_weekend
        history (last steps)    → demand_lag_1h, demand_lag_24h,
                                   demand_rolling_mean_24h,
                                   demand_rolling_std_24h,
                                   solar_change, wind_change
        """
        now = datetime.now()
        hour = int(state.get('hour', now.hour))
        dow = now.weekday()          # 0=Mon … 6=Sun
        month = now.month
        is_weekend = int(dow >= 5)
        is_peak = int(hour in range(7, 10) or hour in range(17, 22))

        demand = float(state.get('grid_demand', 0))
        solar = float(state.get('solar_generation', 0))
        wind = float(state.get('wind_generation', 0))
        ev = float(state.get('ev_load', 0))
        renewable_share = float(state.get('renewable_share', 0))

        # Lag / rolling features — use history if available, else fallback
        if history and len(history) >= 2:
            demands = [h.get('grid_demand', demand) for h in history]
            solars = [h.get('solar_generation', solar) for h in history]
            winds = [h.get('wind_generation', wind) for h in history]

            demand_lag_1h = float(demands[-1]) if len(demands) >= 1 else demand
            demand_lag_24h = float(demands[0]) if len(demands) >= 24 else demand
            rolling_mean = float(np.mean(demands[-24:]))
            rolling_std = float(np.std(demands[-24:])) if len(demands) > 1 else 0.0
            solar_change = abs(solar - float(solars[-1]))
            wind_change = abs(wind - float(winds[-1]))
        else:
            # No history — use current value as best estimate (no change)
            demand_lag_1h = demand
            demand_lag_24h = demand
            rolling_mean = demand
            rolling_std = 0.0
            solar_change = 0.0
            wind_change = 0.0

        row = {
            'grid_demand': demand,
            'solar': solar,
            'wind': wind,
            'EV_load': ev,
            'renewable_share': renewable_share,
            'demand_lag_1h': demand_lag_1h,
            'demand_lag_24h': demand_lag_24h,
            'hour': hour,
            'day_of_week': dow,
            'month': month,
            'is_weekend': is_weekend,
            'demand_rolling_mean_24h': rolling_mean,
            'demand_rolling_std_24h': rolling_std,
            'is_peak_hour': is_peak,
            'solar_change': solar_change,
            'wind_change': wind_change,
        }

        # Ensure column order matches training
        return pd.DataFrame([row])[self.feature_names]

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------
    def predict_grid_stress(self, state: dict, history: list = None) -> float:
        """Predict grid stress using XGBoost with properly built features."""
        features = self.build_features(state, history)
        return float(self.xgb_model.predict(features)[0])

    def calculate_risk_score(self, grid_stress: float, historical_max: float = 73410) -> float:
        """Map grid stress to 0-100 risk score."""
        return float(min(100.0, max(0.0, (grid_stress / historical_max) * 100)))

    def classify_risk_level(self, risk_score: float):
        if risk_score < 60:
            return "LOW", "🟢"
        elif risk_score < 75:
            return "MODERATE", "🟡"
        elif risk_score < 90:
            return "HIGH", "🟠"
        else:
            return "CRITICAL", "🔴"

    def detect_anomaly(self, state: dict, history: list = None) -> bool:
        """Return True if current state is anomalous."""
        features = self.build_features(state, history)
        return bool(self.iso_forest.predict(features)[0] == -1)

    def identify_causes(self, state: dict) -> list:
        """
        Identify primary drivers of grid stress.
        Accepts the raw simulator state dict (uses correct key names).
        """
        causes = []

        renewable_share = float(state.get('renewable_share', 0))
        if renewable_share < 0.15:
            causes.append(("Low Renewable Generation", "HIGH"))

        ev_load = float(state.get('ev_load', state.get('EV_load', 0)))
        if ev_load > 50:
            causes.append(("EV Charging Surge", "HIGH"))

        demand = float(state.get('grid_demand', 0))
        solar = float(state.get('solar_generation', state.get('solar', 0)))
        wind = float(state.get('wind_generation', state.get('wind', 0)))
        net_load = demand - (solar + wind)
        if demand > 0 and net_load / demand > 0.85:
            causes.append(("High Net Load", "HIGH"))

        grid_stress = float(state.get('grid_stress', 0))
        if grid_stress > 60000:
            causes.append(("Demand Spike", "MODERATE"))

        if solar < 1000 and 8 <= int(state.get('hour', 12)) <= 16:
            causes.append(("Solar Generation Drop", "MODERATE"))

        return causes if causes else [("Normal Operation", "LOW")]

    def compute_cause_attribution(self, state: dict, baseline: dict = None) -> list:
        """
        Compute per-driver MW contribution to grid stress vs a baseline.
        Returns list of {cause, delta_mw, direction} sorted by magnitude.

        baseline: a 'normal' reference state. If None, uses median values
                  from training data as the reference.
        """
        # Training data medians as reference baseline
        ref = baseline or {
            'grid_demand':      55092.0,
            'solar_generation': 164.0,
            'wind_generation':  9018.0,
            'ev_load':          30.0,
        }

        demand = float(state.get('grid_demand', ref['grid_demand']))
        solar  = float(state.get('solar_generation', ref['solar_generation']))
        wind   = float(state.get('wind_generation', ref['wind_generation']))
        ev     = float(state.get('ev_load', ref['ev_load']))

        ref_stress = (ref['grid_demand'] - ref['solar_generation'] - ref['wind_generation']) + ref['ev_load']

        # Each driver's isolated contribution vs reference
        demand_effect = (demand - ref['grid_demand'])
        solar_effect  = -(solar - ref['solar_generation'])   # less solar = more stress
        wind_effect   = -(wind  - ref['wind_generation'])    # less wind  = more stress
        ev_effect     =  (ev    - ref['ev_load'])            # more EV    = more stress

        drivers = [
            {'cause': 'Demand Change',    'delta_mw': round(demand_effect, 1)},
            {'cause': 'Solar Drop',       'delta_mw': round(solar_effect,  1)},
            {'cause': 'Wind Variability', 'delta_mw': round(wind_effect,   1)},
            {'cause': 'EV Surge',         'delta_mw': round(ev_effect,     1)},
        ]

        # Only return drivers with meaningful contribution (>50 MW)
        active = [d for d in drivers if abs(d['delta_mw']) > 50]
        active.sort(key=lambda x: abs(x['delta_mw']), reverse=True)

        return active if active else [{'cause': 'Baseline Conditions', 'delta_mw': 0.0}]

    def forecast(self, state: dict, history: list = None, steps: int = 12) -> list:
        """
        Recursively forecast grid stress for the next `steps` steps.
        Each step is ~5 minutes, so steps=12 covers 1 hour.

        Returns list of {step_offset, predicted_stress, risk_score, risk_level}
        """
        predictions = []
        current = dict(state)
        hist = list(history) if history else []

        for i in range(1, steps + 1):
            try:
                predicted_stress = self.predict_grid_stress(current, history=hist)
            except Exception:
                predicted_stress = current.get('grid_stress', 0)

            risk_score = self.calculate_risk_score(predicted_stress)
            risk_level, _ = self.classify_risk_level(risk_score)

            predictions.append({
                'step_offset': i,
                'minutes_ahead': i * 5,
                'predicted_stress': round(predicted_stress, 1),
                'risk_score': round(risk_score, 2),
                'risk_level': risk_level,
            })

            # Advance state for next iteration
            hist.append(current)
            if len(hist) > 24:
                hist = hist[-24:]
            current = dict(current)
            current['grid_stress'] = predicted_stress

        return predictions
