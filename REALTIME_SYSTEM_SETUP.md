# 🚀 AGSE Real-Time Simulation System - Setup Guide

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│          INPUT DASHBOARD (React - Port 3000)                 │
│  • Sliders for grid parameters                              │
│  • Disturbance injection controls                           │
│  • Auto/Manual mode toggle                                  │
└────────────────────┬─────────────────────────────────────────┘
                     │ HTTP POST
                     ▼
┌──────────────────────────────────────────────────────────────┐
│         BACKEND API (FastAPI - Port 8000)                    │
│  • Dynamic Simulator (adds noise, patterns, inertia)        │
│  • Autonomous Agent (ML-based decisions)                    │
│  • PostgreSQL storage                                       │
└────────────────────┬─────────────────────────────────────────┘
                     │ WebSocket
                     ▼
┌──────────────────────────────────────────────────────────────┐
│       MONITORING DASHBOARD (React - Port 3001)               │
│  • Real-time grid state visualization                       │
│  • Agent action display                                     │
│  • Risk indicators                                          │
│  • Time-series charts                                       │
└──────────────────────────────────────────────────────────────┘
```

## 🎯 What Makes It Dynamic

### Dynamic Simulator Features:
1. **Time-of-Day Patterns** - Demand peaks in morning/evening, solar follows sun
2. **Realistic Noise** - 2-20% random variation based on parameter type
3. **Inertia** - Values don't change instantly (smooth transitions)
4. **Weather Simulation** - Solar/wind affected by simulated conditions
5. **Cascading Effects** - Disturbances propagate realistically

### Example: User sets solar = 5000 MW
```python
# Backend processing:
1. Apply time pattern (noon = 1.0x, night = 0.0x)
2. Add inertia (80% previous + 20% new)
3. Add noise (±15% random variation)
4. Apply disturbance if active
5. Result: Dynamic value between 0-8000 MW
```

## 📦 Installation

### 1. Backend Setup

```bash
cd smart-grid-ai/backend

# Install Python dependencies
pip install -r requirements.txt

# Set environment variables
export DB_USER=your_username
export DB_PASSWORD=your_password
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=smart_grid

# Start backend server
python main.py
# Server runs on http://localhost:8000
```

### 2. Input Dashboard Setup

```bash
cd smart-grid-ai/frontend/input-dashboard

# Install Node dependencies
npm install

# Start development server
npm start
# Dashboard opens at http://localhost:3000
```

### 3. Monitoring Dashboard Setup

```bash
cd smart-grid-ai/frontend/monitoring-dashboard

# Install Node dependencies
npm install

# Start development server
npm start
# Dashboard opens at http://localhost:3001
```

## 🎮 How to Use

### Input Dashboard (Port 3000)

1. **Set Base Parameters**:
   - Grid Demand: 30,000 - 80,000 MW
   - Solar Generation: 0 - 20,000 MW
   - Wind Generation: 0 - 30,000 MW
   - EV Load: 0 - 3,000 MW

2. **Inject Disturbance** (Optional):
   - Select type: Solar drop, EV surge, Combined, etc.
   - Set magnitude: 0.1x - 2.0x

3. **Choose Mode**:
   - ✅ Auto Mode: Agent responds autonomously
   - ❌ Manual Mode: No agent intervention

4. **Run Simulation**:
   - Click "Start Simulation" for continuous run
   - Or "Single Step" for step-by-step control

### Monitoring Dashboard (Port 3001)

- **Real-time Updates**: Receives WebSocket updates every 2 seconds
- **Grid State**: Shows current demand, generation, stress
- **Risk Indicators**: Visual risk level (LOW/MODERATE/HIGH/CRITICAL)
- **Agent Actions**: Displays what agent is doing
- **Time-Series Charts**: Historical trends

## 🔧 API Endpoints

### REST API

```
POST /simulation/start
Body: {
  grid_demand: 60000,
  solar_generation: 5000,
  wind_generation: 8000,
  ev_load: 500,
  disturbance_type: "solar_drop",
  disturbance_magnitude: 1.0,
  auto_mode: true
}

