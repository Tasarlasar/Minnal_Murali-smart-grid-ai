#!/usr/bin/env python3
"""
PPO Training Pipeline for Grid Stability Control.

Key design decisions:
  1. Episode initialisation is sampled from the REAL dataset distribution.
     The agent trains on states that actually occur in the grid, not random
     noise. This grounds the policy in reality.

  2. XGBoost is used for forward reward shaping — the agent is penalised for
     landing in states the ML model predicts will be high-stress next step.

  3. Disturbances are randomly injected during training so the agent learns
     to handle all scenario types, not just the baseline.

  4. Training runs for N_EPISODES episodes. Each episode starts from a
     randomly sampled real grid state, optionally with a disturbance, and
     runs for up to MAX_STEPS steps.

Usage:
    cd smart-grid-ai
    python -m models.train_rl
"""

import os
import sys
import pickle
import random
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.grid_environment import GridEnvironment
from models.rl_environment   import GridRLEnvironment, ACTION_NAMES
from models.ppo_agent        import PPOAgent

# ── Config ────────────────────────────────────────────────────────────────────
N_EPISODES      = 15000     # full dataset has 50k states — more episodes = better coverage
MAX_STEPS       = 20        # steps per episode
ROLLOUT_STEPS   = 512       # collect this many steps before each PPO update
FORWARD_WEIGHT  = 0.4       # XGBoost reward shaping weight
LOG_INTERVAL    = 500       # print stats every N episodes
SAVE_INTERVAL   = 2000      # checkpoint every N episodes
DISTURBANCE_PROB = 0.6      # probability of injecting a disturbance each episode

DISTURBANCE_TYPES = [
    'solar_drop', 'wind_drop', 'ev_surge',
    'demand_spike', 'combined', 'blackout_risk'
]

MODEL_PATH   = os.path.join(os.path.dirname(__file__), 'saved', 'ppo_policy.pt')
DATASET_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'merged',
                            'smart_grid_master_dataset.csv')


# ── Load real dataset for episode seeding ────────────────────────────────────

def load_dataset_states(path: str):
    """
    Load the full master dataset and convert every row into a grid state dict.
    Uses all available engineered features so episode seeds reflect the real
    temporal patterns in the data (time-of-day, seasonality, lag effects).
    """
    print(f"Loading dataset from {path}...")
    df = pd.read_csv(path)
    print(f"  {len(df):,} rows, {len(df.columns)} columns")

    states = []
    for _, row in df.iterrows():
        demand = float(row['grid_demand'])
        solar  = float(row.get('solar', 0))
        wind   = float(row.get('wind', 0))
        ev     = float(row.get('EV_load', 30))
        hour   = int(row.get('hour', 12))

        net_load    = demand - (solar + wind)
        grid_stress = net_load + ev
        ren_share   = (solar + wind) / demand if demand > 0 else 0.0

        states.append({
            # Core physics
            'grid_demand':      demand,
            'solar_generation': solar,
            'wind_generation':  wind,
            'ev_load':          ev,
            'net_load':         net_load,
            'grid_stress':      grid_stress,
            'renewable_share':  ren_share,
            'hour':             hour,
            # Temporal context — used by XGBoost reward shaping
            'day_of_week':      int(row.get('day_of_week', 0)),
            'month':            int(row.get('month', 1)),
            'is_weekend':       int(row.get('is_weekend', 0)),
            'is_peak_hour':     int(row.get('is_peak_hour', 0)),
            # Lag / rolling features
            'demand_lag_1h':            float(row.get('demand_lag_1h', demand)),
            'demand_lag_24h':           float(row.get('demand_lag_24h', demand)),
            'demand_rolling_mean_24h':  float(row.get('demand_rolling_mean_24h', demand)),
            'demand_rolling_std_24h':   float(row.get('demand_rolling_std_24h', 0)),
            'solar_change':             float(row.get('solar_change', 0)),
            'wind_change':              float(row.get('wind_change', 0)),
        })

    # Filter to states with meaningful stress — trivially easy states
    # (risk < 20%) don't teach the agent anything useful
    stressed = [s for s in states if s['grid_stress'] > 15000]
    skipped  = len(states) - len(stressed)
    print(f"  Using {len(stressed):,} states (stress > 15k MW), skipped {skipped:,} trivial")
    return stressed


