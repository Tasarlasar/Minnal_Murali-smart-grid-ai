#!/usr/bin/env python3
"""
Autonomous Agent
Implements the complete agentic loop: PERCEPTION → REASONING → PLANNING → ACTION

Decision-making priority:
  1. PPO policy (learned) — used when a trained policy exists at models/saved/ppo_policy.pt
  2. Rule-based ActionPlanner — fallback when policy is not yet trained

This means the system is immediately functional out of the box, and becomes
genuinely agentic once train_rl.py has been run.
"""

import os
import time
from typing import Dict, List, Tuple
from collections import deque
import numpy as np

_PPO_MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved', 'ppo_policy.pt')


def _load_ppo_agent():
    """Try to load the trained PPO policy. Returns None if not available."""
    if not os.path.exists(_PPO_MODEL_PATH):
        return None
    try:
        from models.ppo_agent import PPOAgent
        agent = PPOAgent()
        agent.load(_PPO_MODEL_PATH)
        return agent
    except Exception as e:
        print(f"⚠️  Could not load PPO policy: {e}")
        return None


class AutonomousAgent:
    """
    Autonomous agent that monitors grid, predicts instability,
    plans actions, and executes them autonomously
    """
    
    def __init__(self, prediction_engine, environment, action_planner, ppo_agent=None):
        self.prediction_engine = prediction_engine
        self.environment       = environment
        self.action_planner    = action_planner

        self.perception = PerceptionModule()
        self.memory     = MemoryModule(max_size=100)
        self.reasoning  = ReasoningModule(prediction_engine)
        self.planning   = PlanningModule(action_planner)
        self.execution  = ExecutionModule(environment)

        self.is_running         = False
        self.step_count         = 0
        self.total_actions_taken = 0
        self.performance_log    = []

        # Accept a pre-loaded PPO agent to avoid disk I/O on every step
        self._ppo = ppo_agent
    
    def run_autonomous_loop(self, max_steps=10, risk_threshold=54):
        """
        Run the autonomous agent loop
        
        Args:
            max_steps: int, maximum number of steps to run
            risk_threshold: float, risk score threshold for taking action
            
        Returns:
            dict with loop results
        """
        self.is_running = True
        self.step_count = 0
        
        print("🤖 AUTONOMOUS AGENT STARTING...")
        print("=" * 60)
        
        while self.is_running and self.step_count < max_steps:
            print(f"\n📍 STEP {self.step_count + 1}/{max_steps}")
            print("-" * 60)
            
            # 1. PERCEPTION: Observe environment
            state = self.perception.observe(self.environment)
            print(f"👁️  PERCEPTION: Grid stress = {state['grid_stress']:.0f} MW")
            
            # 2. MEMORY: Store state
            self.memory.store(state)
            
            # 3. REASONING: Predict and diagnose
            reasoning_result = self.reasoning.analyze(state)
            risk_score = reasoning_result['risk_score']
            risk_level = reasoning_result['risk_level']
            causes = reasoning_result['causes']
            
            print(f"🧠 REASONING: Risk = {risk_score:.1f}/100 ({risk_level})")
            print(f"   Causes: {[c[0] for c in causes]}")
            
            # 4. DECISION: Should we act?
            if risk_score < risk_threshold:
                print(f"✅ DECISION: Risk below threshold ({risk_threshold}), monitoring only")
                action_result = {'action': 'no_action', 'reasoning': 'Grid stable'}
            else:
                # 5. PLANNING: Plan best action
                print(f"⚠️  DECISION: Risk above threshold, planning action...")
                plan = self.planning.plan(state, risk_level, causes)
                
                print(f"📋 PLANNING: Selected '{plan['selected_action']}'")
                print(f"   Expected reduction: {plan['stress_reduction']:.0f} MW")
                print(f"   Reasoning: {plan['reasoning']}")
                
                # 6. EXECUTION: Execute action
                action_result = self.execution.execute(plan['selected_action'])
                
                print(f"⚡ EXECUTION: Action executed")
                print(f"   Stress before: {action_result['stress_before']:.0f} MW")
                print(f"   Stress after: {action_result['stress_after']:.0f} MW")
                print(f"   Reduction: {action_result['stress_reduction']:.0f} MW")
                
                self.total_actions_taken += 1
            
            # Log performance
            self.performance_log.append({
                'step': self.step_count,
                'risk_score': risk_score,
                'risk_level': risk_level,
                'action': action_result['action'],
                'stress_before': state['grid_stress'],
                'stress_after': self.environment.get_state()['grid_stress']
            })
            
            self.step_count += 1
            
            # Check if done
            if self.environment._check_done():
                final_risk = self.environment.calculate_risk_score()
                if final_risk < 50:
                    print(f"\n✅ SUCCESS: Grid stabilized (risk = {final_risk:.1f})")
                else:
                    print(f"\n❌ FAILURE: Grid critically unstable (risk = {final_risk:.1f})")
                self.is_running = False
        
        print("\n" + "=" * 60)
        print(f"🏁 AUTONOMOUS LOOP COMPLETE")
        print(f"   Total steps: {self.step_count}")
        print(f"   Actions taken: {self.total_actions_taken}")
        print(f"   Final risk: {self.environment.calculate_risk_score():.1f}/100")
        
        return {
            'steps': self.step_count,
            'actions_taken': self.total_actions_taken,
            'final_risk': self.environment.calculate_risk_score(),
            'performance_log': self.performance_log,
            'history': self.environment.get_history()
        }
    
    def run_single_step(self, risk_threshold=54):
        """
        Run a single step of the agent loop.

        If a trained PPO policy is loaded, it selects the action.
        Otherwise falls back to the rule-based ActionPlanner.
        
        CRITICAL: Risk threshold applies to BOTH PPO and rule-based paths.
        """
        state          = self.perception.observe(self.environment)
        self.memory.store(state)
        reasoning_result = self.reasoning.analyze(state)
        
        # CRITICAL: Check risk threshold FIRST, before any action selection
        if reasoning_result['risk_score'] < risk_threshold:
            return {
                'state':     state,
                'reasoning': reasoning_result,
                'action':    {
                    'action':    'no_action',
                    'reasoning': f'Grid stable (risk {reasoning_result["risk_score"]:.1f}% < {risk_threshold}%), monitoring only',
                },
                'step':      self.step_count,
                'mode':      'threshold_gate',
            }

        if self._ppo is not None:
            # ── PPO path: learned policy selects action ───────────────────
            try:
                from models.rl_environment import GridRLEnvironment
            except ImportError:
                from rl_environment import GridRLEnvironment
            rl_env     = GridRLEnvironment(self.environment, self.prediction_engine)
            obs        = rl_env._obs(state)
            action_name = self._ppo.select_action_name(obs)
            
            # CRITICAL: Filter out load_shedding unless risk >= 90
            if action_name == 'load_shedding' and reasoning_result['risk_score'] < 90:
                print(f"⚠️  PPO selected load_shedding but risk {reasoning_result['risk_score']:.1f}% < 90%, using battery instead")
                action_name = 'activate_battery_storage'

            if action_name == 'no_action':
                action_result = {
                    'action':    'no_action',
                    'reasoning': 'PPO policy: grid conditions do not require intervention',
                }
            else:
                exec_result  = self.execution.execute(action_name)
                action_result = {
                    **exec_result,
                    'reasoning': f'PPO policy selected {action_name} '
                                 f'(stress reduction: {exec_result.get("stress_reduction", 0):.0f} MW)',
                    'plan': {
                        'selected_action':  action_name,
                        'stress_reduction': exec_result.get('stress_reduction', 0),
                        'all_evaluations':  [],
                    }
                }
        else:
            # ── Rule-based fallback ───────────────────────────────────────
            plan = self.planning.plan(
                state,
                reasoning_result['risk_level'],
                reasoning_result['causes'],
            )
            action_result = self.execution.execute(plan['selected_action'])
            action_result['plan'] = plan

        return {
            'state':     state,
            'reasoning': reasoning_result,
            'action':    action_result,
            'step':      self.step_count,
            'mode':      'ppo' if self._ppo is not None else 'rule_based',
        }


