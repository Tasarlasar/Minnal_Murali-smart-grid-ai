#!/usr/bin/env python3
"""
Create Tableau-style visualizations using Plotly
Generates interactive HTML dashboards
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import os

print("="*70)
print("CREATING TABLEAU-STYLE VISUALIZATIONS")
print("="*70)

# Load data
print("\n[1/10] Loading data...")
main_df = pd.read_csv('data/tableau/agse_main_dataset.csv')
hourly_df = pd.read_csv('data/tableau/agse_hourly_patterns.csv')
daily_df = pd.read_csv('data/tableau/agse_daily_summary.csv')
risk_df = pd.read_csv('data/tableau/agse_risk_events.csv')
monthly_df = pd.read_csv('data/tableau/agse_monthly_summary.csv')

main_df['timestamp'] = pd.to_datetime(main_df['timestamp'])
risk_df['timestamp'] = pd.to_datetime(risk_df['timestamp'])
daily_df['date'] = pd.to_datetime(daily_df['date'])

print(f"✅ Loaded {len(main_df):,} main records")

# Create output directory
os.makedirs('dashboard/visualizations', exist_ok=True)

# Color schemes
risk_colors = {
    'LOW': '#2ECC71',
    'MODERATE': '#F39C12',
    'HIGH': '#E67E22',
    'CRITICAL': '#E74C3C'
}

# 1. Grid Stress Timeline
print("\n[2/10] Creating Grid Stress Timeline...")
fig1 = go.Figure()

# Sample data for performance (every 24th point)
sample_df = main_df.iloc[::24]

fig1.add_trace(go.Scatter(
    x=sample_df['timestamp'],
    y=sample_df['grid_stress'],
    name='Actual Grid Stress',
    line=dict(color='#3498DB', width=2),
    mode='lines'
))

fig1.add_trace(go.Scatter(
    x=sample_df['timestamp'],
    y=sample_df['predicted_grid_stress'],
    name='Predicted Grid Stress',
    line=dict(color='#E67E22', width=2, dash='dash'),
    mode='lines'
))

fig1.update_layout(
    title='Grid Stress Over Time: Actual vs Predicted',
    xaxis_title='Date',
    yaxis_title='Grid Stress (MW)',
    hovermode='x unified',
    template='plotly_white',
    height=500
)

fig1.write_html('dashboard/visualizations/1_grid_stress_timeline.html')
print("✅ Saved: 1_grid_stress_timeline.html")

# 2. Risk Level Distribution
print("\n[3/10] Creating Risk Level Distribution...")
risk_counts = main_df['risk_level'].value_counts()

fig2 = go.Figure(data=[go.Pie(
    labels=risk_counts.index,
    values=risk_counts.values,
    marker=dict(colors=[risk_colors[level] for level in risk_counts.index]),
    hole=0.4,
    textinfo='label+percent',
    textfont_size=14
)])

fig2.update_layout(
    title='Risk Level Distribution',
    template='plotly_white',
    height=500
)

fig2.write_html('dashboard/visualizations/2_risk_distribution.html')
print("✅ Saved: 2_risk_distribution.html")

# 3. Hourly Demand Patterns
print("\n[4/10] Creating Hourly Demand Patterns...")
fig3 = go.Figure()

fig3.add_trace(go.Bar(
    x=hourly_df['hour'],
    y=hourly_df['grid_demand_mean'],
    name='Average Demand',
    marker_color='#3498DB',
    error_y=dict(
        type='data',
        array=hourly_df['grid_demand_std'],
        visible=True
    )
))

fig3.update_layout(
    title='Average Grid Demand by Hour of Day',
    xaxis_title='Hour',
    yaxis_title='Grid Demand (MW)',
    template='plotly_white',
    height=500,
    xaxis=dict(tickmode='linear', tick0=0, dtick=1)
)

fig3.write_html('dashboard/visualizations/3_hourly_patterns.html')
print("✅ Saved: 3_hourly_patterns.html")
