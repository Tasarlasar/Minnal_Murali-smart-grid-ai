#!/usr/bin/env python3
"""
Groq Agent Module
Implements agentic AI using Groq API for grid stabilization, log generation,
dynamic pricing, and decision making.
"""

import os
import json
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from collections import deque

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("⚠️  Groq not installed. Install with: pip install groq")


class GroqAgenticController:
    """
    Agentic AI controller using Groq API for intelligent grid management.
    Provides grid analysis, action planning, human-readable logging, and pricing.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "llama-3.3-70b-versatile"):
        """
        Initialize Groq agent controller.
        
        Args:
            api_key: Groq API key (defaults to GROQ_API_KEY env var)
            model: Model to use for inference
        """
        self.model = model
        self.client = None
        self._cache = {}  # Simple cache for similar states
        self._cache_ttl = 60  # Cache TTL in seconds
        
        if GROQ_AVAILABLE:
            api_key = api_key or os.getenv('GROQ_API_KEY')
            if api_key:
                self.client = Groq(api_key=api_key)
                print(f"✅ Groq agent initialized with model: {model}")
            else:
                print("⚠️  GROQ_API_KEY not found. Groq features disabled.")
        else:
            print("⚠️  Groq package not available. Rule-based fallback will be used.")
    
    def is_available(self) -> bool:
        """Check if Groq client is available and configured."""
        return self.client is not None and GROQ_AVAILABLE
    
    def _get_cache_key(self, prefix: str, data: dict) -> str:
        """Generate cache key for data."""
        # Simple hash of key fields
        key_fields = json.dumps(data, sort_keys=True, default=str)[:200]
        return f"{prefix}:{hash(key_fields)}"
    
    def _get_cached(self, key: str) -> Optional[dict]:
        """Get cached result if not expired."""
        if key in self._cache:
            result, timestamp = self._cache[key]
            if time.time() - timestamp < self._cache_ttl:
                return result
            else:
                del self._cache[key]
        return None
    
    def _set_cached(self, key: str, result: dict):
        """Cache result with timestamp."""
        self._cache[key] = (result, time.time())
    
    def analyze_grid_state(self, state: Dict) -> Dict:
        """
        Analyze grid state using Groq AI.
        
        Args:
            state: Current grid state dictionary
            
        Returns:
            dict with analysis results including risk assessment and recommendations
        """
        if not self.is_available():
            return self._fallback_analysis(state)
        
        cache_key = self._get_cache_key("analyze", state)
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        prompt = self._build_analysis_prompt(state)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert grid operations AI. Analyze the grid state and provide structured JSON output."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            self._set_cached(cache_key, result)
            return result
            
        except Exception as e:
            print(f"Groq analysis error: {e}")
            return self._fallback_analysis(state)
    
    def generate_action_plan(self, state: Dict, risk_level: str, causes: List[Tuple]) -> Dict:
        """
        Generate action plan using Groq AI.
        
        Args:
            state: Current grid state
            risk_level: Risk classification (LOW/MODERATE/HIGH/CRITICAL)
            causes: List of (cause, severity) tuples
            
        Returns:
            dict with recommended actions and reasoning
        """
        if not self.is_available():
            return self._fallback_action_plan(state, risk_level, causes)
        
        cache_key = self._get_cache_key("plan", {"state": state, "risk": risk_level})
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        prompt = self._build_action_plan_prompt(state, risk_level, causes)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert grid operations AI. Recommend the best action to stabilize the grid. Return structured JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=400,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            self._set_cached(cache_key, result)
            return result
            
        except Exception as e:
            print(f"Groq action plan error: {e}")
            return self._fallback_action_plan(state, risk_level, causes)
    
    def generate_human_readable_log(self, logs_batch: List[Dict]) -> str:
        """
        Convert technical logs into human-readable summary using Groq.
        
        Args:
            logs_batch: List of action log entries from the last 30 minutes
            
        Returns:
            Human-readable summary string
        """
        if not self.is_available() or not logs_batch:
            return self._fallback_log_summary(logs_batch)
        
        prompt = self._build_log_summary_prompt(logs_batch)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a grid operations assistant. Summarize technical logs into clear, concise paragraphs for operators."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.4,
                max_tokens=300
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"Groq log summary error: {e}")
            return self._fallback_log_summary(logs_batch)
    
    def determine_ev_pricing(self, stress_level: float, demand_factors: Dict) -> Dict:
        """
        Determine dynamic EV pricing based on grid conditions.
        
        Args:
            stress_level: Current grid stress (0-100)
            demand_factors: Dict with hour, renewable_share, peak_period, etc.
            
        Returns:
            dict with pricing tier, rate, and reasoning
        """
        if not self.is_available():
            return self._fallback_pricing(stress_level, demand_factors)
        
        cache_key = self._get_cache_key("pricing", {"stress": round(stress_level), **demand_factors})
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        prompt = self._build_pricing_prompt(stress_level, demand_factors)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an energy pricing AI. Determine EV charging prices based on grid conditions. Return structured JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=300,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            self._set_cached(cache_key, result)
            return result
            
        except Exception as e:
            print(f"Groq pricing error: {e}")
            return self._fallback_pricing(stress_level, demand_factors)
    
    def analyze_circuit_routing(self, circuit_state: Dict, fault_info: Optional[Dict] = None) -> Dict:
        """
        Analyze circuit topology and recommend routing changes.
        
        Args:
            circuit_state: Current circuit topology and line states
            fault_info: Optional dict with faulty line information
            
        Returns:
            dict with routing recommendations
        """
        if not self.is_available():
            return self._fallback_routing(circuit_state, fault_info)
        
        prompt = self._build_routing_prompt(circuit_state, fault_info)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a power grid routing AI. Analyze circuit topology and recommend optimal routing. Return structured JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            print(f"Groq routing error: {e}")
            return self._fallback_routing(circuit_state, fault_info)
    
    # --- Prompt Builders ---
    
    def _build_analysis_prompt(self, state: Dict) -> str:
        """Build prompt for grid state analysis."""
        return f"""Analyze this grid state and provide a JSON response:

Grid State:
- Grid Stress: {state.get('grid_stress', 0):.0f} MW
- Grid Demand: {state.get('grid_demand', 0):.0f} MW
- Solar Generation: {state.get('solar_generation', 0):.0f} MW
- Wind Generation: {state.get('wind_generation', 0):.0f} MW
- EV Load: {state.get('ev_load', 0):.1f} MW
- Net Load: {state.get('net_load', 0):.0f} MW
- Renewable Share: {state.get('renewable_share', 0)*100:.1f}%
- Hour: {state.get('hour', 12)}

Provide JSON with these fields:
- risk_assessment: brief description of current risk
- primary_concerns: list of main issues
- recommended_actions: list of suggested actions
- urgency: "low", "medium", "high", or "critical"
- stability_forecast: brief outlook for next 30 minutes
"""
    
    def _build_action_plan_prompt(self, state: Dict, risk_level: str, causes: List[Tuple]) -> str:
        """Build prompt for action planning."""
        causes_str = ", ".join([f"{c[0]} ({c[1]})" for c in causes])
        return f"""Recommend the best action to stabilize the grid. Return JSON.

Current State:
- Grid Stress: {state.get('grid_stress', 0):.0f} MW
- Risk Level: {risk_level}
- Primary Causes: {causes_str}

Available Actions:
1. delay_ev_charging - Reduce EV load by 15%
2. activate_battery_storage - Reduce grid stress by 10%
3. dynamic_price_signal - Reduce demand by 8%
4. load_shedding - Emergency 8% demand reduction (LAST RESORT)
5. renewable_dispatch - Increase solar by 5%
6. activate_backup_generation - Reduce stress by 15%
7. no_action - Monitor only

Provide JSON with:
- recommended_action: one of the action names above
- confidence: 0-1 score
- reasoning: brief explanation
- expected_stress_reduction: estimated MW reduction
- alternative_action: second best option
"""
    
    def _build_log_summary_prompt(self, logs: List[Dict]) -> str:
        """Build prompt for log summarization."""
        logs_text = "\n".join([
            f"- {log.get('timestamp', 'Unknown')}: {log.get('action', 'Unknown')} - "
            f"Stress: {log.get('stress_before', 0):.0f}→{log.get('stress_after', 0):.0f} MW, "
            f"Risk: {log.get('risk_before', 0):.1f}→{log.get('risk_after', 0):.1f}"
            for log in logs[:20]  # Limit to 20 most recent
        ])
        
        return f"""Summarize these grid operation logs into a concise paragraph for operators:

Recent Actions (last 30 minutes):
{logs_text}

Write a clear, professional summary (2-4 sentences) describing:
1. What happened (key events)
2. What actions were taken
3. The overall outcome

Keep it factual and easy to understand for grid operators."""
    
    def _build_pricing_prompt(self, stress: float, factors: Dict) -> str:
        """Build prompt for EV pricing."""
        return f"""Determine EV charging price tier based on grid conditions. Return JSON.

Grid Conditions:
- Grid Stress: {stress:.1f}/100
- Current Hour: {factors.get('hour', 12)}
- Renewable Share: {factors.get('renewable_share', 0)*100:.1f}%
- Peak Period: {factors.get('is_peak', False)}
- Weekend: {factors.get('is_weekend', False)}

