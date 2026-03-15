#!/usr/bin/env python3
"""
FastAPI Backend for AGSE Real-Time Simulation

Simulation model:
  - User inputs are sent ONCE at /simulation/start and locked as the frozen baseline.
  - Each /simulation/step advances the grid state using the agent's actions on top
    of that baseline — the frontend never re-sends slider values mid-run.
  - Disturbance fires exactly once on step 1, then the agent responds autonomously.
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
import sys, os
import json
import asyncio
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dynamic_simulator import DynamicGridSimulator
from database import Database
from action_logger import ActionLogger, ActionType
from human_readable_logs import HumanReadableLogGenerator, create_log_generator
from simulation_api import create_simulation, SimulationParameters

parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

from models.prediction_engine import GridStabilityEngine
from models.grid_environment import GridEnvironment
from models.action_planner import ActionPlanner
from models.autonomous_agent import AutonomousAgent
from models.groq_agent import GroqAgenticController, GroqEnhancedPlanner
from models.ev_pricing_engine import EVPricingEngine, create_pricing_engine
from models.circuit_topology import CircuitTopology, create_default_topology
from models.routing_engine import RoutingEngine, create_routing_engine

# Load PPO policy once at import time (synchronous, before the event loop starts)
ppo_agent = None
try:
    from models.ppo_agent import PPOAgent as _PPOAgent
    _ppo_path = os.path.join(parent_dir, 'models', 'saved', 'ppo_policy.pt')
    _ppo = _PPOAgent()
    _ppo.load(_ppo_path)
    ppo_agent = _ppo
    print("✅ PPO policy loaded — agentic mode active")
except Exception as _e:
    print(f"⚠️  PPO not available, rule-based fallback active: {_e}")

app = FastAPI(title="AGSE Real-Time Simulation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:3002", "http://localhost:3003"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global state ──────────────────────────────────────────────────────────────
simulator = DynamicGridSimulator()
prediction_engine = None
# NOTE: ppo_agent is intentionally NOT reset here — it was loaded above at import time
db = Database()
simulation_running = False

# Frozen baseline — set once at /start, never overwritten by step calls
_baseline: dict = {}

# Disturbance injected ONCE on step 1
session_disturbance = {"type": None, "magnitude": 1.0, "injected": False}

# Rolling history buffer for lag/rolling features (last 24 steps)
_state_history: list = []
HISTORY_WINDOW = 24

# Current simulation hour (0-23)
_current_hour: int = 12
# Simulation mode: 'live' uses real clock, 'custom' uses user-selected time
_sim_mode: str = 'live'
# Sub-hour minute counter for custom mode (0-59); every 60 steps = +1 hour
_sim_minute: int = 0

# ── New Global Components ─────────────────────────────────────────────────────
# Initialize Groq controller (will be None if no API key)
groq_controller = GroqAgenticController()

# Action logger for detailed action tracking
action_logger = ActionLogger()

# Human-readable log generator
log_generator = HumanReadableLogGenerator(action_logger, groq_controller)

# EV Pricing engine
ev_pricing_engine = create_pricing_engine(os.getenv('GROQ_API_KEY'))

# Circuit topology and routing
circuit_topology = create_default_topology()
routing_engine = create_routing_engine(circuit_topology, os.getenv('GROQ_API_KEY'))

# Simulation API instance
simulation_generator = None

# ── Pydantic models ───────────────────────────────────────────────────────────
class SimulationInput(BaseModel):
    """Used only at /simulation/start to capture the user's chosen baseline."""
    grid_demand: float = 55000          # real data median
    solar_generation: float = 5000
    wind_generation: float = 9000
    ev_load: float = 30                 # real data median; max is 75 MW
    disturbance_type: Optional[str] = None
    disturbance_magnitude: float = 1.0
    auto_mode: bool = True
    time_of_day: Optional[int] = None   # 0-23 hour for simulation
    sim_mode: str = 'live'              # 'live' = real clock, 'custom' = user time