def apply_disturbance(state: dict, disturbance_type: str, magnitude: float = 0.7) -> dict:
    """Apply a disturbance to a state dict (mirrors dynamic_simulator logic)."""
    s = dict(state)
    m = min(magnitude, 1.0)

    if disturbance_type == 'solar_drop':
        s['solar_generation'] *= max(0.0, 1 - 0.60 * m)
    elif disturbance_type == 'wind_drop':
        s['wind_generation']  *= max(0.0, 1 - 0.50 * m)
    elif disturbance_type == 'ev_surge':
        s['ev_load']           = min(s['ev_load'] + 30 * m, 75)
    elif disturbance_type == 'demand_spike':
        s['grid_demand']      *= min(1 + 0.12 * m, 1.12)
    elif disturbance_type == 'combined':
        s['solar_generation'] *= max(0.0, 1 - 0.40 * m)
        s['ev_load']           = min(s['ev_load'] + 20 * m, 75)
    elif disturbance_type == 'blackout_risk':
        s['solar_generation'] *= max(0.0, 1 - 0.70 * m)
        s['wind_generation']  *= max(0.0, 1 - 0.50 * m)
        s['ev_load']           = min(s['ev_load'] + 30 * m, 75)
        s['grid_demand']      *= min(1 + 0.10 * m, 1.10)

    net = s['grid_demand'] - (s['solar_generation'] + s['wind_generation'])
    s['net_load']        = net
    s['grid_stress']     = net + s['ev_load']
    s['renewable_share'] = (s['solar_generation'] + s['wind_generation']) / s['grid_demand'] \
                           if s['grid_demand'] > 0 else 0.0
    return s


# ── Training loop ─────────────────────────────────────────────────────────────

def train():
    # Load dataset states
    dataset_states = load_dataset_states(DATASET_PATH)

    # Try to load XGBoost for reward shaping
    pred_engine = None
    try:
        from models.prediction_engine import GridStabilityEngine
        model_dir  = os.path.join(os.path.dirname(__file__), 'saved')
        pred_engine = GridStabilityEngine(model_path=model_dir)
        print("✅ XGBoost loaded for forward reward shaping")
    except Exception as e:
        print(f"⚠️  XGBoost not available, using immediate reward only: {e}")

    # Initialise agent and a dummy environment (will be reset each episode)
    dummy_state = dataset_states[0]
    grid_env    = GridEnvironment(dummy_state)
    rl_env      = GridRLEnvironment(grid_env, pred_engine,
                                    max_steps=MAX_STEPS,
                                    forward_weight=FORWARD_WEIGHT)
    agent       = PPOAgent()

    print(f"\n{'='*60}")
    print(f"PPO TRAINING — {N_EPISODES} episodes, {MAX_STEPS} steps each")
    print(f"State dim: {rl_env.n_obs}  |  Actions: {rl_env.n_actions}")
    print(f"Forward reward weight: {FORWARD_WEIGHT}")
    print(f"{'='*60}\n")

    episode_rewards = []
    episode_lengths = []
    rollout_obs     = 0   # steps collected since last update

    for episode in range(1, N_EPISODES + 1):

        # ── Sample a real grid state as starting point ────────────────────
        base_state = random.choice(dataset_states)

        # Randomly inject a disturbance
        if random.random() < DISTURBANCE_PROB:
            dist_type = random.choice(DISTURBANCE_TYPES)
            magnitude = random.uniform(0.3, 1.0)
            init_state = apply_disturbance(base_state, dist_type, magnitude)
        else:
            init_state = dict(base_state)

        obs = rl_env.reset(initial_state=init_state)

        ep_reward = 0.0
        ep_steps  = 0

        for _ in range(MAX_STEPS):
            action, log_prob, value = agent.select_action(obs)
            next_obs, reward, done, _ = rl_env.step(action)

            agent.buffer.add(obs, action, log_prob, reward, value, done)
            rollout_obs += 1

            obs        = next_obs
            ep_reward += reward
            ep_steps  += 1

            # PPO update when rollout buffer is full
            if rollout_obs >= ROLLOUT_STEPS:
                # Bootstrap value for last state
                with __import__('torch').no_grad():
                    _, last_val = agent.network(
                        __import__('torch').FloatTensor(obs).unsqueeze(0)
                    )
                agent.update(last_value=last_val.item())
                rollout_obs = 0

            if done:
                break

        episode_rewards.append(ep_reward)
        episode_lengths.append(ep_steps)

        # ── Logging ───────────────────────────────────────────────────────
        if episode % LOG_INTERVAL == 0:
            recent_r = np.mean(episode_rewards[-LOG_INTERVAL:])
            recent_l = np.mean(episode_lengths[-LOG_INTERVAL:])
            print(f"Episode {episode:5d}/{N_EPISODES} | "
                  f"Avg reward: {recent_r:+.4f} | "
                  f"Avg length: {recent_l:.1f} | "
                  f"PPO updates: {agent.train_step}")

        # ── Checkpoint ────────────────────────────────────────────────────
        if episode % SAVE_INTERVAL == 0:
            agent.save(MODEL_PATH)

    # Final save
    agent.save(MODEL_PATH)

    # Save training stats
    stats = {
        'episode_rewards': episode_rewards,
        'episode_lengths': episode_lengths,
        'n_episodes':      N_EPISODES,
        'action_names':    ACTION_NAMES,
    }
    stats_path = os.path.join(os.path.dirname(__file__), 'saved', 'rl_training_stats.pkl')
    with open(stats_path, 'wb') as f:
        pickle.dump(stats, f)

    print(f"\n{'='*60}")
    print(f"TRAINING COMPLETE")
    print(f"Final avg reward (last 100): {np.mean(episode_rewards[-100:]):+.4f}")
    print(f"Policy saved → {MODEL_PATH}")
    print(f"{'='*60}")


if __name__ == '__main__':
    train()
