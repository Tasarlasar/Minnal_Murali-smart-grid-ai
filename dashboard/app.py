#!/usr/bin/env python3
"""
AGSE Dashboard - Autonomous Grid Stability Engine
Real-time grid monitoring and prediction interface
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from sqlalchemy import create_engine
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.prediction_engine import GridStabilityEngine
from models.response_simulator import ResponseSimulator

# Page config
st.set_page_config(
    page_title="AGSE - Grid Stability Engine",
    page_icon="⚡",
    layout="wide"
)

# Database connection
@st.cache_resource
def get_db_engine():
    DB_USER = os.getenv('DB_USER', 'home')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = os.getenv('DB_PORT', '5432')
    DB_NAME = os.getenv('DB_NAME', 'smart_grid')
    return create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

# Load models
@st.cache_resource
def load_models():
    return GridStabilityEngine(), ResponseSimulator()

# Load data
@st.cache_data(ttl=300)
def load_data():
    engine = get_db_engine()
    df = pd.read_sql('SELECT * FROM master_dataset ORDER BY timestamp DESC LIMIT 10000', engine)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    return df

# Initialize
engine_model, response_sim = load_models()
df = load_data()

# Header
st.title("⚡ Autonomous Grid Stability Engine (AGSE)")
st.markdown("**Real-time Grid Monitoring & Predictive Stabilization**")

# Sidebar - Time selection
st.sidebar.header("⚙️ Configuration")
selected_idx = st.sidebar.slider(
    "Select Time Point",
    0, len(df)-1, len(df)-1,
    help="Slide to view different time points"
)

current_data = df.iloc[selected_idx]
timestamp = current_data['timestamp']

st.sidebar.markdown(f"**Selected Time:**")
st.sidebar.info(f"{timestamp}")

# Prepare features for prediction
feature_cols = [
    'grid_demand', 'solar', 'wind', 'EV_load',
    'net_load', 'renewable_share',
    'demand_lag_1h', 'demand_lag_24h',
    'hour', 'day_of_week', 'month', 'is_weekend',
    'demand_rolling_mean_24h', 'demand_rolling_std_24h',
    'is_peak_hour', 'solar_change', 'wind_change'
]

features = current_data[feature_cols].values.reshape(1, -1)
features_dict = current_data[feature_cols].to_dict()

# Make prediction
predicted_stress = engine_model.predict_grid_stress(features)
risk_score = engine_model.calculate_risk_score(predicted_stress)
risk_level, risk_icon = engine_model.classify_risk_level(risk_score)
is_anomaly = engine_model.detect_anomaly(features)
causes = engine_model.identify_causes(features_dict)

# Generate recommendations
recommendations = response_sim.generate_recommendations(risk_score, causes, features_dict)
projected_stress, stress_reduction = response_sim.simulate_impact(predicted_stress, recommendations)

# Main metrics
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Grid Stress",
        f"{predicted_stress:,.0f} MW",
        f"{predicted_stress - current_data['grid_stress']:.0f} MW"
    )

with col2:
    st.metric(
        "Risk Score",
        f"{risk_score:.1f}/100",
        delta_color="inverse"
    )

with col3:
    st.markdown(f"**Risk Level**")
    st.markdown(f"# {risk_icon} {risk_level}")

with col4:
    st.metric(
        "Anomaly Status",
        "⚠️ ANOMALY" if is_anomaly else "✅ NORMAL"
    )

st.markdown("---")

# Two column layout
col_left, col_right = st.columns([2, 1])

with col_left:
    # Grid status chart
    st.subheader("📊 Grid Status Overview")
    
    recent_data = df.iloc[max(0, selected_idx-168):selected_idx+1]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=recent_data['timestamp'],
        y=recent_data['grid_demand'],
        name='Grid Demand',
        line=dict(color='blue', width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=recent_data['timestamp'],
        y=recent_data['solar'] + recent_data['wind'],
        name='Renewable Supply',
        fill='tozeroy',
        line=dict(color='green', width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=recent_data['timestamp'],
        y=recent_data['EV_load'],
        name='EV Load',
        line=dict(color='orange', width=2)
    ))
    
    fig.update_layout(
        height=400,
        xaxis_title="Time",
        yaxis_title="Power (MW)",
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)


with col_right:
    # Current status
    st.subheader("⚡ Current Status")
    
    st.markdown(f"""
    **Demand:** {current_data['grid_demand']:,.0f} MW  
    **Solar:** {current_data['solar']:,.0f} MW  
    **Wind:** {current_data['wind']:,.0f} MW  
    **EV Load:** {current_data['EV_load']:.0f} MW  
    **Renewable Share:** {current_data['renewable_share']*100:.1f}%  
    **Net Load:** {current_data['net_load']:,.0f} MW
    """)

# Cause analysis
st.markdown("---")
st.subheader("🔍 Instability Cause Analysis")

cause_cols = st.columns(len(causes))
for idx, (cause, severity) in enumerate(causes):
    with cause_cols[idx]:
        severity_color = {
            "HIGH": "🔴",
            "MODERATE": "🟡",
            "LOW": "🟢"
        }.get(severity, "⚪")
        st.markdown(f"**{severity_color} {cause}**")
        st.caption(f"Severity: {severity}")

# Recommendations
st.markdown("---")
st.subheader("🤖 Automated Response Recommendations")

for idx, rec in enumerate(recommendations[:5]):
    priority_color = {
        "CRITICAL": "🔴",
        "HIGH": "🟠",
        "MODERATE": "🟡",
        "LOW": "🟢"
    }.get(rec['priority'], "⚪")
    
    with st.expander(f"{priority_color} {rec['action']} - {rec['priority']} Priority"):
        st.markdown(f"**Description:** {rec['description']}")
        st.markdown(f"**Expected Impact:** {rec['impact']}")

# Impact simulation
st.markdown("---")
col_sim1, col_sim2 = st.columns(2)

with col_sim1:
    st.subheader("📉 Projected Impact")
    st.metric(
        "Projected Grid Stress",
        f"{projected_stress:,.0f} MW",
        f"-{stress_reduction:,.0f} MW",
        delta_color="inverse"
    )

with col_sim2:
    st.subheader("💡 Stress Reduction")
    reduction_pct = (stress_reduction / predicted_stress * 100) if predicted_stress > 0 else 0
    st.metric(
        "Reduction Percentage",
        f"{reduction_pct:.1f}%"
    )

# Historical trends
st.markdown("---")
st.subheader("📈 Historical Grid Stress Trends")

trend_data = df.iloc[max(0, selected_idx-720):selected_idx+1]

fig_trend = go.Figure()

fig_trend.add_trace(go.Scatter(
    x=trend_data['timestamp'],
    y=trend_data['grid_stress'],
    name='Grid Stress',
    line=dict(color='red', width=2)
))

# Add risk zones
fig_trend.add_hrect(y0=0, y1=44046, fillcolor="green", opacity=0.1, line_width=0)
fig_trend.add_hrect(y0=44046, y1=55057, fillcolor="yellow", opacity=0.1, line_width=0)
fig_trend.add_hrect(y0=55057, y1=66069, fillcolor="orange", opacity=0.1, line_width=0)
fig_trend.add_hrect(y0=66069, y1=80000, fillcolor="red", opacity=0.1, line_width=0)

fig_trend.update_layout(
    height=300,
    xaxis_title="Time",
    yaxis_title="Grid Stress (MW)",
    hovermode='x unified'
)

st.plotly_chart(fig_trend, use_container_width=True)

# Footer
st.markdown("---")
st.caption("AGSE v1.0 | Autonomous Grid Stability Engine | Powered by XGBoost ML")