# ── Startup ───────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    global prediction_engine
    try:
        model_path = os.path.join(parent_dir, 'models', 'saved')
        prediction_engine = GridStabilityEngine(model_path=model_path)
        print("✅ Prediction engine loaded")
    except Exception as e:
        print(f"⚠️  Could not load prediction engine: {e}")

    # Confirm PPO status
    if ppo_agent is not None:
        print(f"✅ PPO agent active — train_step={ppo_agent.train_step}, actions={ppo_agent.action_names}")
    else:
        print("⚠️  PPO agent not loaded — rule-based fallback will be used")

# ── WebSocket manager ─────────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        dead = []
        for ws in self.active_connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

manager = ConnectionManager()


# ── REST endpoints ────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"service": "AGSE Real-Time Simulation API", "status": "running", "version": "1.0.0"}


@app.post("/simulation/start")
async def start_simulation(inputs: SimulationInput):
    """
    Lock in the user's baseline and register the disturbance.
    From this point on, /simulation/step drives itself — no more user inputs needed.
    """
    global simulation_running, session_disturbance, _state_history, _baseline, _current_hour, _sim_mode, _sim_minute

    simulator.reset()
    _state_history = []
    simulation_running = True
    
    # Set simulation mode and starting hour
    _sim_mode = inputs.sim_mode if inputs.sim_mode in ('live', 'custom') else 'live'
    _current_hour = inputs.time_of_day if inputs.time_of_day is not None else datetime.now().hour
    _sim_minute = 0

    # Freeze the user's chosen baseline
    _baseline = {
        "grid_demand":        inputs.grid_demand,
        "solar_generation":   inputs.solar_generation,
        "wind_generation":    inputs.wind_generation,
        "ev_load":            inputs.ev_load,
        "auto_mode":          inputs.auto_mode,
        "time_of_day":        _current_hour,
    }

    # Register disturbance — fires exactly once on step 1
    session_disturbance = {
        "type":      inputs.disturbance_type,
        "magnitude": inputs.disturbance_magnitude,
        "injected":  False,
    }

    return {
        "status":      "started",
        "baseline":    _baseline,
        "disturbance": inputs.disturbance_type,
        "sim_mode":    _sim_mode,
        "time_of_day": _current_hour,
        "timestamp":   datetime.now().isoformat(),
    }


@app.post("/simulation/stop")
async def stop_simulation():
    global simulation_running
    simulation_running = False
    return {"status": "stopped"}


