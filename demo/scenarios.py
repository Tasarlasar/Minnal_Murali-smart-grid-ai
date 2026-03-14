#!/usr/bin/env python3
"""
Demo Scenarios for AGSE Hackathon MVP
Demonstrates autonomous agent handling different grid disturbances
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.prediction_engine import GridStabilityEngine
from models.grid_environment import GridEnvironment
from models.action_planner import ActionPlanner
from models.autonomous_agent import AutonomousAgent
import pandas as pd
from sqlalchemy import create_engine

def load_baseline_state():
    """Load a baseline grid state from database"""
    print("⚠️  Using synthetic high-stress baseline for demo")
    return get_synthetic_baseline()

def get_synthetic_baseline():
    """Create a synthetic baseline state that's closer to instability"""
    return {
        'grid_demand': 68000,  # High demand
        'solar_generation': 3000,  # Very low solar
        'wind_generation': 5000,   # Low wind
        'ev_load': 1000,  # High EV load
        'net_load': 60000,  # Very high net load
        'grid_stress': 61000,  # High stress - should trigger at 78% risk
        'renewable_share': 0.12  # Very low renewable share
    }

def scenario_1_solar_drop():
    """
    Scenario 1: Solar Generation Drop
    Simulates sudden cloud cover reducing solar generation
    """
    print("\n" + "="*80)
    print("SCENARIO 1: SOLAR GENERATION DROP")
    print("="*80)
    print("Situation: Sudden cloud cover reduces solar generation by 80%")
    print("Expected: Agent should activate battery storage or backup generation")
    print()
    
    # Initialize components
    prediction_engine = GridStabilityEngine()
    baseline_state = load_baseline_state()
    environment = GridEnvironment(baseline_state)
    action_planner = ActionPlanner(environment)
    agent = AutonomousAgent(prediction_engine, environment, action_planner)
    
    # Show initial state
    print("📊 INITIAL STATE:")
    print(f"   Grid Demand: {baseline_state['grid_demand']:.0f} MW")
    print(f"   Solar: {baseline_state['solar_generation']:.0f} MW")
    print(f"   Wind: {baseline_state['wind_generation']:.0f} MW")
    print(f"   Grid Stress: {baseline_state['grid_stress']:.0f} MW")
    print(f"   Risk: {environment.calculate_risk_score():.1f}/100")
    print()
    
    # Inject disturbance
    print("⚡ INJECTING DISTURBANCE: Solar generation drops 80%")
    environment.inject_disturbance('solar_drop', magnitude=1.6)
    
    disturbed_state = environment.get_state()
    print(f"   Solar after drop: {disturbed_state['solar_generation']:.0f} MW")
    print(f"   Grid Stress after: {disturbed_state['grid_stress']:.0f} MW")
    print(f"   Risk after: {environment.calculate_risk_score():.1f}/100")
    print()
    
    # Run agent
    result = agent.run_autonomous_loop(max_steps=5, risk_threshold=50)
    
    return result

def scenario_2_ev_surge():
    """
    Scenario 2: EV Charging Surge
    Simulates evening rush hour with many EVs charging simultaneously
    """
    print("\n" + "="*80)
    print("SCENARIO 2: EV CHARGING SURGE")
    print("="*80)
    print("Situation: Evening rush hour, EV charging load triples")
    print("Expected: Agent should delay non-critical EV charging")
    print()
    
    # Initialize components
    prediction_engine = GridStabilityEngine()
    baseline_state = load_baseline_state()
    environment = GridEnvironment(baseline_state)
    action_planner = ActionPlanner(environment)
    agent = AutonomousAgent(prediction_engine, environment, action_planner)
    
    # Show initial state
    print("📊 INITIAL STATE:")
    print(f"   Grid Demand: {baseline_state['grid_demand']:.0f} MW")
    print(f"   EV Load: {baseline_state['ev_load']:.0f} MW")
    print(f"   Grid Stress: {baseline_state['grid_stress']:.0f} MW")
    print(f"   Risk: {environment.calculate_risk_score():.1f}/100")
    print()
    
    # Inject disturbance
    print("⚡ INJECTING DISTURBANCE: EV load triples")
    environment.inject_disturbance('ev_surge', magnitude=2.0)  # Triple the load
    
    disturbed_state = environment.get_state()
    print(f"   EV Load after surge: {disturbed_state['ev_load']:.0f} MW")
    print(f"   Grid Stress after: {disturbed_state['grid_stress']:.0f} MW")
    print(f"   Risk after: {environment.calculate_risk_score():.1f}/100")
    print()
    
    # Run agent
    result = agent.run_autonomous_loop(max_steps=5, risk_threshold=60)
    
    return result

