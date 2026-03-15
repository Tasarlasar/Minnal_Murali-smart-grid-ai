#!/usr/bin/env python3
"""
Grid Environment Simulator
Simulates grid dynamics and action effects for autonomous agent
"""

import numpy as np
import pandas as pd
from copy import deepcopy

class GridEnvironment:
    """
    Simulated grid environment that responds to agent actions
    Implements the environment side of the agentic loop
    """
    
    def __init__(self, initial_state):
        """
        Initialize grid environment with initial state
        
        Args:
            initial_state: dict with grid parameters
        """
        self.initial_state = deepcopy(initial_state)
        self.state = deepcopy(initial_state)
        self.history = []
        self.step_count = 0
        
        # Action definitions with effects
        # Effects are calibrated for realistic grid response (conservative changes)
        self.action_effects = {
            'delay_ev_charging': {
                'ev_load': -0.08,  # Reduce EV load by 8% (conservative)
                'description': 'Delay non-critical EV charging'
            },
            'activate_battery_storage': {
                'grid_stress': -0.05,  # Reduce grid stress by 5% (moderate)
                'description': 'Discharge battery storage'
            },
            'dynamic_price_signal': {
                'grid_demand': -0.04,  # Reduce demand by 4% (mild price signal)
                'description': 'Increase electricity price'
            },
            'load_shedding': {
                'grid_demand': -0.08,  # Reduce demand by 8% (emergency only, conservative)
                'description': 'Emergency load shedding (LAST RESORT)'
            },
            'renewable_dispatch': {
                'solar_generation': 0.03,  # Increase solar by 3% (optimization)
                'description': 'Optimize renewable dispatch'
            },
            'activate_backup_generation': {
                'grid_stress': -0.08,  # Add conventional generation (moderate)
                'description': 'Start backup generators'
            },
            'no_action': {
                'description': 'Monitor only, no intervention'
            }
        }
    
    def step(self, action):
        """
        Execute action and update grid state
        
        Args:
            action: string, name of action to execute
            
        Returns:
            new_state: dict, updated grid state
            reward: float, reward for this action
            done: bool, whether episode is complete
            info: dict, additional information
        """
        # Record state before action
        state_before = deepcopy(self.state)
        
        # Apply action effects
        if action in self.action_effects:
            effects = self.action_effects[action]
            
            for param, change in effects.items():
                if param == 'description':
                    continue
                    
                if param in self.state:
                    if isinstance(change, float) and -1 <= change <= 1:
                        # Percentage change
                        self.state[param] = self.state[param] * (1 + change)
                    else:
                        # Absolute change
                        self.state[param] = self.state[param] + change
        
        # Recalculate derived values
        self._update_derived_values()
        
        # Calculate reward (negative of grid stress)
        reward = -self.state['grid_stress']
        
        # Check if episode is done (grid stabilized or failed)
        done = self._check_done()
        
        # Store in history
        self.history.append({
            'step': self.step_count,
            'action': action,
            'state_before': state_before,
            'state_after': deepcopy(self.state),
            'reward': reward
        })
        
        self.step_count += 1
        
        # Additional info
        info = {
            'action_taken': action,
            'action_description': self.action_effects[action].get('description', ''),
            'stress_before': state_before['grid_stress'],
            'stress_after': self.state['grid_stress'],
            'stress_reduction': state_before['grid_stress'] - self.state['grid_stress']
        }
        
        return deepcopy(self.state), reward, done, info
    
    def _update_derived_values(self):
        """Update calculated fields based on current state"""
        # Calculate net load
        self.state['net_load'] = (
            self.state['grid_demand'] - 
            (self.state.get('solar_generation', 0) + self.state.get('wind_generation', 0))
        )
        
        # Calculate grid stress
        self.state['grid_stress'] = (
            self.state['net_load'] + self.state.get('ev_load', 0)
        )
        
        # Calculate renewable share
        total_generation = (
            self.state.get('solar_generation', 0) + 
            self.state.get('wind_generation', 0)
        )
        if self.state['grid_demand'] > 0:
            self.state['renewable_share'] = total_generation / self.state['grid_demand']
        else:
            self.state['renewable_share'] = 0
    
    def _check_done(self):
        """Check if episode should end"""
        # Episode ends if grid is stable (low stress) or critically unstable
        risk_score = self.calculate_risk_score()
        
        # Success: grid stabilized
        if risk_score < 50:
            return True
        
        # Failure: grid critically unstable
        if risk_score > 95:
            return True
        
        # Continue
        return False
    
    def calculate_risk_score(self, historical_max=73410):
        """
        Calculate risk score (0-100) for current state.
        Uses actual dataset p99 (73,410 MW) as reference.
        """
        return min(100, (self.state['grid_stress'] / historical_max) * 100)
    
    def reset(self):
        """Reset environment to initial state"""
        self.state = deepcopy(self.initial_state)
        self.history = []
        self.step_count = 0
        return deepcopy(self.state)
    
    def get_state(self):
        """Get current state"""
        return deepcopy(self.state)
    
    def get_history(self):
        """Get action history"""
        return self.history
    
    def inject_disturbance(self, disturbance_type, magnitude=1.0):
        """
        Inject a disturbance into the grid
        
        Args:
            disturbance_type: 'solar_drop', 'ev_surge', 'demand_spike', 'wind_drop'
            magnitude: float, multiplier for disturbance severity (1.0 = normal)
        """
        if disturbance_type == 'solar_drop':
            # Reduce solar generation
            self.state['solar_generation'] *= (1 - 0.5 * magnitude)
        
        elif disturbance_type == 'ev_surge':
            # Increase EV load
            self.state['ev_load'] *= (1 + 1.0 * magnitude)
        
        elif disturbance_type == 'demand_spike':
            # Increase grid demand
            self.state['grid_demand'] *= (1 + 0.3 * magnitude)
        
        elif disturbance_type == 'wind_drop':
            # Reduce wind generation
            self.state['wind_generation'] *= (1 - 0.4 * magnitude)
        
        elif disturbance_type == 'combined':
            # Multiple disturbances
            self.state['solar_generation'] *= (1 - 0.3 * magnitude)
            self.state['ev_load'] *= (1 + 0.8 * magnitude)
        
        # Update derived values
        self._update_derived_values()
    
    def simulate_action(self, action):
        """
        Simulate an action without actually applying it
        Returns what the new state would be
        
        Args:
            action: string, action to simulate
            
        Returns:
            simulated_state: dict, what state would be after action
            simulated_stress: float, what grid stress would be
        """
        # Create temporary copy
        temp_state = deepcopy(self.state)
        
        # Apply action effects to temp state
        if action in self.action_effects:
            effects = self.action_effects[action]
            
            for param, change in effects.items():
                if param == 'description':
                    continue
                    
                if param in temp_state:
                    if isinstance(change, float) and -1 <= change <= 1:
                        temp_state[param] = temp_state[param] * (1 + change)
                    else:
                        temp_state[param] = temp_state[param] + change
        
        # Recalculate derived values for temp state
        temp_state['net_load'] = (
            temp_state['grid_demand'] - 
            (temp_state.get('solar_generation', 0) + temp_state.get('wind_generation', 0))
        )
        temp_state['grid_stress'] = temp_state['net_load'] + temp_state.get('ev_load', 0)
        
        return temp_state, temp_state['grid_stress']