Price Tiers:
- NORMAL: $0.12/kWh (low stress, good renewables)
- ELEVATED: $0.18/kWh (moderate stress)
- HIGH: $0.28/kWh (high stress or peak hours)
- CRITICAL: $0.45/kWh (critical stress, emergency)

Provide JSON with:
- tier: one of NORMAL, ELEVATED, HIGH, CRITICAL
- price_per_kwh: price as float
- reasoning: brief explanation
- duration_minutes: how long this pricing should last
"""
    
    def _build_routing_prompt(self, circuit: Dict, fault: Optional[Dict]) -> str:
        """Build prompt for circuit routing."""
        fault_text = ""
        if fault:
            fault_text = f"\nFAULT DETECTED: Line {fault.get('line_id', 'Unknown')} is {fault.get('status', 'faulty')}"
        
        return f"""Analyze circuit topology and recommend routing. Return JSON.

Circuit State:
- Substations: {len(circuit.get('substations', []))}
- Active Lines: {len([l for l in circuit.get('lines', []) if l.get('status') == 'active'])}
- Total Load: {circuit.get('total_load', 0):.0f} MW
{fault_text}

Provide JSON with:
- recommended_changes: list of routing changes to make
- priority: "immediate", "high", "medium", or "low"
- reasoning: explanation of recommendations
- alternative_routes: available backup paths
"""
    
    # --- Fallback Methods ---
    
    def _fallback_analysis(self, state: Dict) -> Dict:
        """Rule-based fallback for grid analysis."""
        stress = state.get('grid_stress', 0)
        risk_score = min(100, (stress / 73410) * 100)
        
        if risk_score < 60:
            urgency = "low"
            assessment = "Grid operating normally"
        elif risk_score < 75:
            urgency = "medium"
            assessment = "Grid showing moderate stress"
        elif risk_score < 90:
            urgency = "high"
            assessment = "Grid under high stress"
        else:
            urgency = "critical"
            assessment = "CRITICAL: Grid near capacity"
        
        return {
            "risk_assessment": assessment,
            "primary_concerns": self._identify_concerns(state),
            "recommended_actions": self._identify_actions(state),
            "urgency": urgency,
            "stability_forecast": "Monitor closely" if risk_score > 60 else "Stable operation expected"
        }
    
    def _fallback_action_plan(self, state: Dict, risk_level: str, causes: List[Tuple]) -> Dict:
        """Rule-based fallback for action planning."""
        stress = state.get('grid_stress', 0)
        
        # Use p99 from dataset for risk calculation
        historical_p99 = 73410.0
        risk_score = (stress / historical_p99) * 100
        
        # Only allow load shedding if risk > 90% (approaching historical max)
        if risk_level == "CRITICAL" and risk_score >= 90:
            action = "load_shedding"
            reduction = stress * 0.08  # Conservative 8% reduction
        elif risk_level == "CRITICAL" or risk_level == "HIGH":
            action = "activate_battery_storage"
            reduction = stress * 0.10
        elif risk_level == "MODERATE":
            action = "delay_ev_charging"
            reduction = state.get('ev_load', 0) * 0.15
        else:
            action = "no_action"
            reduction = 0
        
        return {
            "recommended_action": action,
            "confidence": 0.7,
            "reasoning": f"Rule-based selection for {risk_level} risk level (risk_score={risk_score:.1f}%)",
            "expected_stress_reduction": reduction,
            "alternative_action": "dynamic_price_signal" if action != "no_action" else "no_action"
        }
    
    def _fallback_log_summary(self, logs: List[Dict]) -> str:
        """Simple fallback for log summarization."""
        if not logs:
            return "No actions recorded in the last 30 minutes."
        
        actions_taken = len([l for l in logs if l.get('action') != 'no_action'])
        avg_stress_before = sum(l.get('stress_before', 0) for l in logs) / len(logs)
        avg_stress_after = sum(l.get('stress_after', 0) for l in logs) / len(logs)
        
        if actions_taken == 0:
            return f"Grid remained stable over the last 30 minutes with no interventions needed. Average stress: {avg_stress_before:.0f} MW."
        
        change = avg_stress_after - avg_stress_before
        change_text = f"decreased by {abs(change):.0f} MW" if change < 0 else f"increased by {change:.0f} MW"
        
        return f"Over the last 30 minutes, {actions_taken} stabilization actions were taken. Grid stress {change_text} (from {avg_stress_before:.0f} to {avg_stress_after:.0f} MW)."
    
    def _fallback_pricing(self, stress: float, factors: Dict) -> Dict:
        """Rule-based fallback for EV pricing."""
        is_peak = factors.get('is_peak', False)
        renewable = factors.get('renewable_share', 0)
        
        if stress > 90 or (stress > 75 and is_peak):
            tier = "CRITICAL"
            price = 0.45
        elif stress > 75 or (stress > 60 and is_peak):
            tier = "HIGH"
            price = 0.28
        elif stress > 60 or renewable < 0.15:
            tier = "ELEVATED"
            price = 0.18
        else:
            tier = "NORMAL"
            price = 0.12
        
        return {
            "tier": tier,
            "price_per_kwh": price,
            "reasoning": f"Rule-based pricing: stress={stress:.1f}, peak={is_peak}, renewable={renewable*100:.1f}%",
            "duration_minutes": 30
        }
    
    def _fallback_routing(self, circuit: Dict, fault: Optional[Dict]) -> Dict:
        """Rule-based fallback for circuit routing."""
        if fault:
            return {
                "recommended_changes": ["activate_backup_path", "redistribute_load"],
                "priority": "immediate",
                "reasoning": "Fault detected - activate backup routing immediately",
                "alternative_routes": ["path_b", "path_c"]
            }
        return {
            "recommended_changes": [],
            "priority": "low",
            "reasoning": "No faults detected - maintain current routing",
            "alternative_routes": []
        }
    
    def _identify_concerns(self, state: Dict) -> List[str]:
        """Identify primary concerns from state."""
        concerns = []
        if state.get('grid_stress', 0) > 60000:
            concerns.append("High grid stress")
        if state.get('renewable_share', 0) < 0.15:
            concerns.append("Low renewable generation")
        if state.get('ev_load', 0) > 50:
            concerns.append("High EV charging load")
        return concerns if concerns else ["Normal operation"]
    
    def _identify_actions(self, state: Dict) -> List[str]:
        """Identify recommended actions from state."""
        actions = []
        if state.get('grid_stress', 0) > 60000:
            actions.append("activate_battery_storage")
        if state.get('ev_load', 0) > 50:
            actions.append("delay_ev_charging")
        if state.get('renewable_share', 0) < 0.15:
            actions.append("activate_backup_generation")
        return actions if actions else ["no_action"]


class GroqEnhancedPlanner:
    """
    Enhanced action planner that uses Groq AI for complex decision-making
    while maintaining rule-based fallback.
    """
    
    def __init__(self, environment, groq_controller: Optional[GroqAgenticController] = None):
        self.environment = environment
        self.groq = groq_controller or GroqAgenticController()
        
        # Action definitions with effects
        self.action_library = {
            'CRITICAL': ['activate_battery_storage', 'activate_backup_generation', 'delay_ev_charging'],
            'HIGH': ['activate_battery_storage', 'delay_ev_charging', 'dynamic_price_signal', 'activate_backup_generation'],
            'MODERATE': ['delay_ev_charging', 'dynamic_price_signal', 'renewable_dispatch'],
            'LOW': ['no_action']
        }
    
    def plan_action(self, current_state: Dict, risk_level: str, causes: List[Tuple]) -> Dict:
        """
        Plan best action using Groq AI with rule-based fallback.
        """
        # Try Groq first if available
        if self.groq.is_available() and risk_level in ['HIGH', 'CRITICAL']:
            groq_plan = self.groq.generate_action_plan(current_state, risk_level, causes)
            action = groq_plan.get('recommended_action', 'no_action')
            
            # Validate action is in our library
            valid_actions = self.action_library.get(risk_level, ['no_action'])
            if action not in valid_actions and action != 'no_action':
                action = valid_actions[0] if valid_actions else 'no_action'
            
            return {
                'selected_action': action,
                'stress_reduction': groq_plan.get('expected_stress_reduction', 0),
                'all_evaluations': [],
                'reasoning': groq_plan.get('reasoning', 'AI-generated plan'),
                'mode': 'groq'
            }
        
        # Rule-based fallback
        candidates = self.action_library.get(risk_level, ['no_action'])
        
        # Simple evaluation - pick first candidate
        action = candidates[0] if candidates else 'no_action'
        
        # Estimate stress reduction
        stress = current_state.get('grid_stress', 0)
        reductions = {
            'load_shedding': stress * 0.08,  # Conservative emergency reduction
            'activate_battery_storage': stress * 0.10,
            'activate_backup_generation': stress * 0.15,
            'delay_ev_charging': current_state.get('ev_load', 0) * 0.15,
            'dynamic_price_signal': stress * 0.08,
            'renewable_dispatch': stress * 0.05,
            'no_action': 0
        }
        
        return {
            'selected_action': action,
            'stress_reduction': reductions.get(action, 0),
            'all_evaluations': [],
            'reasoning': f'Rule-based selection for {risk_level} risk',
            'mode': 'rule_based'
        }
