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
        """
        Map grid stress to 0-100 risk score.
        Uses actual p99 from dataset (73,410 MW) as the reference maximum.
        This represents the 99th percentile - only 1% of historical records exceeded this.
        """
        return float(min(100.0, max(0.0, (grid_stress / historical_max) * 100)))

    def classify_risk_level(self, risk_score: float):
        """
        Classify risk level based on dataset percentiles:
        - LOW: < 54% (below median grid_stress of 39,780 MW)
        - MODERATE: 54-80% (median to p95 of 58,791 MW)
        - HIGH: 80-90% (p95 to p99 of 65,756 MW)
        - CRITICAL: > 90% (approaching max of 73,410 MW)
        """
        if risk_score < 54:
            return "LOW", "🟢"
        elif risk_score < 80:
            return "MODERATE", "🟡"
        elif risk_score < 90:
            return "HIGH", "🟠"
        else:
            return "CRITICAL", "🔴"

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
        Each step represents ~5 minutes of real time.

        Advances hour, solar, wind, and demand realistically each step
        using the same time-of-day patterns as the real dataset, so the
        forecast actually diverges from the current state rather than
        repeating the same prediction.
        """
        predictions = []
        current = dict(state)
        hist    = list(history) if history else []

        base_hour   = int(current.get('hour', datetime.now().hour))
        base_demand = float(current.get('grid_demand', 55000))
        base_solar  = float(current.get('solar_generation', 0))
        base_wind   = float(current.get('wind_generation', 9000))

        # Median solar by hour from real dataset (MW)
        _solar_by_hour = {
            0:0, 1:0, 2:0, 3:0, 4:3, 5:652, 6:3334, 7:6897,
            8:10329, 9:12877, 10:14354, 11:14397, 12:13592,
            13:11761, 14:8974, 15:5430, 16:2054, 17:140,
            18:0, 19:0, 20:0, 21:0, 22:0, 23:0,
        }
        # Median demand by hour from real dataset (MW)
        _demand_by_hour = {
            0:43487, 1:43389, 2:44254, 3:46868, 4:52512, 5:59280,
            6:63188, 7:64432, 8:65756, 9:66990, 10:66522, 11:65610,
            12:64266, 13:63094, 14:61706, 15:61342, 16:61218, 17:60985,
            18:59117, 19:56534, 20:53568, 21:50175, 22:46822, 23:44775,
        }

        # Scale factor: user's baseline relative to dataset median
        demand_scale = base_demand / 55092.0
        solar_scale  = base_solar  / max(_solar_by_hour.get(base_hour, 1), 1)

        for i in range(1, steps + 1):
            # Advance time — each step is 5 minutes, 12 steps = 1 hour
            future_hour = (base_hour + i // 12) % 24
            current['hour'] = future_hour

            # Project demand and solar forward using real hourly patterns
            # scaled to the user's baseline
            current['grid_demand']      = _demand_by_hour[future_hour] * demand_scale
            current['solar_generation'] = _solar_by_hour[future_hour]  * solar_scale
            # Wind is relatively flat — keep near baseline with small drift
            current['wind_generation']  = base_wind * (1 + np.random.normal(0, 0.02))

            # Recompute derived fields so XGBoost gets consistent features
            net = current['grid_demand'] - (current['solar_generation'] + current['wind_generation'])
            current['net_load']       = max(0, net)
            current['renewable_share'] = (
                (current['solar_generation'] + current['wind_generation']) / current['grid_demand']
                if current['grid_demand'] > 0 else 0.0
            )

            try:
                predicted_stress = self.predict_grid_stress(current, history=hist)
            except Exception:
                predicted_stress = current.get('grid_stress', 0)

            risk_score = self.calculate_risk_score(predicted_stress)
            risk_level, _ = self.classify_risk_level(risk_score)

            predictions.append({
                'step_offset':      i,
                'minutes_ahead':    i * 5,
                'hour':             future_hour,
                'predicted_stress': round(predicted_stress, 1),
                'risk_score':       round(risk_score, 2),
                'risk_level':       risk_level,
            })

            hist.append(dict(current))
            if len(hist) > 24:
                hist = hist[-24:]
            current['grid_stress'] = predicted_stress

        return predictions
