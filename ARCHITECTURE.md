
# AGSE System Architecture

```
╔══════════════════════════════════════════════════════════════════════════════════╗
║                          OPERATOR (You)                                          ║
║                                                                                  ║
║   Set baseline conditions          Watch the agent respond                       ║
║   [Demand] [Solar] [Wind] [EV]      [Stress] [Risk] [Actions] [Forecast]        ║
║          │                                        ▲                              ║
║          │  Start (one-time)                      │ WebSocket (live)             ║
╚══════════╪════════════════════════════════════════╪══════════════════════════════╝
           │                                        │
           ▼                                        │
╔══════════════════════════════════════════════════════════════════════════════════╗
║                         SIMULATION ENGINE                                        ║
║                                                                                  ║
║   1. Baseline locked on Start                                                    ║
║   2. Each step:                                                                  ║
║      ┌─────────────────────────────────────────────────────┐                    ║
║      │  Baseline inputs                                     │                    ║
║      │       ↓                                             │                    ║
║      │  Time-of-day offset  ← real hourly patterns         │                    ║
║      │       ↓                                             │                    ║
║      │  Inertia             ← previous state bleeds in     │                    ║
║      │       ↓                                             │                    ║
║      │  Noise               ← weather/load variability     │                    ║
║      │       ↓                                             │                    ║
║      │  Disturbance         ← fires once on step 1 only    │                    ║
║      │       ↓                                             │                    ║
║      │  Clamp to real-data ceilings                        │                    ║
║      │       ↓                                             │                    ║
║      │  grid_stress = (demand − solar − wind) + EV         │                    ║
║      └─────────────────────────────────────────────────────┘                    ║
║                         │                                                        ║
╚═════════════════════════╪════════════════════════════════════════════════════════╝
                          │  current grid state
                          ▼
╔══════════════════════════════════════════════════════════════════════════════════╗
║                         AGENTIC LOOP                                             ║
║                                                                                  ║
║   ┌─────────────┐                                                                ║
║   │  PERCEIVE   │  Read current grid state                                       ║
║   └──────┬──────┘                                                                ║
║          │                                                                       ║
║          ▼                                                                       ║
║   ┌─────────────┐                                                                ║
║   │   REASON    │  XGBoost predicts grid_stress from 16 features                 ║
║   │             │  → risk score 0–100                                            ║
║   │             │  → risk level LOW / MODERATE / HIGH / CRITICAL                 ║
║   │             │  → cause attribution (which driver, how many MW)               ║
║   └──────┬──────┘                                                                ║
║          │                                                                       ║
║          ▼                                                                       ║
║   ┌─────────────┐                                                                ║
║   │    PLAN     │  PPO policy network (trained, not rule-based)                  ║
║   │             │  Input:  normalised 10-feature state vector                    ║
║   │             │  Output: probability distribution over 7 actions               ║
║   │             │  Select: greedy action at inference time                       ║
║   └──────┬──────┘                                                                ║
║          │                                                                       ║
║          ▼                                                                       ║
║   ┌─────────────┐   no_action                                                    ║
║   │    ACT      │   delay_ev_charging        → reduces EV load 15%              ║
║   │             │   activate_battery_storage → reduces grid stress 10%          ║
║   │             │   dynamic_price_signal     → reduces demand 8%                ║
║   │             │   load_shedding            → reduces demand 20%               ║
║   │             │   renewable_dispatch       → increases solar 5%               ║
║   │             │   activate_backup_gen      → reduces grid stress 15%          ║
║   └──────┬──────┘                                                                ║
║          │  agent-modified state fed back into simulator inertia                 ║
╚══════════╪═══════════════════════════════════════════════════════════════════════╝
           │
           ▼
╔══════════════════════════════════════════════════════════════════════════════════╗
║                         FORECAST ENGINE                                          ║
║                                                                                  ║
║   Projects next 12 steps (1 hour) using:                                         ║
║   • Real hourly demand medians from dataset (evening ramp, night valley)         ║
║   • Real hourly solar medians (zero at night, peaks ~14k MW at noon)             ║
║   • XGBoost re-run at each future step with advanced features                    ║
║   → Forecast diverges realistically — not a flat line                            ║
║                                                                                  ║
╚══════════════════════════════════════════════════════════════════════════════════╝
           │
           ▼
╔══════════════════════════════════════════════════════════════════════════════════╗
║                         WHAT THE JURY SEES                                       ║
║                                                                                  ║
║   Monitoring dashboard (live):                                                   ║
║   ┌──────────────┬──────────────┬──────────────┬──────────────┐                 ║
║   │ Grid Status  │ Stability    │ Primary      │ Agent        │                 ║
║   │ STABLE /     │ Score 0–100  │ Cause        │ Action taken │                 ║
║   │ CRITICAL     │ + bar        │ + MW drivers │ + reasoning  │                 ║
║   └──────────────┴──────────────┴──────────────┴──────────────┘                 ║
║   ┌──────────────────────────┬─────────────────┬─────────────┐                  ║
║   │ Actual vs Forecast chart │ Agent decisions │ Cause bars  │                  ║
║   │ (past + 1hr ahead)       │ + options eval  │ per driver  │                  ║
║   └──────────────────────────┴─────────────────┴─────────────┘                  ║
║   ┌──────────────────────────────────────────────────────────┐                  ║
║   │ Supply vs Demand chart   │  Event timeline               │                  ║
║   └──────────────────────────────────────────────────────────┘                  ║
║   ┌──────────────────────────────────────────────────────────┐                  ║
║   │ Raw telemetry table (last 15 steps, colour-coded by risk) │                  ║
║   └──────────────────────────────────────────────────────────┘                  ║
║                                                                                  ║
╚══════════════════════════════════════════════════════════════════════════════════╝


═══════════════════════════════════════════════════════════════════════════════════
HOW THE PPO POLICY WAS TRAINED
═══════════════════════════════════════════════════════════════════════════════════

  Real dataset (50,401 rows)
         │
         │  sample random state each episode
         ▼
  Episode start state  ──── 60% chance: inject disturbance
         │
         │  up to 20 steps
         ▼
  ┌──────────────────────────────────────────────────────┐
  │  Agent observes normalised state (10 features)       │
  │  Actor-Critic network outputs action probabilities   │
  │  Sample action → apply to environment                │
  │  Reward = stress_reduction + XGBoost_forward_penalty │
  │         (immediate)       (forward-looking)          │
  │  Store (state, action, reward, value) in buffer      │
  └──────────────────────────────────────────────────────┘
         │  every 512 steps
         ▼
  PPO update:
    compute GAE advantages
    4 passes over buffer in mini-batches
    clipped surrogate loss (prevents policy changing too fast)
    entropy bonus (keeps exploration alive)
    gradient step

  15,000 episodes × 48,869 real states
  Reward: −0.28 (ep 500) → +0.11 (ep 15,000)
  Episode length: 3.5 steps → 1.3 steps (learns to act decisively)
```
