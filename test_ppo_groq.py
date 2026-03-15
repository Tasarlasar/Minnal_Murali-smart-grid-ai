#!/usr/bin/env python3
"""
Test script to verify PPO + Groq AI integration is working.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add parent directory to path
parent_dir = Path(__file__).parent
sys.path.insert(0, str(parent_dir))

print("=" * 60)
print("PPO + GROQ INTEGRATION TEST")
print("=" * 60)

# Test 1: PPO Agent Loading
print("\n[TEST 1] Loading PPO Agent...")
try:
    from models.ppo_agent import PPOAgent
    ppo_path = parent_dir / 'models' / 'saved' / 'ppo_policy.pt'
    
    ppo = PPOAgent()
    ppo.load(str(ppo_path))
    
    print(f"✅ PPO Agent loaded successfully!")
    print(f"   - Policy file: {ppo_path}")
    print(f"   - Training steps: {ppo.train_step}")
    print(f"   - Action space: {len(ppo.action_names)} actions")
    print(f"   - Actions: {', '.join(ppo.action_names[:3])}...")
    
    # Test action selection
    from models.grid_environment import GridEnvironment
    env = GridEnvironment()
    obs = env.reset()
    action_idx, log_prob, value = ppo.select_action(obs)
    action_name = ppo.select_action_name(obs)
    
    print(f"   - Test action: {action_name} (idx={action_idx}, log_prob={log_prob:.3f}, value={value:.3f})")
    
except Exception as e:
    print(f"❌ PPO Agent failed: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Groq Agent Loading
print("\n[TEST 2] Loading Groq Agent...")
try:
    from models.groq_agent import GroqAgenticController
    
    groq = GroqAgenticController()
    
    if groq.is_available():
        print(f"✅ Groq Agent connected successfully!")
        print(f"   - Model: {groq.model}")
        print(f"   - Status: Available")
        
        # Test grid analysis
        test_state = {
            'grid_stress': 65000,
            'grid_demand': 60000,
            'solar_generation': 5000,
            'wind_generation': 8000,
            'ev_load': 45,
            'renewable_share': 0.22,
            'hour': 18
        }
        
        print(f"   - Testing analysis...")
        analysis = groq.analyze_grid_state(test_state)
        print(f"   - Risk assessment: {analysis.get('risk_assessment', 'N/A')}")
        print(f"   - Urgency: {analysis.get('urgency', 'N/A')}")
        print(f"   - Recommendations: {len(analysis.get('recommended_actions', []))} actions")
        
    else:
        print(f"⚠️  Groq Agent not available")
        print(f"   - API Key configured: {bool(os.getenv('GROQ_API_KEY'))}")
        print(f"   - Check .env file for GROQ_API_KEY")
        
except Exception as e:
    print(f"❌ Groq Agent failed: {e}")
    import traceback
    traceback.print_exc()

# Test 3: Integrated System Test
print("\n[TEST 3] Testing PPO + Groq Integration in Backend...")
try:
    # Import backend main module
    backend_dir = parent_dir / 'backend'
    sys.path.insert(0, str(backend_dir))
    
    import main as backend_main
    
    ppo_status = "✅ Loaded" if backend_main.ppo_agent else "❌ Not loaded"
    groq_status = "✅ Available" if (hasattr(backend_main, 'groq_controller') and 
                                      backend_main.groq_controller and 
                                      backend_main.groq_controller.is_available()) else "⚠️  Unavailable"
    
    print(f"Backend Components:")
    print(f"   - PPO Agent: {ppo_status}")
    print(f"   - Groq Controller: {groq_status}")
    print(f"   - Prediction Engine: {'✅ Loaded' if backend_main.prediction_engine else '❌ Not loaded'}")
    
    # Check if all components are present
    if backend_main.ppo_agent and backend_main.groq_controller:
        print(f"\n✅ INTEGRATION SUCCESSFUL!")
        print(f"   Both PPO and Groq are ready for agentic AI operations.")
    else:
        print(f"\n⚠️  PARTIAL INTEGRATION")
        print(f"   Some components are missing. Check logs above.")
        
except Exception as e:
    print(f"❌ Backend integration test failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
