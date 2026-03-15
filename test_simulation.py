#!/usr/bin/env python3
"""
Test script to start simulation and trigger agent actions
"""

import requests
import time
import json

API_URL = "http://localhost:8000"

def start_simulation():
    """Start the grid simulation with initial parameters"""
    print("🚀 Starting grid simulation...")
    
    params = {
        "grid_demand": 65000,  # High demand to create stress
        "solar_generation": 3000,  # Low solar (cloudy)
        "wind_generation": 7000,   # Moderate wind
        "ev_load": 55,  # High EV load
        "disturbance_type": "solar_drop",  # Start with a disturbance
        "disturbance_magnitude": 1.0,
        "auto_mode": True
    }
    
    response = requests.post(f"{API_URL}/simulation/start", json=params)
    if response.status_code == 200:
        print(f"✅ Simulation started: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"❌ Failed to start: {response.text}")
    return response.status_code == 200

def step_simulation():
    """Advance simulation by one step"""
    response = requests.post(f"{API_URL}/simulation/step")
    if response.status_code == 200:
        data = response.json()
        print(f"\n📊 Step {data.get('time_step')}:")
        print(f"   Grid Stress: {data.get('grid_stress', 0):.0f} MW")
        print(f"   Risk Score: {data.get('risk_score', 0):.1f}")
        print(f"   Risk Level: {data.get('risk_level', 'UNKNOWN')}")
        print(f"   Agent Action: {data.get('agent_action', 'none')}")
        if data.get('agent_action') and data.get('agent_action') != 'no_action':
            print(f"   🎯 Agent Reasoning: {data.get('action_reasoning', '')[:100]}...")
        return data
    else:
        print(f"❌ Step failed: {response.text}")
        return None

def get_pricing():
    """Get current EV pricing"""
    response = requests.get(f"{API_URL}/pricing/current")
    if response.status_code == 200:
        data = response.json()
        print(f"\n💰 EV Pricing: {data.get('tier')} - ${data.get('price_per_kwh')}/kWh")
        return data
    return None

def get_circuit_status():
    """Get circuit topology status"""
    response = requests.get(f"{API_URL}/circuit/status")
    if response.status_code == 200:
        data = response.json()
        stats = data.get('statistics', {})
        print(f"\n⚡ Circuit Status:")
        print(f"   Substations: {stats.get('total_substations')}")
        print(f"   Active Lines: {stats.get('active_lines')}")
        print(f"   Fault Lines: {stats.get('fault_lines')}")
        print(f"   Overloaded: {stats.get('overloaded_lines')}")
        return data
    return None

def simulate_line_fault(line_id="L3"):
    """Simulate a fault on a power line"""
    print(f"\n⚠️  Simulating fault on {line_id}...")
    response = requests.post(f"{API_URL}/circuit/simulate-fault", json={"line_id": line_id})
    if response.status_code == 200:
        data = response.json()
        print(f"   Fault Status: {data.get('status')}")
        print(f"   Affected Substations: {len(data.get('affected_substations', []))}")
        if data.get('auto_routed'):
            print(f"   ✅ Auto-routed: {data.get('routing_plan', {}).get('reasoning', '')}")
        return data
    return None

def get_logs_summary():
    """Get human-readable log summary"""
    response = requests.get(f"{API_URL}/logs/summary")
    if response.status_code == 200:
        data = response.json()
        if 'text' in data:
            print(f"\n📝 Log Summary:\n   {data.get('text', '')}")
        return data
    return None

def main():
    print("="*60)
    print("SMART GRID AGENTIC AI - SIMULATION TEST")
    print("="*60)
    
    # Start simulation
    if not start_simulation():
        print("Failed to start simulation. Exiting.")
        return
    
    # Run several steps
    print("\n" + "="*60)
    print("RUNNING SIMULATION STEPS")
    print("="*60)
    
    for i in range(10):
        data = step_simulation()
        if not data:
            break
        
        # Get pricing every few steps
        if i % 3 == 0:
            get_pricing()
        
        # Check circuit status
        if i % 5 == 0:
            get_circuit_status()
        
        # Simulate a fault at step 5
        if i == 5:
            simulate_line_fault("L3")
        
        time.sleep(2)  # Wait between steps
    
    # Get final summary
    print("\n" + "="*60)
    print("FINAL SUMMARY")
    print("="*60)
    get_logs_summary()
    get_circuit_status()
    
    print("\n✅ Simulation test complete!")
    print(f"View the dashboards at:")
    print(f"  - Monitoring: http://localhost:3001")
    print(f"  - Circuit GUI: http://localhost:3000")

if __name__ == "__main__":
    main()
