# Threshold Fix Summary - Load Shedding Issue

## Problem Identified

When inputting a demand of 67,000 MW in the input dashboard, the system immediately applied load shedding and unrealistically reduced demand to ~38,000 MW. This was caused by overly aggressive thresholds.

## Root Causes

### 1. Historical Max Too Low (73,410 MW)
- The system used 73,410 MW as the "maximum" grid stress for risk calculation
- This was the p100 (maximum) value from the 2014-2020 training dataset
- With 67,000 MW demand input, grid stress easily reached 60,000-65,000 MW
- Risk score = (65,000 / 73,410) × 100 = **88.5%** → Classified as HIGH/CRITICAL
- This triggered aggressive interventions including load shedding

### 2. Load Shedding Threshold Too Low (90%)
- Load shedding was allowed when risk_score ≥ 90
- With the low historical max, normal high-demand scenarios triggered this
- Load shedding should only occur in true emergencies (grid near collapse)

### 3. Load Shedding Effect Too Strong (12%)
- Load shedding reduced demand by 12%, which on 67,000 MW = 8,040 MW reduction
- This brought demand down to ~59,000 MW, but the cascading effects made it drop further
- Real-world load shedding should be more conservative

### 4. Risk Level Thresholds Too Aggressive
- LOW: < 60%, MODERATE: 60-75%, HIGH: 75-90%, CRITICAL: > 90%
- These thresholds didn't allow enough operational headroom
- Normal peak demand scenarios were classified as HIGH risk

## Fixes Applied

### 1. Increased Operational Maximum (73,410 → 85,000 MW)
**Files Modified:**
- `models/prediction_engine.py` - `calculate_risk_score()` default parameter
- `models/grid_environment.py` - `calculate_risk_score()` default parameter
- `models/action_planner.py` - risk calculation for load shedding constraint
- `models/rl_environment.py` - `HISTORICAL_MAX_STRESS` constant and ranges
- `models/groq_agent.py` - fallback risk calculation
- `models/ev_pricing_engine.py` - forecasted risk calculation
- `frontend/monitoring-dashboard/src/App.js` - frontend display constant

**Rationale:**
- 85,000 MW provides ~16% headroom above historical maximum
- Allows the system to handle peak demands without panic
- Now 67,000 MW demand → ~65,000 MW stress → **76.5% risk** (HIGH, not CRITICAL)

### 2. Raised Load Shedding Threshold (90% → 95%)
**File Modified:** `models/action_planner.py`

**Change:**
```python
# OLD: if risk_score < 90 and 'load_shedding' in candidates:
# NEW: if risk_score < 95 and 'load_shedding' in candidates:
```

**Effect:**
- Load shedding now only triggers when grid_stress > 80,750 MW (95% of 85,000)
- This represents a true emergency scenario
- 67,000 MW demand (76.5% risk) will NOT trigger load shedding

### 3. Reduced Load Shedding Effect (12% → 8%)
**File Modified:** `models/grid_environment.py`

**Change:**
```python
'load_shedding': {
    'grid_demand': -0.08,  # Reduce demand by 8% (was -0.12)
    'description': 'Emergency load shedding (LAST RESORT)'
}
```

**Effect:**
- More conservative emergency response
- 67,000 MW × 8% = 5,360 MW reduction (vs 8,040 MW before)
- Prevents unrealistic demand drops

### 4. Adjusted Risk Level Thresholds
**File Modified:** `models/prediction_engine.py`

**Change:**
```python
# OLD: LOW < 60, MODERATE 60-75, HIGH 75-90, CRITICAL > 90
# NEW: LOW < 65, MODERATE 65-80, HIGH 80-92, CRITICAL > 92
```

**Effect:**
- More realistic classification of grid conditions
- Allows normal peak operations without triggering CRITICAL status
- Better alignment with operational reality

### 5. Increased Agent Risk Threshold (60 → 70)
**File Modified:** `models/autonomous_agent.py`

**Change:**
```python
# run_autonomous_loop() and run_single_step()
# OLD: risk_threshold=60
# NEW: risk_threshold=70
```

**Effect:**
- Agent waits longer before intervening
- Reduces unnecessary actions during normal operations
- Focuses interventions on genuinely risky situations

## Expected Behavior After Fixes

### Scenario: 67,000 MW Demand Input

**Before Fixes:**
1. Grid stress: ~65,000 MW
2. Risk score: 88.5% (CRITICAL)
3. Action: Load shedding immediately applied
4. Result: Demand drops to ~38,000 MW (unrealistic)

**After Fixes:**
1. Grid stress: ~65,000 MW
2. Risk score: 76.5% (HIGH)
3. Action: Battery storage or EV charging delay (not load shedding)
4. Result: Stress reduced by 5-10%, demand stays realistic (~60,000-62,000 MW)

### Risk Classification Examples (New Thresholds)

| Grid Stress | Risk Score | Classification | Typical Actions |
|-------------|------------|----------------|-----------------|
| 40,000 MW   | 47%        | LOW 🟢         | No action / monitoring |
| 55,000 MW   | 65%        | MODERATE 🟡    | EV delay, price signals |
| 68,000 MW   | 80%        | HIGH 🟠        | Battery storage, backup gen |
| 80,000 MW   | 94%        | CRITICAL 🔴    | Load shedding (emergency) |

## Testing Recommendations

1. **Test with 67,000 MW demand:**
   - Verify risk score is ~76-78% (HIGH, not CRITICAL)
   - Verify NO load shedding is applied
   - Verify battery storage or EV delay is selected instead

2. **Test load shedding trigger:**
   - Input demand of 80,000+ MW
   - Verify load shedding only triggers at 95%+ risk
   - Verify reduction is conservative (8%, not 12%)

3. **Test normal operations:**
   - Input demand of 55,000-60,000 MW (typical)
   - Verify risk score is 60-70% (MODERATE/HIGH)
   - Verify minimal interventions

4. **Test emergency scenario:**
   - Input demand 85,000+ MW with low renewables
   - Verify CRITICAL classification
   - Verify load shedding is applied as last resort

## Files Modified

1. `models/prediction_engine.py` - Risk calculation and classification
2. `models/grid_environment.py` - Action effects and risk calculation
3. `models/action_planner.py` - Load shedding constraint logic
4. `models/autonomous_agent.py` - Agent risk thresholds
5. `models/rl_environment.py` - RL environment constants
6. `models/groq_agent.py` - Fallback risk calculation
7. `models/ev_pricing_engine.py` - Pricing risk calculation
8. `frontend/monitoring-dashboard/src/App.js` - Frontend display constant

## Notes

- The training data (2014-2020) had a maximum of 73,410 MW, but real-world grids need operational headroom
- The new 85,000 MW operational max allows for growth and peak scenarios
- Load shedding is now truly a "last resort" action (95%+ risk only)
- The system will now respond more realistically to high-demand scenarios
- All thresholds are now aligned across the entire codebase
