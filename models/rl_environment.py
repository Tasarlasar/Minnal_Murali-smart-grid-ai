#!/usr/bin/env python3
"""
RL Environment — Gym-compatible wrapper around GridEnvironment.

Observation space : 10 normalized continuous features
Action space      : 7 discrete actions (matches GridEnvironment)

Reward is shaped in two parts:
  1. Immediate  — normalised stress reduction this step
  2. Forward    — XGBoost predicted stress of the resulting state
                  (penalises states the ML model knows are dangerous)

This makes the agent forward-looking: it learns to avoid states that
historically precede high stress, not just react to current stress.
"""

import numpy as np
from copy import deepcopy
from typing import Optional, Tuple, Dict

# ── Constants derived from real dataset (smart_grid_master_dataset.csv) ───────
# Used for normalisation so all features are in [0, 1]
OBS_BOUNDS = {
    'grid_demand':      (31000,  78000),
    'solar_generation': (0,      33000),
    'wind_generation':  (0,      46000),
    'ev_load':          (0,      75),
    'net_load':         (0,      77000),
    'grid_stress':      (0,      73410),
    'renewable_share':  (0,      1.0),
    'hour':             (0,      23),
    'risk_score':       (0,      100),
    'stress_delta':     (-73410, 73410),   # change from previous step
}

HISTORICAL_MAX_STRESS = 73410.0   # p99 from dataset (99th percentile)

# Action index → name (must match GridEnvironment.action_effects keys)
ACTION_NAMES = [
    'no_action',
    'delay_ev_charging',
    'activate_battery_storage',
    'dynamic_price_signal',
    'load_shedding',
    'renewable_dispatch',
    'activate_backup_generation',
]
N_ACTIONS = len(ACTION_NAMES)
N_OBS     = len(OBS_BOUNDS)


def _normalise(value: float, lo: float, hi: float) -> float:
    """Clip and scale value to [0, 1]."""
    return float(np.clip((value - lo) / (hi - lo + 1e-8), 0.0, 1.0))


class GridRLEnvironment:
    """
    Gym-style environment wrapping GridEnvironment.

    Parameters
    ----------
    grid_env : GridEnvironment
        The underlying physics environment.
    prediction_engine : GridStabilityEngine, optional
        XGBoost engine used for forward reward shaping.
        If None, only immediate reward is used.
    max_steps : int
        Episode length cap (prevents infinite episodes).
    forward_weight : float
        Weight of the XGBoost forward penalty in the reward.
        0.0 = pure immediate reward, 1.0 = equal weight.
    """

    def __init__(self, grid_env, prediction_engine=None,
                 max_steps: int = 20, forward_weight: float = 0.4):
        self.env            = grid_env
        self.pred_engine    = prediction_engine
        self.max_steps      = max_steps
        self.forward_weight = forward_weight

        self.step_count     = 0
        self._prev_stress   = 0.0
        self._history       = []   # for XGBoost lag features

    # ── Gym interface ─────────────────────────────────────────────────────────

    def reset(self, initial_state: Optional[Dict] = None) -> np.ndarray:
        """Reset environment. Optionally seed with a specific grid state."""
        if initial_state is not None:
            self.env.initial_state = deepcopy(initial_state)
        self.env.reset()
        self.step_count   = 0
        self._history     = []
        state             = self.env.get_state()
        self._prev_stress = float(state.get('grid_stress', 0))
        return self._obs(state)

    def step(self, action_idx: int) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Take one step.

        Returns
        -------
        obs     : np.ndarray  shape (N_OBS,)
        reward  : float
        done    : bool
        info    : dict
        """
        action_name = ACTION_NAMES[action_idx]
        new_state, _, env_done, info = self.env.step(action_name)

        self.step_count += 1
        self._history.append(deepcopy(new_state))
        if len(self._history) > 24:
            self._history = self._history[-24:]

        reward = self._reward(new_state, info)

        done = env_done or (self.step_count >= self.max_steps)

        self._prev_stress = float(new_state.get('grid_stress', 0))
        return self._obs(new_state), reward, done, info

    @property
    def n_actions(self) -> int:
        return N_ACTIONS

    @property
    def n_obs(self) -> int:
        return N_OBS

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _obs(self, state: Dict) -> np.ndarray:
        """Convert state dict → normalised numpy observation vector."""
        stress      = float(state.get('grid_stress', 0))
        stress_delta = stress - self._prev_stress

        raw = [
            state.get('grid_demand',      55000),
            state.get('solar_generation', 0),
            state.get('wind_generation',  9000),
            state.get('ev_load',          30),
            state.get('net_load',         46000),
            stress,
            state.get('renewable_share',  0),
            state.get('hour',             12),
            (stress / HISTORICAL_MAX_STRESS) * 100,   # risk_score proxy
            stress_delta,
        ]

        keys = list(OBS_BOUNDS.keys())
        obs  = np.array([
            _normalise(v, OBS_BOUNDS[k][0], OBS_BOUNDS[k][1])
            for v, k in zip(raw, keys)
        ], dtype=np.float32)

        return obs

    def _reward(self, new_state: Dict, info: Dict) -> float:
        """
        Shaped reward:
          R = w_imm * immediate_reward + w_fwd * forward_reward

        immediate_reward:
          +0.1 if stress dropped AND was above threshold (normalised by historical max)
          -0.5 if stress rose unnecessarily
          +0.3 bonus for maintaining LOW risk without intervention
          -1.0 penalty for CRITICAL risk
          -0.3 penalty for acting when grid already stable (<60 risk)

        forward_reward (XGBoost):
          -(predicted_stress / historical_max)
          Penalises states the model predicts will be dangerous next step.
        """
        stress_after  = float(new_state.get('grid_stress', 0))
        stress_before = self._prev_stress
        reduction     = stress_before - stress_after

        # Calculate risk levels
        risk_before = (stress_before / HISTORICAL_MAX_STRESS) * 100
        risk_after = (stress_after / HISTORICAL_MAX_STRESS) * 100

        # Only reward stress reduction if it was NEEDED (risk was elevated)
        imm = 0.0
        if risk_before >= 60:  # Only care about reduction when risk is MODERATE+
            imm = reduction / HISTORICAL_MAX_STRESS
        else:
            # Small reward for maintaining stability
            imm = 0.05 if reduction >= 0 else 0.0

        # Risk-level bonuses / penalties
        if risk_after < 60:
            imm += 0.3    # bonus for being in LOW/MODERATE
        if risk_after > 90:
            imm -= 1.0    # hard penalty for CRITICAL

        # STRONGER penalty for unnecessary interventions
        action_name = ACTION_NAMES[info.get('action_idx', 0)] if isinstance(info, dict) else 'no_action'
        if risk_before < 60 and action_name != 'no_action':
            # Significant cost for acting when not needed (encourage efficiency)
            imm -= 0.3  # Increased from -0.05 to make "no_action" more attractive

        # Forward reward via XGBoost
        fwd = 0.0
        if self.pred_engine is not None:
            try:
                predicted = self.pred_engine.predict_grid_stress(
                    new_state, history=self._history
                )
                fwd = -(predicted / HISTORICAL_MAX_STRESS)
            except Exception:
                pass

        w_imm = 1.0 - self.forward_weight
        w_fwd = self.forward_weight

        return float(w_imm * imm + w_fwd * fwd)
