#!/usr/bin/env python3
"""
AGSE Hackathon MVP - Main Entry Point
Autonomous Grid Stability Engine
48-Hour Agentic AI Prototype
"""

import sys
import os
import argparse

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from demo.scenarios import run_all_scenarios, scenario_1_solar_drop, scenario_2_ev_surge, scenario_3_combined_disturbance

def main():
    parser = argparse.ArgumentParser(
        description='AGSE Hackathon MVP - Autonomous Grid Stability Engine'
    )
    
    parser.add_argument(
        '--scenario',
        type=str,
        choices=['all', '1', '2', '3', 'dashboard'],
        default='all',
        help='Which scenario to run (default: all)'
    )
    
    parser.add_argument(
        '--dashboard',
        action='store_true',
        help='Launch interactive dashboard'
    )
    
    args = parser.parse_args()
    
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║     ⚡ AGSE - AUTONOMOUS GRID STABILITY ENGINE ⚡            ║
    ║                                                               ║
    ║              48-Hour Hackathon MVP Prototype                  ║
    ║                                                               ║
    ║  Demonstrating: PERCEPTION → REASONING → PLANNING → ACTION   ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)
    
    if args.dashboard or args.scenario == 'dashboard':
        print("\n🚀 Launching interactive dashboard...")
        print("   Run: streamlit run dashboard/agentic_dashboard.py")
        print("   (Dashboard implementation in progress)")
        return
    
    # Run scenarios
    if args.scenario == 'all':
        print("\n📋 Running all demo scenarios...\n")
        results = run_all_scenarios()
    elif args.scenario == '1':
        print("\n📋 Running Scenario 1: Solar Generation Drop\n")
        results = scenario_1_solar_drop()
    elif args.scenario == '2':
        print("\n📋 Running Scenario 2: EV Charging Surge\n")
        results = scenario_2_ev_surge()
    elif args.scenario == '3':
        print("\n📋 Running Scenario 3: Combined Disturbance\n")
        results = scenario_3_combined_disturbance()
    
    print("\n✅ Demo complete!")
    print("\nNext steps:")
    print("  1. Review the agent's decision-making process above")
    print("  2. Run with different scenarios: python hackathon_mvp.py --scenario 1")
    print("  3. Launch dashboard: streamlit run dashboard/agentic_dashboard.py")
    print("  4. Explore the code in models/ and demo/ directories")

if __name__ == "__main__":
    main()
