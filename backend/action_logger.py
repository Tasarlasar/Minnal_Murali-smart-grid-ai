#!/usr/bin/env python3
"""
Action Logger Module
Stores detailed action logs with timestamps, tracks before/after states,
and maintains rolling windows of logs for analysis.
"""

import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from collections import deque
from enum import Enum


class ActionType(Enum):
    """Types of actions that can be logged."""
    STABILIZATION = "stabilization"
    PRICING = "pricing"
    ROUTING = "routing"
    MONITORING = "monitoring"
    DISTURBANCE = "disturbance"


class ActionLogger:
    """
    Enhanced logging system for grid actions.
    Maintains detailed logs with full state tracking.
    """
    
    def __init__(self, max_history: int = 10000, window_minutes: int = 30):
        """
        Initialize action logger.
        
        Args:
            max_history: Maximum number of log entries to keep in memory
            window_minutes: Rolling window size for log aggregation (default 30 min)
        """
        self.max_history = max_history
        self.window_minutes = window_minutes
        self.logs: deque = deque(maxlen=max_history)
        self.action_counts: Dict[str, int] = {}
        self._last_summary_time: Optional[datetime] = None
        
    def log_action(
        self,
        action: str,
        action_type: ActionType,
        before_state: Dict,
        after_state: Dict,
        reasoning: str = "",
        risk_before: float = 0.0,
        risk_after: float = 0.0,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Log a single action with full state tracking.
        
        Args:
            action: Action name (e.g., 'delay_ev_charging')
            action_type: Type of action from ActionType enum
            before_state: Grid state before action
            after_state: Grid state after action
            reasoning: Explanation for the action
            risk_before: Risk score before action
            risk_after: Risk score after action
            metadata: Additional metadata dict
            
        Returns:
            The created log entry
        """
        timestamp = datetime.now()
        
        entry = {
            'id': f"{int(time.time() * 1000)}_{len(self.logs)}",
            'timestamp': timestamp.isoformat(),
            'timestamp_unix': time.time(),
            'action': action,
            'action_type': action_type.value,
            'stress_before': before_state.get('grid_stress', 0),
            'stress_after': after_state.get('grid_stress', 0),
            'risk_before': risk_before,
            'risk_after': risk_after,
            'reasoning': reasoning,
            'before_state': self._sanitize_state(before_state),
            'after_state': self._sanitize_state(after_state),
            'metadata': metadata or {},
            'delta_stress': after_state.get('grid_stress', 0) - before_state.get('grid_stress', 0),
            'delta_risk': risk_after - risk_before,
        }
        
        self.logs.append(entry)
        
        # Update action counts
        self.action_counts[action] = self.action_counts.get(action, 0) + 1
        
        return entry
    
    def log_stabilization_action(
        self,
        action: str,
        before_state: Dict,
        after_state: Dict,
        agent_mode: str = "rule_based",
        reasoning: str = ""
    ) -> Dict:
        """Convenience method for logging stabilization actions."""
        risk_before = self._calculate_risk(before_state)
        risk_after = self._calculate_risk(after_state)
        
        return self.log_action(
            action=action,
            action_type=ActionType.STABILIZATION,
            before_state=before_state,
            after_state=after_state,
            reasoning=reasoning,
            risk_before=risk_before,
            risk_after=risk_after,
            metadata={'agent_mode': agent_mode}
        )
    
    def log_pricing_change(
        self,
        old_tier: str,
        new_tier: str,
        old_price: float,
        new_price: float,
        grid_state: Dict,
        reasoning: str = ""
    ) -> Dict:
        """Log EV pricing changes."""
        return self.log_action(
            action=f"pricing_change_{old_tier}_to_{new_tier}",
            action_type=ActionType.PRICING,
            before_state={'pricing_tier': old_tier, 'price': old_price, **grid_state},
            after_state={'pricing_tier': new_tier, 'price': new_price, **grid_state},
            reasoning=reasoning,
            metadata={'old_price': old_price, 'new_price': new_price}
        )
    
    def log_routing_change(
        self,
        route_changes: List[Dict],
        before_topology: Dict,
        after_topology: Dict,
        reasoning: str = ""
    ) -> Dict:
        """Log circuit routing changes."""
        return self.log_action(
            action="circuit_reroute",
            action_type=ActionType.ROUTING,
            before_state=before_topology,
            after_state=after_topology,
            reasoning=reasoning,
            metadata={'route_changes': route_changes}
        )
    
    def log_disturbance(
        self,
        disturbance_type: str,
        magnitude: float,
        state_before: Dict,
        state_after: Dict
    ) -> Dict:
        """Log disturbance events."""
        return self.log_action(
            action=f"disturbance_{disturbance_type}",
            action_type=ActionType.DISTURBANCE,
            before_state=state_before,
            after_state=state_after,
            reasoning=f"{disturbance_type} disturbance with magnitude {magnitude}",
            metadata={'disturbance_type': disturbance_type, 'magnitude': magnitude}
        )
    
    def get_logs(
        self,
        action_type: Optional[ActionType] = None,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Retrieve logs with optional filtering.
        
        Args:
            action_type: Filter by action type
            since: Only logs after this time
            until: Only logs before this time
            limit: Maximum number of logs to return
            
        Returns:
            List of log entries (most recent first)
        """
        results = []
        
        for log in reversed(self.logs):
            # Filter by action type
            if action_type and log['action_type'] != action_type.value:
                continue
            
            # Filter by time range
            log_time = datetime.fromisoformat(log['timestamp'])
            if since and log_time < since:
                continue
            if until and log_time > until:
                continue
            
            results.append(log)
            
            if len(results) >= limit:
                break
        
        return results
    
    def get_window_logs(self, window_minutes: Optional[int] = None) -> List[Dict]:
        """
        Get logs from the last N minutes (default: self.window_minutes).
        
        Returns:
            List of log entries within the time window
        """
        window = window_minutes or self.window_minutes
        since = datetime.now() - timedelta(minutes=window)
        return self.get_logs(since=since, limit=1000)
    
    def get_action_statistics(self, window_minutes: Optional[int] = None) -> Dict:
        """
        Get statistics about actions in a time window.
        
        Returns:
            dict with action counts, avg stress reduction, etc.
        """
        logs = self.get_window_logs(window_minutes)
        
        if not logs:
            return {
                'total_actions': 0,
                'action_breakdown': {},
                'avg_stress_reduction': 0,
                'avg_risk_reduction': 0,
                'time_range': {'start': None, 'end': None}
            }
        
        # Calculate statistics
        action_breakdown = {}
        total_stress_reduction = 0
        total_risk_reduction = 0
        stabilization_count = 0
        
        for log in logs:
            action = log['action']
            action_breakdown[action] = action_breakdown.get(action, 0) + 1
            
            if log['action_type'] == ActionType.STABILIZATION.value:
                total_stress_reduction += abs(min(0, log['delta_stress']))
                total_risk_reduction += abs(min(0, log['delta_risk']))
                stabilization_count += 1
        
        timestamps = [datetime.fromisoformat(l['timestamp']) for l in logs]
        
        return {
            'total_actions': len(logs),
            'action_breakdown': action_breakdown,
            'avg_stress_reduction': total_stress_reduction / max(1, stabilization_count),
            'avg_risk_reduction': total_risk_reduction / max(1, stabilization_count),
            'time_range': {
                'start': min(timestamps).isoformat(),
                'end': max(timestamps).isoformat()
            }
        }
    
    def should_generate_summary(self) -> bool:
        """
        Check if it's time to generate a new 30-minute summary.
        
        Returns:
            True if 30 minutes have passed since last summary
        """
        if self._last_summary_time is None:
            return len(self.logs) > 0
        
        elapsed = datetime.now() - self._last_summary_time
        return elapsed >= timedelta(minutes=self.window_minutes)
    
    def mark_summary_generated(self):
        """Mark that a summary has been generated."""
        self._last_summary_time = datetime.now()
    
    def get_recent_actions_summary(self, n: int = 10) -> List[Dict]:
        """
        Get a summary of recent actions for display.
        
        Returns:
            List of simplified action summaries
        """
        logs = list(self.logs)[-n:]
        return [
            {
                'timestamp': log['timestamp'],
                'action': log['action'],
                'type': log['action_type'],
                'stress_change': log['delta_stress'],
                'risk_change': log['delta_risk'],
                'reasoning': log['reasoning'][:100] + '...' if len(log['reasoning']) > 100 else log['reasoning']
            }
            for log in reversed(logs)
        ]
    
    def export_logs(self, filepath: str, since: Optional[datetime] = None):
        """Export logs to JSON file."""
        logs = self.get_logs(since=since, limit=10000)
        with open(filepath, 'w') as f:
            json.dump({
                'exported_at': datetime.now().isoformat(),
                'total_logs': len(logs),
                'logs': logs
            }, f, indent=2, default=str)
    
    def clear_logs(self):
        """Clear all logs."""
        self.logs.clear()
        self.action_counts.clear()
        self._last_summary_time = None
    
    def _sanitize_state(self, state: Dict) -> Dict:
        """Remove non-serializable items from state."""
        sanitized = {}
        for key, value in state.items():
            if isinstance(value, (str, int, float, bool, list, dict)):
                sanitized[key] = value
            else:
                sanitized[key] = str(value)
        return sanitized
    
    def _calculate_risk(self, state: Dict) -> float:
        """Calculate risk score from state."""
        stress = state.get('grid_stress', 0)
        return min(100.0, (stress / 73410) * 100)


class LogAggregator:
    """
    Aggregates logs over time windows for reporting and analysis.
    """
    
    def __init__(self, logger: ActionLogger):
        self.logger = logger
    
    def aggregate_by_hour(self, hours: int = 24) -> List[Dict]:
        """Aggregate logs by hour for the last N hours."""
        since = datetime.now() - timedelta(hours=hours)
        logs = self.logger.get_logs(since=since, limit=10000)
        
        hourly = {}
        for log in logs:
            hour_key = log['timestamp'][:13]  # YYYY-MM-DDTHH
            if hour_key not in hourly:
                hourly[hour_key] = {
                    'hour': hour_key,
                    'actions': [],
                    'stress_changes': [],
                    'risk_changes': []
                }
            
            hourly[hour_key]['actions'].append(log['action'])
            hourly[hour_key]['stress_changes'].append(log['delta_stress'])
            hourly[hour_key]['risk_changes'].append(log['delta_risk'])
        
        # Calculate aggregates
        results = []
        for hour, data in sorted(hourly.items()):
            results.append({
                'hour': hour,
                'total_actions': len(data['actions']),
                'unique_actions': list(set(data['actions'])),
                'avg_stress_change': sum(data['stress_changes']) / len(data['stress_changes']),
                'avg_risk_change': sum(data['risk_changes']) / len(data['risk_changes']),
                'max_stress_reduction': min(data['stress_changes']) if data['stress_changes'] else 0
            })
        
        return results
    
    def get_stabilization_effectiveness(self, window_hours: int = 24) -> Dict:
        """Calculate how effective stabilization actions have been."""
        since = datetime.now() - timedelta(hours=window_hours)
        logs = self.logger.get_logs(
            action_type=ActionType.STABILIZATION,
            since=since,
            limit=1000
        )
        
        if not logs:
            return {'effectiveness': 0, 'total_actions': 0, 'success_rate': 0}
        
        successful = sum(1 for l in logs if l['delta_stress'] < -100)
        total_reduction = sum(abs(l['delta_stress']) for l in logs if l['delta_stress'] < 0)
        
        return {
            'effectiveness': total_reduction / len(logs),
            'total_actions': len(logs),
            'success_rate': successful / len(logs),
            'total_stress_reduced': total_reduction
        }
