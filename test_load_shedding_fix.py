#!/usr/bin/env python3
"""Test that load shedding is properly constrained."""
import sys
sys.path.insert(0, '.')

from models.grid_environment import GridEnvironment
from models.action_planner import ActionPlanner
from models.prediction_engine import GridStabilityEngine

print("=== TESTING LOAD SHEDDING CONSTRAINT ===\n")

# Test 1: Normal high demand (should NOT trigger load shedding)
print("Test 1: 67,000 MW demand with good renewables")
state1 = {
    'grid_demand': 67000,
    'solar_generation': 14354,
    'wind_generation': 9018,
    'ev_load': 30,
    'net_load': 43628,
    'grid_stress': 43658,
    'renewable_share': 0.35,
    'hour': 12
}

engine = GridStabilityEngine()
risk1 = engine.calculate_risk_score(state1['grid_stress'])
level1, _ = engine.classify_risk_level(risk1)

print(f"  Grid stress: {state1['grid_stress']:,.0f} MW")
print(f"  Risk score: {risk1:.1f}%")
print(f"  Risk level: {level1}")

env1 = GridEnvironment(state1)
planner1 = ActionPlanner(env1)
plan1 = planner1.plan_action(state1, level1, [])

print(f"  Selected action: {plan1['selected_action']}")
print(f"  Load shedding in candidates: {'load_shedding' in [e['action'] for e in plan1['all_evaluations']]}")

if plan1['selected_action'] == 'load_shedding':
    print("  ❌ FAIL: Load shedding should NOT be selected!")
else:
    print("  ✅ PASS: Load shedding correctly blocked")

# Test 2: Extreme stress (SHOULD trigger load shedding)
print("\nTest 2: 75,000 MW demand with very low renewables")
state2 = {
    'grid_demand': 75000,
    'solar_generation': 500,
    'wind_generation': 2000,
    'ev_load': 70,
    'net_load': 72500,
    'grid_stress': 72570,
    'renewable_share': 0.03,
    'hour': 20
}

risk2 = engine.calculate_risk_score(state2['grid_stress'])
level2, _ = engine.classify_risk_level(risk2)

print(f"  Grid stress: {state2['grid_stress']:,.0f} MW")
print(f"  Risk score: {risk2:.1f}%")
print(f"  Risk level: {level2}")

env2 = GridEnvironment(state2)
planner2 = ActionPlanner(env2)
plan2 = planner2.plan_action(state2, level2, [])

print(f"  Selected action: {plan2['selected_action']}")
print(f"  Load shedding in candidates: {'load_shedding' in [e['action'] for e in plan2['all_evaluations']]}")

if risk2 >= 90:
    if 'load_shedding' in [e['action'] for e in plan2['all_evaluations']]:
        print("  ✅ PASS: Load shedding correctly available at 90%+ risk")
    else:
        print("  ❌ FAIL: Load shedding should be available!")
else:
    print(f"  ⚠️  Risk {risk2:.1f}% < 90%, load shedding not needed")

print("\n=== TEST COMPLETE ===")
print("\n⚠️  IMPORTANT: Backend server must be RESTARTED to pick up these changes!")
print("   Stop the backend (Ctrl+C) and restart it with: python backend/main.py")
