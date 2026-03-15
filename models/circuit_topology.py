#!/usr/bin/env python3
"""
Circuit Topology Model
Defines the power grid circuit structure with substations, power lines,
and fault passage indicators for SCADA-style visualization.
"""

import math
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
from copy import deepcopy


class LineStatus(Enum):
    """Status of a power line."""
    ACTIVE = "active"
    FAULT = "fault"
    MAINTENANCE = "maintenance"
    OVERLOADED = "overloaded"
    OFFLINE = "offline"


class LoadLevel(Enum):
    """Load level classification for visualization."""
    LOW = ("low", 0.5, "#27ae60", 2)      # Green, thin
    MEDIUM = ("medium", 0.75, "#f1c40f", 3)  # Yellow, medium
    HIGH = ("high", 0.90, "#e67e22", 4)     # Orange, thick
    CRITICAL = ("critical", 1.0, "#e74c3c", 5)  # Red, thick + glow
    
    def __init__(self, label: str, threshold: float, color: str, width: int):
        self.label = label
        self.threshold = threshold
        self.color = color
        self.width = width


@dataclass
class Substation:
    """Represents a grid substation."""
    id: str
    name: str
    x: float  # Position for visualization (0-1000)
    y: float
    capacity_mw: float
    current_load_mw: float = 0.0
    is_operator_station: bool = False
    connected_lines: List[str] = field(default_factory=list)
    
    def get_load_percentage(self) -> float:
        """Get current load as percentage of capacity."""
        if self.capacity_mw <= 0:
            return 0.0
        return (self.current_load_mw / self.capacity_mw) * 100
    
    def get_status(self) -> str:
        """Get substation status based on load."""
        load_pct = self.get_load_percentage()
        if load_pct > 95:
            return "CRITICAL"
        elif load_pct > 80:
            return "HIGH"
        elif load_pct > 60:
            return "MODERATE"
        return "NORMAL"


@dataclass
class FaultPassageIndicator:
    """Fault Passage Indicator at connection points."""
    id: str
    line_id: str
    substation_id: str
    has_fault: bool = False
    fault_direction: Optional[str] = None  # "upstream" or "downstream"
    last_fault_time: Optional[str] = None
    
    def trigger_fault(self, direction: str):
        """Trigger fault indicator."""
        from datetime import datetime
        self.has_fault = True
        self.fault_direction = direction
        self.last_fault_time = datetime.now().isoformat()
    
    def clear_fault(self):
        """Clear fault indicator."""
        self.has_fault = False
        self.fault_direction = None


@dataclass
class PowerLine:
    """Represents a power transmission line."""
    id: str
    name: str
    from_substation: str
    to_substation: str
    capacity_mw: float
    current_flow_mw: float = 0.0
    status: LineStatus = LineStatus.ACTIVE
    length_km: float = 10.0
    fpi_indicators: List[FaultPassageIndicator] = field(default_factory=list)
    
    def get_load_percentage(self) -> float:
        """Get current load as percentage of capacity."""
        if self.capacity_mw <= 0:
            return 0.0
        return (abs(self.current_flow_mw) / self.capacity_mw) * 100
    
    def get_load_level(self) -> LoadLevel:
        """Get visual load level classification."""
        load_pct = self.get_load_percentage() / 100
        if load_pct >= LoadLevel.CRITICAL.threshold:
            return LoadLevel.CRITICAL
        elif load_pct >= LoadLevel.HIGH.threshold:
            return LoadLevel.HIGH
        elif load_pct >= LoadLevel.MEDIUM.threshold:
            return LoadLevel.MEDIUM
        return LoadLevel.LOW
    
    def get_flow_direction(self) -> str:
        """Get power flow direction."""
        if self.current_flow_mw > 100:
            return "forward"  # from -> to
        elif self.current_flow_mw < -100:
            return "reverse"  # to -> from
        return "minimal"
    
    def is_overloaded(self) -> bool:
        """Check if line is overloaded."""
        return self.get_load_percentage() > 90
    
    def set_fault(self):
        """Set line to fault status."""
        self.status = LineStatus.FAULT
        # Trigger FPIs
        for fpi in self.fpi_indicators:
            fpi.trigger_fault("downstream")
    
    def set_maintenance(self):
        """Set line to maintenance status."""
        self.status = LineStatus.MAINTENANCE
    
    def restore(self):
        """Restore line to active status."""
        self.status = LineStatus.ACTIVE
        for fpi in self.fpi_indicators:
            fpi.clear_fault()