POST /simulation/step
Body: (same as start)
Response: {
  timestamp, grid_stress, risk_score, risk_level,
  agent_action, action_reasoning, ...
}

POST /simulation/stop

GET /simulation/history?limit=100

GET /simulation/status
```

### WebSocket

```
ws://localhost:8000/ws/monitor
- Broadcasts state updates to all connected clients
- Real-time monitoring dashboard connects here
```

## 📊 Database Schema

```sql
CREATE TABLE simulation_states (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT NOW(),
    time_step INTEGER,
    hour INTEGER,
    grid_demand FLOAT,
    solar_generation FLOAT,
    wind_generation FLOAT,
    ev_load FLOAT,
    net_load FLOAT,
    grid_stress FLOAT,
    renewable_share FLOAT,
    risk_score FLOAT,
    risk_level VARCHAR(20),
    agent_action VARCHAR(50),
    disturbance_active BOOLEAN
);
```

## 🎯 Dynamic Simulation Examples

### Example 1: Morning Peak
```
User Input: demand=60000, solar=5000, hour=8
Dynamic Output:
- demand = 60000 * 1.2 (morning peak) + noise = ~72,000 MW
- solar = 5000 * 0.5 (early morning) + noise = ~2,500 MW
- Result: High grid stress
```

### Example 2: Solar Drop Disturbance
```
User Input: solar=10000, disturbance="solar_drop", magnitude=1.5
Dynamic Output:
- Step 1: solar = 10000 * (1 - 0.5*1.5) = 2,500 MW (instant drop)
- Step 2: solar = 2500 * 0.7 + new_value * 0.3 (inertia smoothing)
- Step 3: solar += random_noise (±15%)
- Result: Gradual, realistic solar reduction
```

### Example 3: Agent Response
```
Scenario: High grid stress detected
Agent Process:
1. Perception: Observes stress = 65,000 MW
2. Reasoning: Calculates risk = 88.5% (HIGH)
3. Planning: Simulates 4 actions, selects "dynamic_price_signal"
4. Execution: Applies -8% demand reduction
5. Result: Stress drops to 59,800 MW
```

## 🚀 Quick Start Commands

```bash
# Terminal 1: Start Backend
cd smart-grid-ai/backend
python main.py

# Terminal 2: Start Input Dashboard
cd smart-grid-ai/frontend/input-dashboard
npm start

# Terminal 3: Start Monitoring Dashboard
cd smart-grid-ai/frontend/monitoring-dashboard
npm start

# Open browsers:
# Input: http://localhost:3000
# Monitoring: http://localhost:3001
# API Docs: http://localhost:8000/docs
```

## 🎨 Customization

### Add New Disturbance Type

Edit `backend/dynamic_simulator.py`:
```python
elif disturbance_type == 'your_disturbance':
    solar *= 0.5
    demand *= 1.3
```

### Modify Time Patterns

Edit `_apply_time_pattern()` in `dynamic_simulator.py`

### Change Agent Behavior

Edit `models/action_planner.py` action library

## 📈 Performance

- **Simulation Speed**: 2 steps/second (configurable)
- **WebSocket Latency**: <50ms
- **Database Writes**: Async, non-blocking
- **Frontend Updates**: Real-time via WebSocket

## 🐛 Troubleshooting

### Backend won't start
- Check PostgreSQL is running
- Verify database credentials
- Ensure ML models are trained

### Frontend won't connect
- Check backend is running on port 8000
- Verify CORS settings in main.py
- Check browser console for errors

### No agent actions
- Ensure auto_mode=true
- Check risk threshold (default 60)
- Verify ML models loaded successfully

## 🎉 Success Indicators

✅ Backend shows "Prediction engine loaded"
✅ Input dashboard connects without errors
✅ Monitoring dashboard receives WebSocket updates
✅ Agent actions appear in monitoring dashboard
✅ Database stores simulation states

---

**You now have a fully dynamic, real-time grid simulation system with autonomous AI agent!** 🚀