class PerceptionModule:
    """Observes and interprets environment state"""
    
    def observe(self, environment):
        """Get current state from environment"""
        return environment.get_state()


class MemoryModule:
    """Stores historical states and actions"""
    
    def __init__(self, max_size=100):
        self.memory = deque(maxlen=max_size)
    
    def store(self, state):
        """Store state in memory"""
        self.memory.append({
            'timestamp': time.time(),
            'state': state
        })
    
    def recall(self, n=1):
        """Recall last n states"""
        return list(self.memory)[-n:]
    
    def get_trend(self, parameter, n=5):
        """Get trend for a parameter over last n states"""
        if len(self.memory) < n:
            return None
        
        recent = list(self.memory)[-n:]
        values = [s['state'].get(parameter, 0) for s in recent]
        
        # Simple trend: increasing, decreasing, or stable
        if values[-1] > values[0] * 1.05:
            return 'increasing'
        elif values[-1] < values[0] * 0.95:
            return 'decreasing'
        else:
            return 'stable'


class ReasoningModule:
    """Analyzes state and identifies causes"""
    
    def __init__(self, prediction_engine):
        self.prediction_engine = prediction_engine
    
    def analyze(self, state):
        """
        Analyze state and identify issues

        Returns:
            dict with risk assessment and causes
        """
        # Calculate risk from actual grid stress
        grid_stress = state.get('grid_stress', 0)
        risk_score = self.prediction_engine.calculate_risk_score(grid_stress)
        risk_level, risk_icon = self.prediction_engine.classify_risk_level(risk_score)

        # Identify causes — pass raw state dict (prediction_engine handles key mapping)
        causes = self.prediction_engine.identify_causes(state)

        return {
            'risk_score': risk_score,
            'risk_level': risk_level,
            'risk_icon': risk_icon,
            'causes': causes,
            'grid_stress': grid_stress,
        }


class PlanningModule:
    """Plans optimal actions"""
    
    def __init__(self, action_planner):
        self.action_planner = action_planner
    
    def plan(self, state, risk_level, causes):
        """
        Plan best action
        
        Returns:
            dict with action plan
        """
        return self.action_planner.plan_action(state, risk_level, causes)


class ExecutionModule:
    """Executes actions in environment"""
    
    def __init__(self, environment):
        self.environment = environment
    
    def execute(self, action):
        """
        Execute action in environment
        
        Returns:
            dict with execution results
        """
        state_before = self.environment.get_state()
        stress_before = state_before['grid_stress']
        
        # Execute action
        new_state, reward, done, info = self.environment.step(action)
        
        return {
            'action': action,
            'stress_before': stress_before,
            'stress_after': new_state['grid_stress'],
            'stress_reduction': info['stress_reduction'],
            'reward': reward,
            'done': done,
            'info': info
        }
