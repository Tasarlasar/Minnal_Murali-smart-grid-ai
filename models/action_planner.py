#!/usr/bin/env python3
"""
Action Planner
Evaluates candidate actions and selects the best one
"""

import numpy as np
from typing import List, Dict, Tuple

class ActionPlanner:
    """
    Plans optimal actions by simulating candidates and evaluating outcomes
    Implements the PLANNING phase of the agentic loop
    """
    
    def __init__(self, environment):
        """
        Initialize action planner
        
        Args:
            environment: GridEnvironment instance
        """
        self.environment = environment
        
        # Define candidate actions by risk level
        # NOTE: load_shedding is NOT in any library - only added via constraint check
        self.action_library = {
            'CRITICAL': [
                'activate_battery_storage',
                'activate_backup_generation',
                'delay_ev_charging'
            ],
            'HIGH': [
                'activate_battery_storage',
                'delay_ev_charging',
                'dynamic_price_signal',
                'activate_backup_generation'
            ],
            'MODERATE': [
                'delay_ev_charging',
                'dynamic_price_signal',
                'renewable_dispatch'
            ],
            'LOW': [
                'no_action'
            ]
        }
    
    def plan_action(self, current_state: Dict, risk_level: str, causes: List[Tuple]) -> Dict:
        """
        Plan best action based on current state and risk level
        
        Args:
            current_state: dict, current grid state
            risk_level: str, risk classification (LOW/MODERATE/HIGH/CRITICAL)
            causes: list of (cause, severity) tuples
            
        Returns:
            dict with selected action and evaluation results
        """
        # Get candidate actions for this risk level
        candidates = self.action_library.get(risk_level, ['no_action'])
        
        # CRITICAL CONSTRAINT: Load shedding ONLY allowed in true emergencies
        current_stress = current_state.get('grid_stress', 0)
        # Use p99 from dataset (73,410 MW) - only 1% of records exceeded this
        historical_p99 = 73410.0
        risk_score = (current_stress / historical_p99) * 100
        
        # ADD load_shedding ONLY if risk is >90 (approaching historical maximum)
        # This means grid_stress must exceed ~66,069 MW before load shedding
        if risk_score >= 90 and risk_level == 'CRITICAL':
            candidates.append('load_shedding')
            print(f"⚠️  LOAD SHEDDING ENABLED: Risk {risk_score:.1f}% >= 90%, Stress {current_stress:.0f} MW")
        
        # Add cause-specific actions
        candidates = self._add_cause_specific_actions(candidates, causes)
        
        # Remove duplicates
        candidates = list(set(candidates))
        
        # Evaluate each candidate action
        evaluations = []
        for action in candidates:
            eval_result = self._evaluate_action(action, current_state)
            evaluations.append(eval_result)
        
        # Select best action (lowest resulting grid stress)
        best_action = min(evaluations, key=lambda x: x['resulting_stress'])
        
        return {
            'selected_action': best_action['action'],
            'expected_stress': best_action['resulting_stress'],
            'stress_reduction': best_action['stress_reduction'],
            'all_evaluations': evaluations,
            'reasoning': self._generate_reasoning(best_action, evaluations)
        }
    
    def _evaluate_action(self, action: str, current_state: Dict) -> Dict:
        """
        Evaluate a single action by simulating its effect
        
        Args:
            action: str, action to evaluate
            current_state: dict, current grid state
            
        Returns:
            dict with evaluation results
        """
        current_stress = current_state['grid_stress']
        
        # Simulate action
        simulated_state, simulated_stress = self.environment.simulate_action(action)
        
        # Calculate metrics
        stress_reduction = current_stress - simulated_stress
        reduction_pct = (stress_reduction / current_stress * 100) if current_stress > 0 else 0
        
        return {
            'action': action,
            'current_stress': current_stress,
            'resulting_stress': simulated_stress,
            'stress_reduction': stress_reduction,
            'reduction_percentage': reduction_pct,
            'simulated_state': simulated_state
        }
    
    def _add_cause_specific_actions(self, candidates: List[str], causes: List[Tuple]) -> List[str]:
        """
        Add actions specific to identified causes
        
        Args:
            candidates: list of candidate actions
            causes: list of (cause, severity) tuples
            
        Returns:
            updated list of candidates
        """
        candidates = candidates.copy()
        
        for cause, severity in causes:
            if 'EV' in cause or 'charging' in cause.lower():
                if 'delay_ev_charging' not in candidates:
                    candidates.append('delay_ev_charging')
            
            if 'solar' in cause.lower() or 'renewable' in cause.lower():
                if 'activate_battery_storage' not in candidates:
                    candidates.append('activate_battery_storage')
                if 'activate_backup_generation' not in candidates:
                    candidates.append('activate_backup_generation')
            
            if 'demand' in cause.lower() and 'spike' in cause.lower():
                if 'dynamic_price_signal' not in candidates:
                    candidates.append('dynamic_price_signal')
        
        return candidates
    
    def _generate_reasoning(self, best_action: Dict, all_evaluations: List[Dict]) -> str:
        """
        Generate natural language reasoning for action selection
        
        Args:
            best_action: dict, selected action evaluation
            all_evaluations: list of all action evaluations
            
        Returns:
            str, reasoning explanation
        """
        action_name = best_action['action']
        reduction = best_action['stress_reduction']
        reduction_pct = best_action['reduction_percentage']
        
        reasoning = f"Selected '{action_name}' because it provides the best stress reduction "
        reasoning += f"({reduction:.0f} MW, {reduction_pct:.1f}%). "
        
        # Compare to alternatives
        alternatives = [e for e in all_evaluations if e['action'] != action_name]
        if alternatives:
            next_best = min(alternatives, key=lambda x: x['resulting_stress'])
            reasoning += f"Next best option was '{next_best['action']}' "
            reasoning += f"with {next_best['stress_reduction']:.0f} MW reduction."
        
        return reasoning
    
    def evaluate_multi_action_plan(self, actions: List[str], current_state: Dict) -> Dict:
        """
        Evaluate a sequence of multiple actions
        
        Args:
            actions: list of actions to execute in sequence
            current_state: dict, current grid state
            
        Returns:
            dict with evaluation of action sequence
        """
        state = current_state.copy()
        total_reduction = 0
        action_results = []
        
        for action in actions:
            # Simulate this action
            simulated_state, simulated_stress = self.environment.simulate_action(action)
            
            stress_before = state['grid_stress']
            stress_after = simulated_stress
            reduction = stress_before - stress_after
            
            action_results.append({
                'action': action,
                'stress_before': stress_before,
                'stress_after': stress_after,
                'reduction': reduction
            })
            
            total_reduction += reduction
            state = simulated_state
        
        return {
            'actions': actions,
            'total_reduction': total_reduction,
            'final_stress': state['grid_stress'],
            'action_sequence': action_results
        }
