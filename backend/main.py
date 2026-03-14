#!/usr/bin/env python3
"""
FastAPI Backend for AGSE Real-Time Simulation
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import sys, os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dynamic_simulator import DynamicGridSimulator
from database import Database

parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

from models.prediction_engine import GridStabilityEngine
from models.grid_environment import GridEnvironment
from models.action_planner import ActionPlanner
from models.autonomous_agent import AutonomousAgent

app = FastAPI(title="AGSE Real-Time Simulation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global state ──────────────────────────────────────────────────────────────
simulator = DynamicGridSimulator()
prediction_engine = None
db = Database()
simulation_running = False

# Disturbance is injected ONCE at simulation start, not re-applied every step
session_disturbance = {"type": None, "magnitude": 1.0, "injected": False}

# Rolling history buffer for lag/rolling features (last 24 steps)
_state_history: list = []
HISTORY_WINDOW = 24

# ── Pydantic models ───────────────────────────────────────────────────────────
class SimulationInput(BaseModel):
    grid_demand: float = 60000
    solar_generation: float = 5000
    wind_generation: float = 8000
    ev_load: float = 500
    disturbance_type: Optional[str] = None
    disturbance_magnitude: float = 1.0
    auto_mode: bool = True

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
    """Start a new simulation session. Disturbance is registered here and
    applied exactly ONCE on the first step."""
    global simulation_running, session_disturbance, _state_history

    simulator.reset()
    _state_history = []
    simulation_running = True

    # Register disturbance for one-shot injection
    session_disturbance = {
        "type": inputs.disturbance_type,
        "magnitude": inputs.disturbance_magnitude,
        "injected": False,          # will flip to True after first step
    }

    return {
        "status": "started",
        "auto_mode": inputs.auto_mode,
        "disturbance": inputs.disturbance_type,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/simulation/stop")
async def stop_simulation():
    global simulation_running
    simulation_running = False
    return {"status": "stopped"}


@app.post("/simulation/step")
async def simulation_step(inputs: SimulationInput):
    """Execute one simulation step.

    Disturbance logic:
    - If a disturbance was registered at /start and hasn't been injected yet,
      pass it to the simulator this step only, then mark it as injected.
    - Subsequent steps run WITHOUT the disturbance so the agent can recover.
    - If the user sends a disturbance directly in the step payload (manual
      single-step mode), honour it for that step only.
    """
    global session_disturbance, _state_history

    # Decide whether to apply disturbance this step
    step_inputs = inputs.model_dump()

    if session_disturbance["type"] and not session_disturbance["injected"]:
        # First step after start — inject the registered disturbance
        step_inputs["disturbance_type"] = session_disturbance["type"]
        step_inputs["disturbance_magnitude"] = session_disturbance["magnitude"]
        session_disturbance["injected"] = True
    else:
        # All subsequent steps — no disturbance (let grid recover)
        step_inputs["disturbance_type"] = None

    # Generate dynamic state
    state = simulator.simulate_step(step_inputs)

    # Maintain rolling history for lag/rolling features
    _state_history.append(state)
    if len(_state_history) > HISTORY_WINDOW:
        _state_history = _state_history[-HISTORY_WINDOW:]

    # Run agent if auto mode
    agent_action = None
    action_reasoning = None
    agent_plan = None

    if inputs.auto_mode and prediction_engine:
        try:
            env = GridEnvironment(state)
            planner = ActionPlanner(env)
            step_agent = AutonomousAgent(prediction_engine, env, planner)
            result = step_agent.run_single_step(risk_threshold=60)
            agent_action = result['action']['action']
            action_reasoning = result['action'].get('reasoning', '')

            # Capture full plan details if an action was taken
            if agent_action and agent_action != 'no_action':
                plan_data = result['action'].get('plan', {})
                agent_plan = {
                    'selected_action': agent_action,
                    'expected_stress_reduction': round(plan_data.get('stress_reduction', 0), 1),
                    'expected_risk_reduction': round(
                        plan_data.get('stress_reduction', 0) / 73410 * 100, 1
                    ),
                    'all_options': [
                        {
                            'action': e['action'],
                            'stress_reduction': round(e['stress_reduction'], 1),
                        }
                        for e in plan_data.get('all_evaluations', [])
                    ],
                }
                new_state, _, _, _ = env.step(agent_action)
                state.update({
                    'grid_stress': new_state['grid_stress'],
                    'grid_demand': new_state['grid_demand'],
                    'ev_load': new_state['ev_load'],
                    'solar_generation': new_state.get('solar_generation', state.get('solar_generation', 0)),
                    'net_load': new_state['net_load'],
                    'renewable_share': new_state['renewable_share'],
                })
        except Exception as e:
            print(f"Agent error: {e}")

    # Risk scoring — use ML model prediction when possible, fall back to formula
    risk_score = 0.0
    risk_level = "LOW"
    if prediction_engine:
        try:
            # Use XGBoost to predict grid stress, then score it
            predicted_stress = prediction_engine.predict_grid_stress(
                state, history=_state_history[:-1]  # exclude current step
            )
            # Blend: 70% ML prediction, 30% actual simulated stress
            # This keeps the ML model meaningful while grounding it in simulation
            blended_stress = 0.7 * predicted_stress + 0.3 * state['grid_stress']
            risk_score = prediction_engine.calculate_risk_score(blended_stress)
            risk_level, _ = prediction_engine.classify_risk_level(risk_score)
        except Exception as e:
            print(f"Prediction error: {e}")
            # Safe fallback: use actual simulated stress directly
            risk_score = prediction_engine.calculate_risk_score(state['grid_stress'])
            risk_level, _ = prediction_engine.classify_risk_level(risk_score)

    # Cause attribution
    causes = []
    cause_attribution = []
    primary_cause = "Normal Operation"
    if prediction_engine:
        try:
            causes = prediction_engine.identify_causes(state)
            primary_cause = causes[0][0] if causes else "Normal Operation"
            cause_attribution = prediction_engine.compute_cause_attribution(state)
        except Exception as e:
            print(f"Cause analysis error: {e}")

    # Persist
    db.store_state(state, risk_score, risk_level, agent_action)

    response = {
        **state,
        'risk_score': round(risk_score, 2),
        'risk_level': risk_level,
        'stability_score': round(100 - risk_score, 2),
        'primary_cause': primary_cause,
        'causes': [{'cause': c[0], 'severity': c[1]} for c in causes],
        'cause_attribution': cause_attribution,
        'agent_action': agent_action,
        'action_reasoning': action_reasoning,
        'agent_plan': agent_plan,
    }

    await manager.broadcast(response)
    return response


@app.get("/simulation/history")
async def get_history(limit: int = 100):
    """Return recent simulation history for pre-populating charts."""
    return db.get_recent_states(limit=limit)


@app.get("/simulation/forecast")
async def get_forecast(steps: int = 12):
    """
    Return recursive XGBoost forecast for the next `steps` steps (each ~5 min).
    Uses the current simulator state + rolling history buffer.
    """
    if not prediction_engine:
        return []
    if not _state_history:
        return []
    try:
        current_state = _state_history[-1]
        return prediction_engine.forecast(
            current_state,
            history=_state_history[:-1],
            steps=steps,
        )
    except Exception as e:
        print(f"Forecast error: {e}")
        return []


@app.get("/simulation/status")
async def get_status():
    return {
        "running": simulation_running,
        "time_step": simulator.time_step,
        "disturbance_injected": session_disturbance["injected"],
        "connected_clients": len(manager.active_connections),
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