@app.post("/simulation/mode")
async def set_simulation_mode(request: Request):
    """
    Update simulation mode (live/custom) and time of day during runtime.
    This allows the monitoring dashboard to control simulation time.
    """
    global _sim_mode, _current_hour, _sim_minute
    
    data = await request.json()
    new_mode = data.get('sim_mode')
    new_time = data.get('time_of_day')
    
    if new_mode and new_mode in ('live', 'custom'):
        _sim_mode = new_mode
        # When switching to custom mode, use current hour or specified time
        if new_mode == 'custom' and new_time is not None:
            _current_hour = int(new_time)
            _sim_minute = 0
        elif new_mode == 'custom':
            # Use current simulated hour
            _sim_minute = 0
    
    return {
        "status": "mode_updated",
        "sim_mode": _sim_mode,
        "current_hour": _current_hour,
        "sim_minute": _sim_minute,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/simulation/step")
async def simulation_step(request: Request):
    """
    Advance the simulation by one step.

    The frozen baseline drives the simulator's starting point.
    Disturbance fires on step 1 only.
    The agent then acts on the resulting state and its effects carry forward
    through the simulator's inertia — so you see the grid evolve in response
    to both the disturbance and the agent's interventions.
    """
    global session_disturbance, _state_history, _current_hour, _sim_mode, _sim_minute

    if not _baseline:
        return {"error": "No simulation started. Call /simulation/start first."}

    # ── Determine simulation time based on mode ───────────────────────────────
    if _sim_mode == 'custom':
        # 1 step = 1 minute; 60 steps = advance 1 hour
        _sim_minute += 1
        if _sim_minute >= 60:
            _current_hour = (_current_hour + 1) % 24
            _sim_minute = 0
        time_to_use = _current_hour
    else:
        # Live mode: always use the real clock
        _now = datetime.now()
        time_to_use = _now.hour
        _current_hour = _now.hour
        _sim_minute = _now.minute

    # Build step inputs from the frozen baseline
    step_inputs = dict(_baseline)
    step_inputs['time_of_day'] = time_to_use   # overwrite with current sim time

    # Inject disturbance on step 1 only
    if session_disturbance["type"] and not session_disturbance["injected"]:
        step_inputs["disturbance_type"]      = session_disturbance["type"]
        step_inputs["disturbance_magnitude"] = session_disturbance["magnitude"]
        session_disturbance["injected"] = True
    else:
        step_inputs["disturbance_type"] = None

    # Generate dynamic state from simulator — pass explicit time_of_day
    state = simulator.simulate_step(step_inputs, time_of_day=time_to_use)

    # Maintain rolling history
    _state_history.append(state)
    if len(_state_history) > HISTORY_WINDOW:
        _state_history = _state_history[-HISTORY_WINDOW:]

    auto_mode = _baseline.get("auto_mode", True)

    # ── Agent loop ────────────────────────────────────────────────────────────
    agent_action   = None
    action_reasoning = None
    agent_plan     = None
    agent_mode     = None

    if auto_mode and prediction_engine:
        try:
            env     = GridEnvironment(state)
            planner = ActionPlanner(env)
            agent   = AutonomousAgent(prediction_engine, env, planner, ppo_agent=ppo_agent)
            result  = agent.run_single_step(risk_threshold=54)

            agent_action     = result['action']['action']
            action_reasoning = result['action'].get('reasoning', '')
            agent_mode       = result.get('mode', 'unknown')
            
            # Add Groq reasoning if available and action was taken
            if agent_action and agent_action != 'no_action' and groq_controller and groq_controller.is_available():
                try:
                    # Get risk info for Groq
                    risk_score_for_groq = result['reasoning'].get('risk_score', 0)
                    causes_for_groq = result['reasoning'].get('causes', [])
                    
                    # Enrich with Groq reasoning
                    groq_analysis = groq_controller.analyze_grid_state(state)
                    action_reasoning = f"{action_reasoning} | Groq Analysis: {groq_analysis.get('risk_assessment', 'Grid under stress')}"
                except Exception as groq_err:
                    print(f"Groq reasoning error: {groq_err}")

            if agent_action and agent_action != 'no_action':
                plan_data  = result['action'].get('plan', {})
                agent_plan = {
                    'selected_action':          agent_action,
                    'expected_stress_reduction': round(plan_data.get('stress_reduction', 0), 1),
                    'expected_risk_reduction':   round(
                        plan_data.get('stress_reduction', 0) / 73410 * 100, 1
                    ),
                    'all_options': [
                        {
                            'action':           e['action'],
                            'stress_reduction': round(e['stress_reduction'], 1),
                        }
                        for e in plan_data.get('all_evaluations', [])
                    ],
                }

                # Apply the agent's action — its effect feeds into the simulator's
                # inertia on the next step, so the grid actually recovers over time.
                new_state, _, _, _ = env.step(agent_action)
                state.update({
                    'grid_stress':      new_state['grid_stress'],
                    'grid_demand':      new_state['grid_demand'],
                    'ev_load':          new_state['ev_load'],
                    'solar_generation': new_state.get('solar_generation', state.get('solar_generation', 0)),
                    'net_load':         new_state['net_load'],
                    'renewable_share':  new_state['renewable_share'],
                })

                # Feed the agent-modified state back into the simulator so inertia
                # carries the improvement forward into the next step
                simulator.previous_state = state.copy()

        except Exception as e:
            print(f"Agent error: {e}")
            import traceback; traceback.print_exc()

    # ── Risk scoring ──────────────────────────────────────────────────────────
    risk_score = 0.0
    risk_level = "LOW"
    if prediction_engine:
        try:
            predicted_stress = prediction_engine.predict_grid_stress(
                state, history=_state_history[:-1]
            )
            # Use XGBoost prediction directly — it was trained on this exact
            # feature distribution, blending with simulation adds noise
            risk_score = prediction_engine.calculate_risk_score(predicted_stress)
            risk_level, _ = prediction_engine.classify_risk_level(risk_score)
        except Exception as e:
            print(f"Prediction error: {e}")
            risk_score = prediction_engine.calculate_risk_score(state['grid_stress'])
            risk_level, _ = prediction_engine.classify_risk_level(risk_score)

    # ── Cause attribution ─────────────────────────────────────────────────────
    causes           = []
    cause_attribution = []
    primary_cause    = "Normal Operation"
    if prediction_engine:
        try:
            causes        = prediction_engine.identify_causes(state)
            primary_cause = causes[0][0] if causes else "Normal Operation"
            cause_attribution = prediction_engine.compute_cause_attribution(state)
        except Exception as e:
            print(f"Cause analysis error: {e}")

    db.store_state(state, risk_score, risk_level, agent_action)
    
    # ── Log agent action ─────────────────────────────────────────────────────
    if agent_action and agent_action != 'no_action':
        try:
            before_state = _state_history[-2] if len(_state_history) >= 2 else state
            action_logger.log_stabilization_action(
                action=agent_action,
                before_state=before_state,
                after_state=state,
                agent_mode=agent_mode or 'unknown',
                reasoning=action_reasoning or f"Agent took action {agent_action} to stabilize grid"
            )
        except Exception as e:
            print(f"Logging error: {e}")
    
    # ── Update circuit topology with current grid state ───────────────────────
    try:
        if circuit_topology and _state_history:
            latest = _state_history[-1]
            load_distribution = {}
            total_load = latest.get('grid_demand', 55000)
            total_capacity = sum(ss.capacity_mw for ss in circuit_topology.substations.values())
            for ss_id, ss in circuit_topology.substations.items():
                load_distribution[ss_id] = (ss.capacity_mw / total_capacity) * total_load
            circuit_topology.update_flows(load_distribution)
    except Exception as e:
        print(f"Circuit update error: {e}")

    response = {
        **state,
        'risk_score':       round(risk_score, 2),
        'risk_level':       risk_level,
        'stability_score':  round(100 - risk_score, 2),
        'primary_cause':    primary_cause,
        'causes':           [{'cause': c[0], 'severity': c[1]} for c in causes],
        'cause_attribution': cause_attribution,
        'agent_action':     agent_action,
        'action_reasoning': action_reasoning,
        'agent_plan':       agent_plan,
        'agent_mode':       agent_mode,
        'hour':             _current_hour,
        'sim_minute':       _sim_minute,
        'sim_mode':         _sim_mode,
    }

    await manager.broadcast(response)
    return response


@app.get("/simulation/history")
async def get_history(limit: int = 100):
    return db.get_recent_states(limit=limit)


@app.get("/simulation/forecast")
async def get_forecast(steps: int = 12):
    if not prediction_engine or not _state_history:
        return []
    try:
        return prediction_engine.forecast(
            _state_history[-1],
            history=_state_history[:-1],
            steps=steps,
        )
    except Exception as e:
        print(f"Forecast error: {e}")
        return []


@app.get("/simulation/status")
async def get_status():
    return {
        "running":              simulation_running,
        "time_step":            simulator.time_step,
        "disturbance_injected": session_disturbance["injected"],
        "connected_clients":    len(manager.active_connections),
        "baseline":             _baseline,
    }


# ── WebSocket ─────────────────────────────────────────────────────────────────
@app.websocket("/ws/monitor")
async def websocket_monitor(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ═══════════════════════════════════════════════════════════════════════════════
# NEW ENDPOINTS FOR AGENTIC AI, PRICING, CIRCUITS, AND SIMULATION
# ═══════════════════════════════════════════════════════════════════════════════

# ── Groq Agent Endpoints ──────────────────────────────────────────────────────
@app.get("/agent/status")
async def get_agent_status():
    """Get Groq agent status and availability."""
    return {
        "groq_available": groq_controller.is_available() if groq_controller else False,
        "model": groq_controller.model if groq_controller else None,
        "ppo_available": ppo_agent is not None
    }


@app.post("/agent/analyze")
async def analyze_with_agent(request: Request):
    """Analyze grid state using Groq AI."""
    if not groq_controller or not groq_controller.is_available():
        return {"error": "Groq AI not available"}
    
    data = await request.json()
    state = data.get('state', {})
    
    analysis = groq_controller.analyze_grid_state(state)
    return analysis


# ── EV Pricing Endpoints ───────────────────────────────────────────────────────
@app.get("/pricing/current")
async def get_current_pricing():
    """Get current EV pricing."""
    current = ev_pricing_engine.get_current_pricing()
    
    # Also calculate based on current simulation state if available
    if _state_history:
        latest = _state_history[-1]
        pricing = ev_pricing_engine.calculate_price(
            grid_stress=latest.get('grid_stress', 50000),
            risk_score=latest.get('risk_score', 68),
            renewable_share=latest.get('renewable_share', 0.3),
            hour=latest.get('hour', datetime.now().hour),
            ev_load_mw=latest.get('ev_load', 40)
        )
        return pricing
    
    return current


@app.get("/pricing/forecast")
async def get_pricing_forecast(hours: int = 24):
    """Get EV pricing forecast."""
    if _state_history:
        current_state = _state_history[-1]
    else:
        current_state = {
            'grid_stress': 50000,
            'risk_score': 68,
            'renewable_share': 0.3
        }
    
    forecast = ev_pricing_engine.forecast_pricing(current_state, hours_ahead=hours)
    return forecast


@app.get("/pricing/recommendations")
async def get_pricing_recommendations():
    """Get charging recommendations for users."""
    return ev_pricing_engine.get_price_recommendations()


# ── Circuit/Routing Endpoints ──────────────────────────────────────────────────
@app.get("/circuit/status")
async def get_circuit_status():
    """Get full circuit topology and status."""
    # Update topology with current grid loads
    if _state_history:
        latest = _state_history[-1]
        
        # Distribute load across substations
        load_distribution = {}
        total_load = latest.get('grid_demand', 55000)
        
        # Simple distribution based on capacity
        total_capacity = sum(ss.capacity_mw for ss in circuit_topology.substations.values())
        for ss_id, ss in circuit_topology.substations.items():
            load_distribution[ss_id] = (ss.capacity_mw / total_capacity) * total_load
        
        circuit_topology.update_flows(load_distribution)
    
    return circuit_topology.get_visualization_data()


@app.post("/circuit/simulate-fault")
async def simulate_circuit_fault(request: Request):
    """Simulate a line fault for testing."""
    data = await request.json()
    line_id = data.get('line_id')
    
    if not line_id:
        return {"error": "line_id required"}
    
    # Get before state for logging
    before_topology = circuit_topology.get_visualization_data()
    
    result = circuit_topology.simulate_fault(line_id)
    
    # Auto-route if enabled
    routing_plan = None
    if routing_engine.auto_routing_enabled:
        plan = routing_engine.handle_line_fault(line_id)
        if plan.route_changes:
            routing_engine.execute_routing_plan(plan)
            result["auto_routed"] = True
            routing_plan = {
                "changes": len(plan.route_changes),
                "priority": plan.priority,
                "reasoning": plan.reasoning,
                "route_changes": plan.route_changes
            }
            result["routing_plan"] = routing_plan
    
    # Get after state for logging
    after_topology = circuit_topology.get_visualization_data()
    
    # Log the fault and routing action
    route_changes_list = []
    if routing_plan:
        for change in routing_plan["route_changes"]:
            route_changes_list.append({
                "line_id": change.get("line_id", "unknown"),
                "from": change.get("from", change.get("from_status", "unknown")),
                "to": change.get("to", change.get("to_status", "unknown"))
            })
    
    action_logger.log_routing_change(
        route_changes=[{
            "fault_line": line_id,
            "affected_substations": result.get("affected_substations", []),
            "routing_actions": route_changes_list
        }],
        before_topology=before_topology,
        after_topology=after_topology,
        reasoning=f"Fault detected on line {line_id}. " + 
                  (f"Auto-routed power through {len(route_changes_list)} alternative lines." if route_changes_list else "No alternative routes available.")
    )
    
    return result


@app.post("/circuit/restore")
async def restore_circuit_line(request: Request):
    """Restore a line to active status."""
    data = await request.json()
    line_id = data.get('line_id')
    
    if not line_id:
        return {"error": "line_id required"}
    
    # Get line info before restoration
    line = circuit_topology.lines.get(line_id)
    was_fault = line.status.value == 'fault' if line else False
    
    result = circuit_topology.restore_line(line_id)
    
    # Log the restoration event
    if action_logger:
        action_logger.log_action(
            action=f"restore_line_{line_id}",
            action_type=ActionType.ROUTING,
            before_state={'line_status': 'fault' if was_fault else 'unknown', 'line_id': line_id},
            after_state={'line_status': 'active', 'line_id': line_id},
            reasoning=f"Line {line_id} restored to active status. Power flow resumed through primary path.",
            metadata={'restored_line': line_id, 'was_fault': was_fault}
        )
    
    # Add restoration event to events list for frontend
    global events
    events.append({
        'type': 'RESTORATION',
        'severity': 'INFO',
        'title': f'Line {line_id} Restored',
        'timestamp': datetime.now().isoformat(),
        'details': {
            'restored_line': line_id,
            'previous_status': 'fault' if was_fault else 'unknown',
            'current_status': 'active',
            'message': f'Line {line_id} has been restored and is now carrying power again.'
        }
    })
    
    return result


@app.post("/circuit/reroute")
async def manual_reroute(request: Request):
    """Manually trigger re-routing."""
    data = await request.json()
    from_ss = data.get('from_substation')
    to_ss = data.get('to_substation')
    via_lines = data.get('via_lines', [])
    
    result = routing_engine.manual_reroute(from_ss, to_ss, via_lines)
    return result


@app.get("/circuit/routes")
async def get_available_routes(from_substation: str, to_substation: str):
    """Get available routes between substations."""
    routes = circuit_topology.find_alternative_routes(from_substation, to_substation)
    return {
        "from": from_substation,
        "to": to_substation,
        "routes": routes,
        "route_count": len(routes)
    }


@app.get("/circuit/recommendations")
async def get_routing_recommendations():
    """Get AI-powered routing recommendations."""
    recommendations = routing_engine.get_routing_recommendations()
    return {"recommendations": recommendations}


@app.websocket("/ws/circuit")
async def websocket_circuit(websocket: WebSocket):
    """WebSocket for real-time circuit updates."""
    await websocket.accept()
    try:
        while True:
            # Send current topology
            data = circuit_topology.get_visualization_data()
            await websocket.send_json({"topology": data})
            await asyncio.sleep(5)  # Update every 5 seconds
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"Circuit WebSocket error: {e}")


# ── Simulation API Endpoints ───────────────────────────────────────────────────
class SimulationParamsInput(BaseModel):
    base_stress: float = 50000
    renewable_percentage: float = 0.3
    ev_load_mw: float = 40
    disturbance_frequency: str = "medium"
    volatility: float = 0.15
    grid_demand: float = 55000
    solar_generation: float = 5000
    wind_generation: float = 9000


@app.post("/simulation/params")
async def set_simulation_params(params: SimulationParamsInput):
    """Set simulation parameters."""
    global simulation_generator
    
    sim_params = SimulationParameters(
        base_stress=params.base_stress,
        renewable_percentage=params.renewable_percentage,
        ev_load_mw=params.ev_load_mw,
        disturbance_frequency=params.disturbance_frequency,
        volatility=params.volatility,
        grid_demand=params.grid_demand,
        solar_generation=params.solar_generation,
        wind_generation=params.wind_generation
    )
    
    simulation_generator = create_simulation(sim_params.__dict__)
    
    return {
        "status": "parameters_set",
        "params": sim_params.__dict__
    }


@app.get("/simulation/stream")
async def simulation_stream():
    """Server-Sent Events endpoint for live simulation data."""
    global simulation_generator
    
    if simulation_generator is None:
        simulation_generator = create_simulation()
    
    async def event_generator():
        while True:
            state = simulation_generator.step()
            yield f"data: {json.dumps(state.to_dict())}\n\n"
            await asyncio.sleep(2)  # 2-second intervals
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.post("/simulation/agent-action")
async def inject_agent_action(request: Request):
    """Inject an agent action into the simulation."""
    global simulation_generator
    
    if simulation_generator is None:
        return {"error": "Simulation not started"}
    
    data = await request.json()
    action = data.get('action')
    effectiveness = data.get('effectiveness', 0.8)
    
    simulation_generator.inject_agent_action(action, effectiveness)
    
    return {
        "status": "action_injected",
        "action": action,
        "effectiveness": effectiveness,
        "current_state": simulation_generator.get_current_state()
    }


@app.get("/simulation/status")
async def get_simulation_status():
    """Get current simulation status."""
    global simulation_generator
    
    if simulation_generator is None:
        return {
            "is_running": False,
            "message": "Simulation not started. Use POST /simulation/params to start."
        }
    
    return simulation_generator.get_status()


@app.post("/simulation/reset")
async def reset_simulation():
    """Reset simulation to initial state."""
    global simulation_generator
    
    if simulation_generator:
        simulation_generator.reset()
        return {"status": "reset_complete"}
    
    return {"error": "No simulation to reset"}


# ── Logging Endpoints ──────────────────────────────────────────────────────────
@app.get("/logs/recent")
async def get_recent_logs(limit: int = 50, action_type: Optional[str] = None):
    """Get recent action logs."""
    from action_logger import ActionType
    
    type_enum = None
    if action_type:
        try:
            type_enum = ActionType(action_type)
        except ValueError:
            pass
    
    logs = action_logger.get_logs(action_type=type_enum, limit=limit)
    return {"logs": logs, "count": len(logs)}


@app.get("/logs/summary")
async def get_log_summary():
    """Get human-readable summary of recent logs."""
    summary = log_generator.generate_summary(force=True)
    if summary:
        # Store in database
        db.store_log_summary(summary)
        return summary
    return {"message": "No logs to summarize"}


@app.get("/logs/summaries")
async def get_log_summaries(limit: int = 10):
    """Get stored log summaries."""
    summaries = db.get_recent_summaries(limit=limit)
    return {"summaries": summaries}


@app.get("/logs/statistics")
async def get_log_statistics():
    """Get action log statistics."""
    stats = action_logger.get_action_statistics()
    return stats


@app.get("/logs/events")
async def get_simulation_events(limit: int = 20):
    """
    Get structured simulation events for display.
    Returns formatted events showing what went wrong and what was done.
    """
    from action_logger import ActionType
    
    events = []
    
    # Get recent routing logs (faults and rerouting)
    routing_logs = action_logger.get_logs(action_type=ActionType.ROUTING, limit=limit)
    for log in routing_logs:
        metadata = log.get('metadata', {})
        route_changes = metadata.get('route_changes', [])
        
        fault_line = "Unknown"
        affected = []
        rerouted_lines = []
        
        if route_changes:
            first_change = route_changes[0]
            fault_line = first_change.get('fault_line', 'Unknown')
            affected = first_change.get('affected_substations', [])
            actions = first_change.get('routing_actions', [])
            rerouted_lines = [a.get('line_id') for a in actions]
        
        events.append({
            "timestamp": log.get('timestamp'),
            "type": "FAULT",
            "title": f"Line {fault_line} Fault Detected",
            "description": log.get('reasoning', ''),
            "details": {
                "fault_line": fault_line,
                "affected_substations": affected,
                "rerouted_through": rerouted_lines,
                "lines_reconfigured": len(rerouted_lines)
            },
            "severity": "HIGH" if len(rerouted_lines) == 0 else "MEDIUM"
        })
    
    # Get recent stabilization logs (agent actions)
    stab_logs = action_logger.get_logs(action_type=ActionType.STABILIZATION, limit=limit)
    for log in stab_logs:
        action = log.get('action', 'unknown')
        reasoning = log.get('reasoning', '')
        delta_stress = log.get('delta_stress', 0)
        delta_risk = log.get('delta_risk', 0)
        
        events.append({
            "timestamp": log.get('timestamp'),
            "type": "STABILIZATION",
            "title": f"Agent Action: {action.replace('_', ' ').title()}",
            "description": reasoning,
            "details": {
                "action": action,
                "stress_change": round(delta_stress, 1),
                "risk_change": round(delta_risk, 2),
                "agent_mode": log.get('metadata', {}).get('agent_mode', 'unknown')
            },
            "severity": "LOW" if delta_risk < 0 else "MEDIUM"
        })
    
    # Get recent pricing logs
    pricing_logs = action_logger.get_logs(action_type=ActionType.PRICING, limit=limit)
    for log in pricing_logs:
        before = log.get('before_state', {})
        after = log.get('after_state', {})
        old_tier = before.get('pricing_tier', 'NORMAL')
        new_tier = after.get('pricing_tier', 'NORMAL')
        
        if old_tier != new_tier:
            events.append({
                "timestamp": log.get('timestamp'),
                "type": "PRICING",
                "title": f"EV Pricing Changed: {old_tier} → {new_tier}",
                "description": log.get('reasoning', f'Pricing adjusted due to grid conditions'),
                "details": {
                    "old_tier": old_tier,
                    "new_tier": new_tier,
                    "old_price": before.get('price', 0.12),
                    "new_price": after.get('price', 0.12)
                },
                "severity": "INFO"
            })
    
    # Sort by timestamp (most recent first)
    events.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    
    return {
        "events": events[:limit],
        "count": len(events),
        "summary": {
            "faults": len([e for e in events if e['type'] == 'FAULT']),
            "stabilizations": len([e for e in events if e['type'] == 'STABILIZATION']),
            "pricing_changes": len([e for e in events if e['type'] == 'PRICING'])
        }
    }


@app.post("/logs/ai-generate")
async def generate_ai_log(request: Request):
    """
    Generate an AI-powered log entry for circuit events.
    Uses Groq AI to create human-readable explanations.
    """
    data = await request.json()
    event_type = data.get('event_type', 'GENERAL')
    details = data.get('details', {})
    
    if not groq_controller or not groq_controller.is_available():
        # Fallback if Groq not available
        fallback_messages = {
            'FAULT': f"FAULT DETECTED: {details.get('lineId', 'Unknown line')} has experienced a power line fault. The AI monitoring system immediately identified the disruption and is assessing grid impact.",
            'RESTORATION': f"GRID RESTORATION: {details.get('lineId', 'Unknown line')} has been successfully restored to active service. Power flow has resumed through the primary transmission path.",
            'REROUTE': "AI STABILIZATION: The intelligent routing system has automatically rerouted power flow around the faulted segment. Alternative pathways are now active."
        }
        return {
            "log": fallback_messages.get(event_type, "Grid event occurred."),
            "aiGenerated": False
        }
    
    # Use Groq to generate log
    try:
        prompt = f"""
        Generate a professional operator log entry for a smart grid power system.
        
        Event Type: {event_type}
        Line ID: {details.get('lineId', 'N/A')}
        Timestamp: {data.get('timestamp', datetime.now().isoformat())}
        
        Write a concise, professional log entry (2-3 sentences) describing this event
        from the perspective of an AI monitoring system. Include technical details
        and the AI's response/action taken.
        """
        
        response = groq_controller.client.chat.completions.create(
            model=groq_controller.model,
            messages=[
                {"role": "system", "content": "You are an AI power grid monitoring system generating operational logs. Be professional, technical, and concise."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=150
        )
        
        log_message = response.choices[0].message.content.strip()
        
        return {
            "log": log_message,
            "aiGenerated": True,
            "eventType": event_type
        }
    except Exception as e:
        return {
            "log": f"{event_type}: Event occurred on {details.get('lineId', 'system')}. AI monitoring active.",
            "aiGenerated": False,
            "error": str(e)
        }


# ── Main Entry Point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
