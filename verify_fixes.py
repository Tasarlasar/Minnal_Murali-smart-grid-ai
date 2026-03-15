#!/usr/bin/env python3
"""
Simple verification that PPO fixes are applied
"""

import sys
from pathlib import Path

parent_dir = Path(__file__).parent
sys.path.insert(0, str(parent_dir))

print("=" * 70)
print("PPO THRESHOLD FIXES - VERIFICATION")
print("=" * 70)

# Test 1: Check Action Effects
print("\n[CHECK 1] Action Effects (Should be Conservative)...")
from models.grid_environment import GridEnvironment

test_env = GridEnvironment({
    'grid_demand': 64000,
    'solar_generation': 5000,
    'wind_generation': 9000,
    'ev_load': 40,
})

print("\nAction Effects:")
for action_name, effects in test_env.action_effects.items():
    if action_name == 'description' or action_name == 'no_action':
        continue
    
    effect_str = []
    for param, change in effects.items():
        if param != 'description':
            effect_str.append(f"{param}: {change*100:+.0f}%")
    
    marker = "⚠️ STRONG" if abs(float(effects.get('grid_demand', effects.get('ev_load', effects.get('grid_stress', 0))))) > 0.15 else "✅ OK"
    print(f"  {marker} {action_name:30s} → {', '.join(effect_str)}")

# Verify load shedding is reduced
load_shedding_effect = test_env.action_effects['load_shedding']['grid_demand']
if load_shedding_effect == -0.12:
    print(f"\n✅ Load shedding: REDUCED to -12% (was -20%)")
else:
    print(f"\n❌ Load shedding: STILL at {load_shedding_effect*100:.0f}%")

# Test 2: Check Action Planner Constraint
print("\n[CHECK 2] Load Shedding Constraint...")
print("Constraint: Load shedding ONLY available when risk > 90")

# Create a moderate risk scenario
moderate_state = {
    'grid_demand': 65000,
    'solar_generation': 5000,
    'wind_generation': 8000,
    'ev_load': 45,
}
stress_moderate = moderate_state['grid_demand'] - moderate_state['solar_generation'] - moderate_state['wind_generation'] + moderate_state['ev_load']
risk_moderate = (stress_moderate / 73410.0) * 100

print(f"\nTest Scenario (Moderate Risk):")
print(f"  Grid Stress: {stress_moderate:.0f} MW")
print(f"  Risk Score: {risk_moderate:.1f}/100")

# Check if constraint code is present in action_planner.py
with open(parent_dir / 'models' / 'action_planner.py', 'r') as f:
    content = f.read()
    
if 'CRITICAL CONSTRAINT' in content and 'risk_score < 90' in content:
    print(f"  ✅ Constraint code PRESENT in action_planner.py")
else:
    print(f"  ❌ Constraint code MISSING from action_planner.py")

# Test 3: Check Reward Function
print("\n[CHECK 3] Reward Function Update...")
print("Should penalize unnecessary actions more strongly")

with open(parent_dir / 'models' / 'rl_environment.py', 'r') as f:
    content = f.read()
    
if 'STRONGER penalty' in content and 'imm -= 0.3' in content:
    print(f"  ✅ Stronger penalty (-0.3) APPLIED (was -0.05)")
else:
    print(f"  ❌ Reward function NOT updated properly")

if 'Only reward stress reduction if it was NEEDED' in content or 'risk_before >= 60' in content:
    print(f"  ✅ Conditional reward logic APPLIED")
else:
    print(f"  ⚠️  Conditional reward logic may be missing")

# Summary
print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)

checks = [
    ("Conservative action effects", load_shedding_effect == -0.12),
    ("Load shedding constraint", 'CRITICAL CONSTRAINT' in content),
    ("Stronger penalty for over-acting", 'imm -= 0.3' in open(parent_dir / 'models' / 'rl_environment.py').read()),
]

passed = sum(1 for _, result in checks if result)
total = len(checks)

for check_name, result in checks:
    status = "✅" if result else "❌"
    print(f"{status} {check_name}")

print(f"\nPassed: {passed}/{total} checks")

if passed == total:
    print("\n🎉 ALL FIXES APPLIED SUCCESSFULLY!")
    print("\nExpected Behavior:")
    print("  • Demand changes will be gradual (-4% to -12% max)")
    print("  • Load shedding BLOCKED unless risk > 90")
    print("  • Agent penalized for acting when not needed")
    print("  • No more extreme 64k → 19k drops")
else:
    print("\n⚠️  Some fixes may not have applied correctly.")

print("\n" + "=" * 70)
print("\nTo see full impact, run a simulation and monitor:")
print("  1. Demand stays in realistic ranges (55-65k MW normal)")
print("  2. Load shedding only appears in true emergencies")
print("  3. Actions are more conservative overall")
print("=" * 70)
