#!/usr/bin/env python3
"""
AGSE Agentic Dashboard
Interactive dashboard showing autonomous agent in action
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.prediction_engine import GridStabilityEngine
from models.grid_environment import GridEnvironment
from models.action_planner import ActionPlanner
from models.autonomous_agent import AutonomousAgent
from demo.scenarios import load_baseline_state, get_synthetic_baseline

# Page config
st.set_page_config(
    page_title="AGSE - Autonomous Agent",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state
if 'agent_initialized' not in st.session_state:
    st.session_state.agent_initialized = False
    st.session_state.step_history = []
    st.session_state.current_step = 0

# Header
st.title("🤖 AGSE - Autonomous Grid Stability Engine")
st.markdown("**Agentic AI Demo: PERCEPTION → REASONING → PLANNING → ACTION**")

# Sidebar controls
st.sidebar.header("🎮 Agent Controls")

# Initialize agent button
if st.sidebar.button("🚀 Initialize Agent", type="primary"):
    try:
        baseline_state = load_baseline_state()
    except:
        baseline_state = get_synthetic_baseline()
    
    st.session_state.prediction_engine = GridStabilityEngine()
    st.session_state.environment = GridEnvironment(baseline_state)
    st.session_state.action_planner = ActionPlanner(st.session_state.environment)
    st.session_state.agent = AutonomousAgent(
        st.session_state.prediction_engine,
        st.session_state.environment,
        st.session_state.action_planner
    )
    st.session_state.agent_initialized = True
    st.session_state.step_history = []
    st.session_state.current_step = 0
    st.success("✅ Agent initialized!")

if st.session_state.agent_initialized:
    # Disturbance injection
    st.sidebar.subheader("⚡ Inject Disturbance")
    disturbance_type = st.sidebar.selectbox(
        "Disturbance Type",
        ["None", "solar_drop", "ev_surge", "demand_spike", "wind_drop", "combined"]
    )
    
    if disturbance_type != "None":
        if st.sidebar.button(f"Inject {disturbance_type}"):
            st.session_state.environment.inject_disturbance(disturbance_type, magnitude=1.0)
            st.sidebar.success(f"⚡ {disturbance_type} injected!")
    
    # Agent step control
    st.sidebar.subheader("🎯 Agent Actions")
    risk_threshold = st.sidebar.slider("Risk Threshold", 0, 100, 60)
    
    if st.sidebar.button("▶️ Run Single Step"):
        result = st.session_state.agent.run_single_step(risk_threshold=risk_threshold)
        st.session_state.step_history.append(result)
        st.session_state.current_step += 1
    
    if st.sidebar.button("⏩ Run 5 Steps"):
        for _ in range(5):
            result = st.session_state.agent.run_single_step(risk_threshold=risk_threshold)
            st.session_state.step_history.append(result)
            st.session_state.current_step += 1
    
    # Display current state
    if st.session_state.step_history:
        latest = st.session_state.step_history[-1]
        state = latest['state']
        reasoning = latest['reasoning']
        action = latest['action']
        
        # Metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Grid Stress",
                f"{state['grid_stress']:.0f} MW"
            )
        
        with col2:
            st.metric(
                "Risk Score",
                f"{reasoning['risk_score']:.1f}/100"
            )
        
        with col3:
            risk_icon = reasoning['risk_icon']
            risk_level = reasoning['risk_level']
            st.markdown(f"**Risk Level**")
            st.markdown(f"# {risk_icon} {risk_level}")
        
        with col4:
            st.metric(
                "Steps Taken",
                st.session_state.current_step
            )
        
        st.markdown("---")
        
        # Agent loop visualization
        col_left, col_right = st.columns([2, 1])
        
        with col_left:
            st.subheader("🔄 Agentic Loop")
            
            # Show the loop stages
            st.markdown(f"""
            **1. 👁️ PERCEPTION**
            - Grid Demand: {state['grid_demand']:.0f} MW
            - Solar: {state.get('solar_generation', 0):.0f} MW
            - Wind: {state.get('wind_generation', 0):.0f} MW
            - EV Load: {state.get('ev_load', 0):.0f} MW
            
            **2. 🧠 REASONING**
            - Risk Score: {reasoning['risk_score']:.1f}/100
            - Risk Level: {reasoning['risk_level']}
            - Causes: {', '.join([c[0] for c in reasoning['causes']])}
            
            **3. 📋 PLANNING**
            - Action Selected: `{action['action']}`
            - Reasoning: {action.get('reasoning', 'N/A')}
            
            **4. ⚡ EXECUTION**
            - Action Executed: {action['action']}
            - Impact: {action.get('info', {}).get('stress_reduction', 0):.0f} MW reduction
            """)
        
        with col_right:
            st.subheader("📊 Current Status")
            
            # Risk gauge
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number",
                value=reasoning['risk_score'],
                title={'text': "Risk Score"},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 60], 'color': "lightgreen"},
                        {'range': [60, 75], 'color': "yellow"},
                        {'range': [75, 90], 'color': "orange"},
                        {'range': [90, 100], 'color': "red"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': risk_threshold
                    }
                }
            ))
            fig_gauge.update_layout(height=250)
            st.plotly_chart(fig_gauge, use_container_width=True)
        
        # History chart
        if len(st.session_state.step_history) > 1:
            st.markdown("---")
            st.subheader("📈 Grid Stress History")
            
            history_df = pd.DataFrame([
                {
                    'step': i,
                    'grid_stress': h['state']['grid_stress'],
                    'risk_score': h['reasoning']['risk_score'],
                    'action': h['action']['action']
                }
                for i, h in enumerate(st.session_state.step_history)
            ])
            
            fig_history = go.Figure()
            
            fig_history.add_trace(go.Scatter(
                x=history_df['step'],
                y=history_df['grid_stress'],
                mode='lines+markers',
                name='Grid Stress',
                line=dict(color='red', width=3),
                marker=dict(size=10)
            ))
            
            # Add action annotations
            for idx, row in history_df.iterrows():
                if row['action'] != 'no_action':
                    fig_history.add_annotation(
                        x=row['step'],
                        y=row['grid_stress'],
                        text=row['action'],
                        showarrow=True,
                        arrowhead=2,
                        arrowsize=1,
                        arrowwidth=2,
                        arrowcolor="blue",
                        ax=0,
                        ay=-40
                    )
            
            fig_history.update_layout(
                xaxis_title="Step",
                yaxis_title="Grid Stress (MW)",
                height=400,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig_history, use_container_width=True)
            
            # Before/After comparison
            if len(st.session_state.step_history) >= 2:
                st.markdown("---")
                st.subheader("📊 Before/After AI Intervention")
                
                first_stress = st.session_state.step_history[0]['state']['grid_stress']
                latest_stress = st.session_state.step_history[-1]['state']['grid_stress']
                reduction = first_stress - latest_stress
                reduction_pct = (reduction / first_stress * 100) if first_stress > 0 else 0
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Initial Stress", f"{first_stress:.0f} MW")
                
                with col2:
                    st.metric("Current Stress", f"{latest_stress:.0f} MW")
                
                with col3:
                    st.metric(
                        "Reduction",
                        f"{reduction:.0f} MW",
                        f"{reduction_pct:.1f}%",
                        delta_color="inverse"
                    )

else:
    # Show instructions
    st.info("👈 Click 'Initialize Agent' in the sidebar to start the demo")
    
    st.markdown("""
    ## How to Use This Demo
    
    1. **Initialize Agent**: Click the button in the sidebar to create the autonomous agent
    2. **Inject Disturbance**: Select a disturbance type (solar drop, EV surge, etc.) and inject it
    3. **Run Agent**: Click "Run Single Step" to see the agent make one decision
    4. **Observe**: Watch the agent perceive, reason, plan, and act autonomously
    5. **Repeat**: Run multiple steps to see the agent stabilize the grid
    
    ## The Agentic Loop
    
    The agent follows this autonomous loop:
    
    1. **👁️ PERCEPTION**: Observe current grid state
    2. **🧠 REASONING**: Predict risk and diagnose causes
    3. **📋 PLANNING**: Evaluate actions and select best one
    4. **⚡ EXECUTION**: Execute action in grid environment
    5. **🔄 UPDATE**: Environment updates based on action
    
    This demonstrates true agentic AI behavior!
    """)

# Footer
st.markdown("---")
st.caption("AGSE Hackathon MVP | Autonomous Grid Stability Engine | 48-Hour Prototype")