def scenario_3_combined_disturbance():
    """
    Scenario 3: Combined Disturbance
    Simulates multiple simultaneous issues
    """
    print("\n" + "="*80)
    print("SCENARIO 3: COMBINED DISTURBANCE")
    print("="*80)
    print("Situation: Solar drops 30% AND EV load increases 80%")
    print("Expected: Agent should execute multi-action plan")
    print()
    
    # Initialize components
    prediction_engine = GridStabilityEngine()
    baseline_state = load_baseline_state()
    environment = GridEnvironment(baseline_state)
    action_planner = ActionPlanner(environment)
    agent = AutonomousAgent(prediction_engine, environment, action_planner)
    
    # Show initial state
    print("📊 INITIAL STATE:")
    print(f"   Grid Demand: {baseline_state['grid_demand']:.0f} MW")
    print(f"   Solar: {baseline_state['solar_generation']:.0f} MW")
    print(f"   EV Load: {baseline_state['ev_load']:.0f} MW")
    print(f"   Grid Stress: {baseline_state['grid_stress']:.0f} MW")
    print(f"   Risk: {environment.calculate_risk_score():.1f}/100")
    print()
    
    # Inject disturbance
    print("⚡ INJECTING DISTURBANCE: Combined solar drop + EV surge")
    environment.inject_disturbance('combined', magnitude=1.0)
    
    disturbed_state = environment.get_state()
    print(f"   Solar after: {disturbed_state['solar_generation']:.0f} MW")
    print(f"   EV Load after: {disturbed_state['ev_load']:.0f} MW")
    print(f"   Grid Stress after: {disturbed_state['grid_stress']:.0f} MW")
    print(f"   Risk after: {environment.calculate_risk_score():.1f}/100")
    print()
    
    # Run agent
    result = agent.run_autonomous_loop(max_steps=5, risk_threshold=60)
    
    return result

def run_all_scenarios():
    """Run all three demo scenarios"""
    print("\n" + "🤖 " * 20)
    print("AGSE AUTONOMOUS AGENT - DEMO SCENARIOS")
    print("🤖 " * 20)
    
    results = {}
    
    # Scenario 1
    results['scenario_1'] = scenario_1_solar_drop()
    
    # Scenario 2
    results['scenario_2'] = scenario_2_ev_surge()
    
    # Scenario 3
    results['scenario_3'] = scenario_3_combined_disturbance()
    
    # Summary
    print("\n" + "="*80)
    print("SUMMARY OF ALL SCENARIOS")
    print("="*80)
    
    for scenario_name, result in results.items():
        print(f"\n{scenario_name.upper().replace('_', ' ')}:")
        print(f"   Steps taken: {result['steps']}")
        print(f"   Actions executed: {result['actions_taken']}")
        print(f"   Final risk: {result['final_risk']:.1f}/100")
        print(f"   Status: {'✅ SUCCESS' if result['final_risk'] < 60 else '⚠️  NEEDS ATTENTION'}")
    
    return results

if __name__ == "__main__":
    # Run all scenarios
    results = run_all_scenarios()
