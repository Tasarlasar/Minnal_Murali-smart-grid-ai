#!/usr/bin/env python3
"""
Routing Engine
Handles circuit re-routing based on outages, powerline breakage,
and load balancing across the grid network.
"""

import heapq
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from copy import deepcopy

from models.circuit_topology import (
    CircuitTopology, PowerLine, Substation, 
    LineStatus, FaultPassageIndicator
)

# Import Groq agent if available
try:
    from models.groq_agent import GroqAgenticController
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False


@dataclass
class RoutePlan:
    """Represents a re-routing plan."""
    route_changes: List[Dict]
    expected_load_distribution: Dict[str, float]
    priority: str  # "immediate", "high", "medium", "low"
    reasoning: str
    estimated_recovery_time_seconds: int
    affected_customers: int = 0


@dataclass
class RoutingChange:
    """Single routing change operation."""
    line_id: str
    action: str  # "activate", "deactivate", "reroute"
    from_status: str
    to_status: str
    estimated_load_mw: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class RoutingEngine:
    """
    Intelligent routing engine for power grid circuit management.
    Handles automatic re-routing on faults and load balancing.
    """
    
    def __init__(
        self,
        topology: CircuitTopology,
        groq_controller: Optional['GroqAgenticController'] = None
    ):
        """
        Initialize routing engine.
        
        Args:
            topology: CircuitTopology instance
            groq_controller: Optional Groq AI for complex decisions
        """
        self.topology = topology
        self.groq = groq_controller
        self.routing_history: List[Dict] = []
        self.active_routes: Dict[str, List[str]] = {}  # substation_id -> list of line_ids
        self.auto_routing_enabled = True
        
    def handle_line_fault(self, line_id: str) -> RoutePlan:
        """
        Handle a line fault by finding and activating alternative routes.
        
        Args:
            line_id: ID of the faulty line
            
        Returns:
            RoutePlan with re-routing instructions
        """
        line = self.topology.get_line(line_id)
        if not line:
            return RoutePlan(
                route_changes=[],
                expected_load_distribution={},
                priority="low",
                reasoning=f"Line {line_id} not found",
                estimated_recovery_time_seconds=0
            )
        
        # Simulate the fault
        fault_info = self.topology.simulate_fault(line_id)
        
        # Find alternative routes
        from_ss = line.from_substation
        to_ss = line.to_substation
        
        alternatives = self.topology.find_alternative_routes(
            from_ss, to_ss, exclude_line=line_id
        )
        
        if not alternatives:
            # No alternative route available
            return RoutePlan(
                route_changes=[],
                expected_load_distribution={},
                priority="immediate",
                reasoning=f"CRITICAL: No alternative route available for line {line_id}. "
                         f"Affected substations: {fault_info.get('affected_substations', [])}",
                estimated_recovery_time_seconds=0,
                affected_customers=self._estimate_affected_customers(
                    fault_info.get('affected_substations', [])
                )
            )
        
        # Select best route (shortest path with available capacity)
        best_route = self._select_best_route(alternatives, line.current_flow_mw)
        
        # Create routing changes
        changes = []
        for line_id_in_route in best_route:
            route_line = self.topology.get_line(line_id_in_route)
            if route_line:
                changes.append({
                    "line_id": line_id_in_route,
                    "action": "activate_backup",
                    "from_status": route_line.status.value,
                    "to_status": "active",
                    "estimated_additional_load_mw": line.current_flow_mw / len(best_route)
                })
        
        # Calculate expected load distribution
        load_distribution = self._calculate_load_distribution(best_route, line.current_flow_mw)
        
        # Use Groq for complex analysis if available
        reasoning = self._generate_routing_reasoning(
            line_id, best_route, fault_info, alternatives
        )
        
        plan = RoutePlan(
            route_changes=changes,
            expected_load_distribution=load_distribution,
            priority="immediate" if line.current_flow_mw > 10000 else "high",
            reasoning=reasoning,
            estimated_recovery_time_seconds=len(changes) * 30,
            affected_customers=self._estimate_affected_customers(
                fault_info.get('affected_substations', [])
            )
        )
        
        # Record the routing decision
        self._record_routing(plan, line_id, "fault")
        
        return plan
    
    def optimize_load_distribution(self) -> RoutePlan:
        """
        Optimize load distribution across the grid.
        
        Returns:
            RoutePlan with optimization recommendations
        """
        overloaded_lines = [
            line for line in self.topology.lines.values()
            if line.is_overloaded() and line.status == LineStatus.ACTIVE
        ]
        
        if not overloaded_lines:
            return RoutePlan(
                route_changes=[],
                expected_load_distribution={},
                priority="low",
                reasoning="No overloaded lines detected. Current distribution is optimal.",
                estimated_recovery_time_seconds=0
            )
        
        changes = []
        load_distribution = {}
        
        for line in overloaded_lines:
            # Find alternative paths to redistribute load
            from_ss = line.from_substation
            to_ss = line.to_substation
            
            alternatives = self.topology.find_alternative_routes(from_ss, to_ss)
            
            if alternatives:
                # Redistribute 30% of load to alternative route
                redistributed_load = line.current_flow_mw * 0.3
                
                for alt_route in alternatives[:1]:  # Use first alternative
                    for line_id in alt_route:
                        alt_line = self.topology.get_line(line_id)
                        if alt_line and alt_line.status == LineStatus.ACTIVE:
                            changes.append({
                                "line_id": line_id,
                                "action": "increase_load",
                                "additional_load_mw": redistributed_load / len(alt_route),
                                "reason": f"Redistribute from overloaded {line.id}"
                            })
                    
                    changes.append({
                        "line_id": line.id,
                        "action": "reduce_load",
                        "reduction_mw": redistributed_load,
                        "reason": "Line overloaded, redistributing to alternatives"
                    })
        
        return RoutePlan(
            route_changes=changes,
            expected_load_distribution=load_distribution,
            priority="medium",
            reasoning=f"Load balancing optimization for {len(overloaded_lines)} overloaded lines",
            estimated_recovery_time_seconds=len(changes) * 15
        )
    
    def execute_routing_plan(self, plan: RoutePlan) -> Dict:
        """
        Execute a routing plan.
        
        Args:
            plan: RoutePlan to execute
            
        Returns:
            dict with execution results
        """
        results = {
            "executed_at": datetime.now().isoformat(),
            "changes_applied": [],
            "changes_failed": [],
            "new_topology_state": None
        }
        
        for change in plan.route_changes:
            try:
                line_id = change.get("line_id")
                line = self.topology.get_line(line_id)
                
                if not line:
                    results["changes_failed"].append({
                        "line_id": line_id,
                        "error": "Line not found"
                    })
                    continue
                
                action = change.get("action")
                
                if action == "activate_backup":
                    line.restore()
                elif action == "deactivate":
                    line.status = LineStatus.OFFLINE
                elif action == "increase_load":
                    additional_load = change.get("additional_load_mw", 0)
                    line.current_flow_mw += additional_load
                elif action == "reduce_load":
                    reduction = change.get("reduction_mw", 0)
                    line.current_flow_mw = max(0, line.current_flow_mw - reduction)
                
                results["changes_applied"].append({
                    "line_id": line_id,
                    "action": action,
                    "new_status": line.status.value,
                    "new_flow": line.current_flow_mw
                })
                
            except Exception as e:
                results["changes_failed"].append({
                    "line_id": line_id,
                    "error": str(e)
                })
        
        # Recalculate flows
        self.topology._calculate_line_flows()
        
        results["new_topology_state"] = self.topology.get_visualization_data()
        
        return results
    
    def manual_reroute(
        self,
        from_substation: str,
        to_substation: str,
        via_lines: List[str]
    ) -> Dict:
        """
        Manually specify a re-route path.
        
        Args:
            from_substation: Source substation ID
            to_substation: Target substation ID
            via_lines: List of line IDs to use for routing
            
        Returns:
            dict with routing result
        """
        # Validate the route
        is_valid, error = self._validate_route(from_substation, to_substation, via_lines)
        
        if not is_valid:
            return {
                "success": False,
                "error": error
            }
        
        # Activate all lines in the route
        for line_id in via_lines:
            line = self.topology.get_line(line_id)
            if line:
                line.restore()
        
        # Record manual routing
        plan = RoutePlan(
            route_changes=[{"line_id": lid, "action": "manual_activate"} for lid in via_lines],
            expected_load_distribution={},
            priority="high",
            reasoning=f"Manual re-route from {from_substation} to {to_substation}",
            estimated_recovery_time_seconds=0
        )
        self._record_routing(plan, None, "manual")
        
        return {
            "success": True,
            "route": via_lines,
            "topology": self.topology.get_visualization_data()
        }
    
    def get_routing_recommendations(self) -> List[Dict]:
        """
        Get AI-powered routing recommendations.
        
        Returns:
            List of recommendation dicts
        """
        recommendations = []
        
        # Check for potential issues
        for line in self.topology.lines.values():
            if line.status == LineStatus.ACTIVE:
                load_pct = line.get_load_percentage()
                
                if load_pct > 85:
                    # Find alternative route
                    alternatives = self.topology.find_alternative_routes(
                        line.from_substation,
                        line.to_substation,
                        exclude_line=line.id
                    )
                    
                    if alternatives:
                        recommendations.append({
                            "type": "load_balancing",
                            "priority": "high" if load_pct > 95 else "medium",
                            "line_id": line.id,
                            "current_load_pct": load_pct,
                            "recommendation": f"Consider redistributing load from {line.id}",
                            "alternative_routes_available": len(alternatives)
                        })
        
        # Check for single points of failure
        critical_lines = self._identify_critical_lines()
        for line_id in critical_lines:
            line = self.topology.get_line(line_id)
            if line:
                alternatives = self.topology.find_alternative_routes(
                    line.from_substation,
                    line.to_substation,
                    exclude_line=line_id
                )
                
                if not alternatives:
                    recommendations.append({
                        "type": "single_point_of_failure",
                        "priority": "high",
                        "line_id": line_id,
                        "recommendation": f"Line {line_id} is a single point of failure - consider adding redundancy"
                    })
        
        return recommendations
    
    def _select_best_route(
        self,
        alternatives: List[List[str]],
        required_capacity: float
    ) -> List[str]:
        """Select the best route from alternatives."""
        scored_routes = []
        
        for route in alternatives:
            score = 0
            total_capacity = 0
            
            for line_id in route:
                line = self.topology.get_line(line_id)
                if line:
                    # Prefer routes with more available capacity
                    available = line.capacity_mw - abs(line.current_flow_mw)
                    total_capacity += available
                    
                    # Penalize already loaded lines
                    load_pct = line.get_load_percentage()
                    score -= load_pct
            
            # Must have enough capacity
            if total_capacity >= required_capacity:
                score += 100  # Bonus for viable route
                scored_routes.append((score, route))
        
        if scored_routes:
            # Return highest scored route
            scored_routes.sort(reverse=True)
            return scored_routes[0][1]
        
        # Fallback to shortest route
        return min(alternatives, key=len) if alternatives else []
    
    def _calculate_load_distribution(
        self,
        route: List[str],
        total_load: float
    ) -> Dict[str, float]:
        """Calculate expected load distribution for a route."""
        distribution = {}
        load_per_line = total_load / len(route) if route else 0
        
        for line_id in route:
            line = self.topology.get_line(line_id)
            if line:
                distribution[line_id] = line.current_flow_mw + load_per_line
        
        return distribution
    
    def _validate_route(
        self,
        from_ss: str,
        to_ss: str,
        via_lines: List[str]
    ) -> Tuple[bool, str]:
        """Validate a manual route specification."""
        # Check substations exist
        if from_ss not in self.topology.substations:
            return False, f"Substation {from_ss} not found"
        if to_ss not in self.topology.substations:
            return False, f"Substation {to_ss} not found"
        
        # Check lines exist and form a valid path
        current = from_ss
        for line_id in via_lines:
            line = self.topology.get_line(line_id)
            if not line:
                return False, f"Line {line_id} not found"
            
            if line.from_substation != current and line.to_substation != current:
                return False, f"Line {line_id} is not connected to {current}"
            
            current = line.to_substation if line.from_substation == current else line.from_substation
        
        if current != to_ss:
            return False, f"Route does not reach {to_ss}"
        
        return True, ""
    
    def _identify_critical_lines(self) -> List[str]:
        """Identify lines that are single points of failure."""
        critical = []
        
        for line in self.topology.lines.values():
            if line.status != LineStatus.ACTIVE:
                continue
            
            # Check if removing this line disconnects any substations
            alternatives = self.topology.find_alternative_routes(
                line.from_substation,
                line.to_substation,
                exclude_line=line.id
            )
            
            if not alternatives:
                critical.append(line.id)
        
        return critical
    
    def _estimate_affected_customers(self, affected_substations: List[str]) -> int:
        """Estimate number of affected customers."""
        # Simplified estimation based on substation capacity
        total_capacity = sum(
            self.topology.substations[ssid].capacity_mw
            for ssid in affected_substations
            if ssid in self.topology.substations
        )
        
        # Assume ~1000 customers per 10 MW
        return int(total_capacity * 100)
    
    def _generate_routing_reasoning(
        self,
        fault_line_id: str,
        best_route: List[str],
        fault_info: Dict,
        alternatives: List[List[str]]
    ) -> str:
        """Generate human-readable reasoning for routing decision."""
        if self.groq and self.groq.is_available():
            circuit_state = self.topology.get_visualization_data()
            ai_result = self.groq.analyze_circuit_routing(
                circuit_state,
                {"line_id": fault_line_id, "status": "fault"}
            )
            return ai_result.get("reasoning", "AI-assisted routing decision")
        
        # Rule-based reasoning
        affected = fault_info.get("affected_substations", [])
        reasoning = (
            f"Automatic re-routing activated due to fault on {fault_line_id}. "
            f"{len(affected)} substation(s) affected. "
            f"Selected route with {len(best_route)} line(s) from {len(alternatives)} alternatives. "
            f"Estimated recovery time: {len(best_route) * 30} seconds."
        )
        
        return reasoning
    
    def _record_routing(self, plan: RoutePlan, trigger_line: Optional[str], trigger_type: str):
        """Record routing decision in history."""
        self.routing_history.append({
            "timestamp": datetime.now().isoformat(),
            "trigger_line": trigger_line,
            "trigger_type": trigger_type,
            "priority": plan.priority,
            "changes_count": len(plan.route_changes),
            "reasoning": plan.reasoning,
            "affected_customers": plan.affected_customers
        })
        
        # Keep only last 1000 records
        if len(self.routing_history) > 1000:
            self.routing_history = self.routing_history[-1000:]
    
    def get_routing_history(self, limit: int = 100) -> List[Dict]:
        """Get recent routing history."""
        return list(reversed(self.routing_history[-limit:]))
    
    def enable_auto_routing(self):
        """Enable automatic re-routing on faults."""
        self.auto_routing_enabled = True
    
    def disable_auto_routing(self):
        """Disable automatic re-routing."""
        self.auto_routing_enabled = False
    
    def check_and_auto_route(self) -> Optional[RoutePlan]:
        """Check for faults and auto-route if enabled."""
        if not self.auto_routing_enabled:
            return None
        
        # Find any fault lines
        fault_lines = [
            line for line in self.topology.lines.values()
            if line.status == LineStatus.FAULT
        ]
        
        for line in fault_lines:
            # Check if already handled
            recently_handled = any(
                h.get("trigger_line") == line.id 
                for h in self.routing_history[-10:]
            )
            
            if not recently_handled:
                return self.handle_line_fault(line.id)
        
        return None


# Factory function
def create_routing_engine(
    topology: Optional[CircuitTopology] = None,
    groq_api_key: Optional[str] = None
) -> RoutingEngine:
    """
    Create a configured routing engine.
    
    Args:
        topology: CircuitTopology or None to create default
        groq_api_key: Optional Groq API key
        
    Returns:
        Configured RoutingEngine
    """
    topo = topology or CircuitTopology()
    
    groq = None
    if groq_api_key and GROQ_AVAILABLE:
        groq = GroqAgenticController(api_key=groq_api_key)
    
    return RoutingEngine(topology=topo, groq_controller=groq)
