#!/usr/bin/env python3
"""
Test simulation with comprehensive logging
"""

import requests
import json
import time

API = 'http://localhost:8000'

def test_simulation():
    print('='*60)
    print('TESTING SIMULATION WITH LOGGING')
    print('='*60)
    
    # Start simulation
    print('\n1. Starting simulation...')
    resp = requests.post(f'{API}/simulation/start', json={
        'grid_demand': 70000,
        'solar_generation': 2000,
        'wind_generation': 5000,
        'ev_load': 60,
        'disturbance_type': 'solar_drop',
        'disturbance_magnitude': 0.8,
        'auto_mode': True
    })
    result = resp.json()
    print(f'   Status: {result.get("status")}')
    
    # Run a few steps
    print('\n2. Running simulation steps...')
    for i in range(5):
        resp = requests.post(f'{API}/simulation/step')
        data = resp.json()
        action = data.get('agent_action', 'none')
        print(f'   Step {i}: Stress={data.get("grid_stress", 0):.0f}MW, Risk={data.get("risk_score", 0):.1f}, Action={action}')
        time.sleep(0.5)
    
    # Simulate a fault
    print('\n3. Simulating line fault on L3...')
    resp = requests.post(f'{API}/circuit/simulate-fault', json={'line_id': 'L3'})
    fault_data = resp.json()
    print(f'   Fault Status: {fault_data.get("status")}')
    print(f'   Auto-routed: {fault_data.get("auto_routed", False)}')
    if fault_data.get('routing_plan'):
        reasoning = fault_data['routing_plan'].get('reasoning', '')
        print(f'   Routing: {reasoning[:100]}...')
    
    # Get logs
    print('\n4. Getting simulation logs...')
    resp = requests.get(f'{API}/logs/events?limit=10')
    logs = resp.json()
    print(f'   Total Events: {logs.get("count", 0)}')
    summary = logs.get('summary', {})
    print(f'   Faults: {summary.get("faults", 0)}, Stabilizations: {summary.get("stabilizations", 0)}')
    
    print('\n   Recent Events:')
    for event in logs.get('events', [])[:5]:
        print(f'   - [{event.get("type")}] {event.get("title")}')
        if event.get('details'):
            if 'fault_line' in event['details']:
                print(f'     Fault: {event["details"]["fault_line"]}, Rerouted: {event["details"].get("rerouted_through", [])}')
            if 'action' in event['details']:
                print(f'     Action: {event["details"]["action"]}, Risk Change: {event["details"].get("risk_change", 0):.2f}')
    
    # Get circuit status
    print('\n5. Getting circuit status...')
    resp = requests.get(f'{API}/circuit/status')
    circuit = resp.json()
    stats = circuit.get('statistics', {})
    print(f'   Substations: {stats.get("total_substations")}')
    print(f'   Active Lines: {stats.get("active_lines")}')
    print(f'   Fault Lines: {stats.get("fault_lines")}')
    print(f'   Overloaded: {stats.get("overloaded_lines")}')
    
    print('\n' + '='*60)
    print('TEST COMPLETE')
    print('='*60)
    print(f'\nView your dashboards:')
    print(f'  - Input Dashboard: http://localhost:3002')
    print(f'  - Monitoring: http://localhost:3001')
    print(f'  - Circuit GUI: http://localhost:3003')

if __name__ == '__main__':
    test_simulation()