class CircuitTopology:
    """
    Represents the complete power grid circuit topology.
    Manages substations, power lines, and fault indicators.
    """
    
    def __init__(self):
        self.substations: Dict[str, Substation] = {}
        self.lines: Dict[str, PowerLine] = {}
        self.fpi_indicators: Dict[str, FaultPassageIndicator] = {}
        self.operator_station_id: Optional[str] = None
        self._build_default_topology()
    
    def _build_default_topology(self):
        """Build a default grid topology for demonstration."""
        # Create substations in a hierarchical layout
        # SubStation1 (operator) at center-left
        self.add_substation(Substation(
            id="SS1",
            name="SubStation 1 (Operator)",
            x=100, y=300,
            capacity_mw=50000,
            is_operator_station=True
        ))
        self.operator_station_id = "SS1"
        
        # Distribution substations
        substations_data = [
            ("SS2", "North Sub", 300, 100, 20000),
            ("SS3", "East Sub", 400, 300, 25000),
            ("SS4", "South Sub", 300, 500, 20000),
            ("SS5", "Northeast Sub", 500, 150, 15000),
            ("SS6", "Southeast Sub", 500, 450, 15000),
            ("SS7", "Industrial Sub", 700, 300, 30000),
            ("SS8", "Residential North", 600, 50, 10000),
            ("SS9", "Residential South", 600, 550, 10000),
        ]
        
        for id, name, x, y, capacity in substations_data:
            self.add_substation(Substation(
                id=id, name=name, x=x, y=y, capacity_mw=capacity
            ))
        
        # Create power lines
        lines_data = [
            # From SS1 (operator station)
            ("L1", "SS1", "SS2", 15000),
            ("L2", "SS1", "SS3", 20000),
            ("L3", "SS1", "SS4", 15000),
            
            # From SS2 (North)
            ("L4", "SS2", "SS5", 10000),
            ("L5", "SS2", "SS8", 8000),
            
            # From SS3 (East)
            ("L6", "SS3", "SS5", 10000),
            ("L7", "SS3", "SS6", 10000),
            ("L8", "SS3", "SS7", 15000),
            
            # From SS4 (South)
            ("L9", "SS4", "SS6", 10000),
            ("L10", "SS4", "SS9", 8000),
            
            # Cross connections
            ("L11", "SS5", "SS7", 12000),
            ("L12", "SS6", "SS7", 12000),
            ("L13", "SS5", "SS6", 8000),
        ]
        
        for id, from_ss, to_ss, capacity in lines_data:
            self.add_line(PowerLine(
                id=id,
                name=f"Line {id}",
                from_substation=from_ss,
                to_substation=to_ss,
                capacity_mw=capacity
            ))
        
        # Add FPI indicators at line endpoints
        for line in self.lines.values():
            fpi_from = FaultPassageIndicator(
                id=f"FPI_{line.id}_FROM",
                line_id=line.id,
                substation_id=line.from_substation
            )
            fpi_to = FaultPassageIndicator(
                id=f"FPI_{line.id}_TO",
                line_id=line.id,
                substation_id=line.to_substation
            )
            line.fpi_indicators = [fpi_from, fpi_to]
            self.fpi_indicators[fpi_from.id] = fpi_from
            self.fpi_indicators[fpi_to.id] = fpi_to
    
    def add_substation(self, substation: Substation):
        """Add a substation to the topology."""
        self.substations[substation.id] = substation
    
    def add_line(self, line: PowerLine):
        """Add a power line to the topology."""
        self.lines[line.id] = line
        # Update substation connections
        if line.from_substation in self.substations:
            self.substations[line.from_substation].connected_lines.append(line.id)
        if line.to_substation in self.substations:
            self.substations[line.to_substation].connected_lines.append(line.id)
    
    def get_substation(self, id: str) -> Optional[Substation]:
        """Get substation by ID."""
        return self.substations.get(id)
    
    def get_line(self, id: str) -> Optional[PowerLine]:
        """Get power line by ID."""
        return self.lines.get(id)
    
    def get_connected_lines(self, substation_id: str) -> List[PowerLine]:
        """Get all lines connected to a substation."""
        substation = self.substations.get(substation_id)
        if not substation:
            return []
        return [self.lines[lid] for lid in substation.connected_lines if lid in self.lines]
    
    def simulate_fault(self, line_id: str) -> Dict:
        """
        Simulate a fault on a power line.
        
        Returns:
            dict with fault information and affected areas
        """
        line = self.lines.get(line_id)
        if not line:
            return {"error": f"Line {line_id} not found"}
        
        line.set_fault()
        
        # Find affected substations (downstream from fault)
        affected = self._find_affected_substations(line_id)
        
        return {
            "fault_line": line_id,
            "status": "FAULT",
            "affected_substations": affected,
            "fpi_triggered": [fpi.id for fpi in line.fpi_indicators],
            "estimated_load_mw": line.current_flow_mw
        }
    
    def restore_line(self, line_id: str) -> Dict:
        """Restore a line to active status."""
        line = self.lines.get(line_id)
        if not line:
            return {"error": f"Line {line_id} not found"}
        
        line.restore()
        
        return {
            "restored_line": line_id,
            "status": "ACTIVE",
            "fpi_cleared": [fpi.id for fpi in line.fpi_indicators]
        }
    
    def update_flows(self, load_distribution: Dict[str, float]):
        """
        Update power flows based on load distribution.
        
        Args:
            load_distribution: Dict mapping substation_id to load in MW
        """
        # Update substation loads
        for ss_id, load in load_distribution.items():
            if ss_id in self.substations:
                self.substations[ss_id].current_load_mw = load
        
        # Calculate line flows (simplified - assumes tree structure)
        self._calculate_line_flows()
    
    def _calculate_line_flows(self):
        """Calculate power flow through each line."""
        # Start from leaves and work back to operator station
        visited = set()
        
        def calculate_flow(substation_id: str) -> float:
            if substation_id in visited:
                return 0
            visited.add(substation_id)
            
            substation = self.substations[substation_id]
            total_load = substation.current_load_mw
            
            # Add flows from connected lines (except parent)
            for line_id in substation.connected_lines:
                line = self.lines[line_id]
                if line.status != LineStatus.ACTIVE:
                    continue
                
                other_end = line.to_substation if line.from_substation == substation_id else line.from_substation
                if other_end not in visited:
                    downstream_load = calculate_flow(other_end)
                    
                    # Set line flow
                    if line.from_substation == substation_id:
                        line.current_flow_mw = downstream_load
                    else:
                        line.current_flow_mw = -downstream_load
                    
                    total_load += downstream_load
            
            return total_load
        
        # Calculate from operator station
        if self.operator_station_id:
            calculate_flow(self.operator_station_id)
    
    def find_alternative_routes(
        self,
        from_substation: str,
        to_substation: str,
        exclude_line: Optional[str] = None
    ) -> List[List[str]]:
        """
        Find alternative routes between substations.
        
        Returns:
            List of routes, each route is a list of line IDs
        """
        # BFS to find paths
        from collections import deque
        
        queue = deque([(from_substation, [])])
        visited = {from_substation}
        routes = []
        
        while queue and len(routes) < 5:  # Limit to 5 routes
            current, path = queue.popleft()
            
            if current == to_substation and path:
                routes.append(path)
                continue
            
            substation = self.substations.get(current)
            if not substation:
                continue
            
            for line_id in substation.connected_lines:
                if line_id == exclude_line:
                    continue
                
                line = self.lines[line_id]
                if line.status in [LineStatus.FAULT, LineStatus.OFFLINE]:
                    continue
                
                next_sub = line.to_substation if line.from_substation == current else line.from_substation
                
                if next_sub not in visited:
                    visited.add(next_sub)
                    queue.append((next_sub, path + [line_id]))
        
        return routes
    
    def get_visualization_data(self) -> Dict:
        """
        Get data formatted for SCADA visualization.
        
        Returns:
            dict with substations, lines, and FPI data for rendering
        """
        return {
            "substations": [
                {
                    "id": ss.id,
                    "name": ss.name,
                    "x": ss.x,
                    "y": ss.y,
                    "capacity_mw": ss.capacity_mw,
                    "current_load_mw": ss.current_load_mw,
                    "load_percentage": ss.get_load_percentage(),
                    "status": ss.get_status(),
                    "is_operator_station": ss.is_operator_station
                }
                for ss in self.substations.values()
            ],
            "lines": [
                {
                    "id": line.id,
                    "name": line.name,
                    "from": line.from_substation,
                    "to": line.to_substation,
                    "capacity_mw": line.capacity_mw,
                    "current_flow_mw": line.current_flow_mw,
                    "load_percentage": line.get_load_percentage(),
                    "load_level": line.get_load_level().label,
                    "color": line.get_load_level().color,
                    "width": line.get_load_level().width,
                    "status": line.status.value,
                    "flow_direction": line.get_flow_direction(),
                    "is_overloaded": line.is_overloaded()
                }
                for line in self.lines.values()
            ],
            "fpi_indicators": [
                {
                    "id": fpi.id,
                    "line_id": fpi.line_id,
                    "substation_id": fpi.substation_id,
                    "has_fault": fpi.has_fault,
                    "fault_direction": fpi.fault_direction
                }
                for fpi in self.fpi_indicators.values()
            ],
            "statistics": {
                "total_substations": len(self.substations),
                "total_lines": len(self.lines),
                "active_lines": sum(1 for l in self.lines.values() if l.status == LineStatus.ACTIVE),
                "fault_lines": sum(1 for l in self.lines.values() if l.status == LineStatus.FAULT),
                "overloaded_lines": sum(1 for l in self.lines.values() if l.is_overloaded())
            }
        }
    
    def _find_affected_substations(self, fault_line_id: str) -> List[str]:
        """Find substations affected by a line fault."""
        line = self.lines.get(fault_line_id)
        if not line:
            return []
        
        # Simplified: assume fault affects downstream from operator station
        affected = []
        
        def find_downstream(substation_id: str, visited: Set[str]):
            if substation_id in visited:
                return
            visited.add(substation_id)
            affected.append(substation_id)
            
            substation = self.substations.get(substation_id)
            if not substation:
                return
            
            for line_id in substation.connected_lines:
                if line_id == fault_line_id:
                    continue
                connected_line = self.lines[line_id]
                if connected_line.status != LineStatus.ACTIVE:
                    continue
                
                other_end = connected_line.to_substation if connected_line.from_substation == substation_id else connected_line.from_substation
                find_downstream(other_end, visited)
        
        # Find which end is downstream from operator
        if self.operator_station_id:
            # Determine downstream direction
            visited = {self.operator_station_id}
            self._trace_from_operator(self.operator_station_id, fault_line_id, affected, visited)
        
        return affected
    
    def _trace_from_operator(
        self,
        current: str,
        stop_line: str,
        affected: List[str],
        visited: Set[str]
    ):
        """Trace path from operator station to find affected nodes."""
        substation = self.substations.get(current)
        if not substation:
            return
        
        for line_id in substation.connected_lines:
            if line_id == stop_line:
                # Found the fault line - mark other end as affected start
                line = self.lines[line_id]
                other_end = line.to_substation if line.from_substation == current else line.from_substation
                self._collect_downstream(other_end, affected, visited)
                return
            
            line = self.lines[line_id]
            if line.status != LineStatus.ACTIVE:
                continue
            
            other_end = line.to_substation if line.from_substation == current else line.from_substation
            if other_end not in visited:
                visited.add(other_end)
                self._trace_from_operator(other_end, stop_line, affected, visited)
    
    def _collect_downstream(self, current: str, affected: List[str], visited: Set[str]):
        """Collect all downstream substations from a starting point."""
        if current in visited:
            return
        visited.add(current)
        affected.append(current)
        
        substation = self.substations.get(current)
        if not substation:
            return
        
        for line_id in substation.connected_lines:
            line = self.lines[line_id]
            if line.status != LineStatus.ACTIVE:
                continue
            
            other_end = line.to_substation if line.from_substation == current else line.from_substation
            self._collect_downstream(other_end, affected, visited)


# Factory function
def create_default_topology() -> CircuitTopology:
    """Create a default circuit topology for the smart grid."""
    return CircuitTopology()
