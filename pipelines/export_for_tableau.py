#!/usr/bin/env python3
"""
Export AGSE Data for Tableau Visualization
Creates Tableau-optimized CSV files with predictions and analysis
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import os
import pickle

# Database connection
DB_USER = os.getenv('DB_USER', 'home')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'smart_grid')

engine = create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

print("="*70)
print("TABLEAU DATA EXPORT")
print("="*70)

# Load master dataset
print("\n[1/5] Loading master dataset...")
df = pd.read_sql('SELECT * FROM master_dataset', engine)
df['timestamp'] = pd.to_datetime(df['timestamp'])
print(f"✅ Loaded {len(df):,} records")

# Load trained model
print("\n[2/5] Loading trained model...")
with open('models/saved/xgb_model.pkl', 'rb') as f:
    model = pickle.load(f)

with open('models/saved/feature_names.pkl', 'rb') as f:
    feature_cols = pickle.load(f)

print(f"✅ Model loaded with {len(feature_cols)} features")

# Make predictions
print("\n[3/5] Generating predictions...")
X = df[feature_cols].fillna(0)
df['predicted_grid_stress'] = model.predict(X)

# Calculate risk scores
historical_max = 73410
df['risk_score'] = (df['predicted_grid_stress'] / historical_max * 100).clip(0, 100)

# Risk classification
def classify_risk(score):
    if score < 60:
        return 'LOW'
    elif score < 75:
        return 'MODERATE'
    elif score < 90:
        return 'HIGH'
    else:
        return 'CRITICAL'

df['risk_level'] = df['risk_score'].apply(classify_risk)

# Add time dimensions for Tableau
df['year'] = df['timestamp'].dt.year
df['month'] = df['timestamp'].dt.month
df['month_name'] = df['timestamp'].dt.strftime('%B')
df['day'] = df['timestamp'].dt.day
df['hour'] = df['timestamp'].dt.hour
df['day_of_week'] = df['timestamp'].dt.dayofweek
df['day_name'] = df['timestamp'].dt.strftime('%A')
df['quarter'] = df['timestamp'].dt.quarter
df['week_of_year'] = df['timestamp'].dt.isocalendar().week

print(f"✅ Predictions generated")

# Create export directory
os.makedirs('data/tableau', exist_ok=True)

# Export 1: Main dataset with predictions
print("\n[4/5] Exporting datasets...")

main_export = df[[
    'timestamp', 'year', 'month', 'month_name', 'day', 'hour',
    'day_of_week', 'day_name', 'quarter', 'week_of_year',
    'grid_demand', 'solar', 'wind', 'price', 'EV_load',
    'prosumer_solar', 'prosumer_demand',
    'net_load', 'grid_stress', 'predicted_grid_stress',
    'renewable_share', 'risk_score', 'risk_level',
    'demand_lag_1h', 'demand_lag_24h',
    'demand_rolling_mean_24h', 'demand_rolling_std_24h',
    'is_peak_hour', 'is_weekend'
]].copy()

main_export.to_csv('data/tableau/agse_main_dataset.csv', index=False)
print(f"✅ Exported: agse_main_dataset.csv ({len(main_export):,} rows)")

# Export 2: Hourly aggregates
hourly_agg = df.groupby('hour').agg({
    'grid_demand': ['mean', 'std', 'min', 'max'],
    'solar': ['mean', 'std'],
    'wind': ['mean', 'std'],
    'EV_load': ['mean', 'std'],
    'grid_stress': ['mean', 'std'],
    'risk_score': ['mean', 'std'],
    'renewable_share': 'mean'
}).reset_index()

hourly_agg.columns = ['_'.join(col).strip('_') for col in hourly_agg.columns.values]
hourly_agg.to_csv('data/tableau/agse_hourly_patterns.csv', index=False)
print(f"✅ Exported: agse_hourly_patterns.csv ({len(hourly_agg)} rows)")

# Export 3: Daily aggregates
daily_agg = df.groupby(df['timestamp'].dt.date).agg({
    'grid_demand': ['mean', 'max'],
    'solar': 'mean',
    'wind': 'mean',
    'EV_load': 'mean',
    'grid_stress': ['mean', 'max'],
    'risk_score': ['mean', 'max'],
    'renewable_share': 'mean'
}).reset_index()

daily_agg.columns = ['date'] + ['_'.join(col).strip('_') for col in daily_agg.columns.values[1:]]
daily_agg.to_csv('data/tableau/agse_daily_summary.csv', index=False)
print(f"✅ Exported: agse_daily_summary.csv ({len(daily_agg)} rows)")

# Export 4: Risk events (high risk periods)
risk_events = df[df['risk_score'] > 75].copy()
risk_events = risk_events[[
    'timestamp', 'year', 'month_name', 'day', 'hour',
    'grid_demand', 'solar', 'wind', 'EV_load',
    'grid_stress', 'predicted_grid_stress',
    'risk_score', 'risk_level', 'renewable_share'
]]
risk_events.to_csv('data/tableau/agse_risk_events.csv', index=False)
print(f"✅ Exported: agse_risk_events.csv ({len(risk_events)} rows)")

# Export 5: Monthly summary
df_temp = df.copy()
df_temp['year_col'] = df_temp['timestamp'].dt.year
df_temp['month_col'] = df_temp['timestamp'].dt.month

monthly_agg = df_temp.groupby(['year_col', 'month_col']).agg({
    'grid_demand': ['mean', 'max'],
    'solar': 'mean',
    'wind': 'mean',
    'EV_load': 'mean',
    'grid_stress': ['mean', 'max'],
    'risk_score': 'mean',
    'renewable_share': 'mean'
}).reset_index()

monthly_agg.columns = ['year', 'month', 'grid_demand_mean', 'grid_demand_max', 'solar_mean',
                       'wind_mean', 'EV_load_mean', 'grid_stress_mean', 'grid_stress_max',
                       'risk_score_mean', 'renewable_share_mean']
monthly_agg['year_month'] = monthly_agg['year'].astype(str) + '-' + monthly_agg['month'].astype(str).str.zfill(2)
monthly_agg.to_csv('data/tableau/agse_monthly_summary.csv', index=False)
print(f"✅ Exported: agse_monthly_summary.csv ({len(monthly_agg)} rows)")

# Create data dictionary
print("\n[5/5] Creating data dictionary...")
data_dict = {
    'Column': [
        'timestamp', 'year', 'month', 'month_name', 'day', 'hour', 'day_of_week', 'day_name',
        'grid_demand', 'solar', 'wind', 'price', 'EV_load', 'prosumer_solar', 'prosumer_demand',
        'net_load', 'grid_stress', 'predicted_grid_stress', 'renewable_share',
        'risk_score', 'risk_level', 'is_peak_hour', 'is_weekend'
    ],
    'Description': [
        'Timestamp (hourly)', 'Year', 'Month (1-12)', 'Month name', 'Day of month', 'Hour (0-23)',
        'Day of week (0-6)', 'Day name',
        'Total electricity demand (MW)', 'Solar generation (MW)', 'Wind generation (MW)',
        'Electricity price (EUR/MWh)', 'EV charging load (MW)', 'Distributed solar (kW)',
        'Prosumer demand (kW)', 'Net load = demand - renewables (MW)',
        'Grid stress = net_load + EV_load (MW)', 'ML predicted grid stress (MW)',
        'Renewable penetration (0-1)', 'Risk score (0-100)', 'Risk level (LOW/MODERATE/HIGH/CRITICAL)',
        'Peak hour indicator (5-9 PM)', 'Weekend indicator'
    ],
    'Type': [
        'DateTime', 'Integer', 'Integer', 'String', 'Integer', 'Integer', 'Integer', 'String',
        'Float', 'Float', 'Float', 'Float', 'Float', 'Float', 'Float',
        'Float', 'Float', 'Float', 'Float',
        'Float', 'String', 'Boolean', 'Boolean'
    ],
    'Use_In_Tableau': [
        'Date dimension', 'Filter', 'Filter', 'Filter', 'Filter', 'X-axis', 'Filter', 'Filter',
        'Measure', 'Measure', 'Measure', 'Measure', 'Measure', 'Measure', 'Measure',
        'Measure', 'Measure (target)', 'Measure (prediction)', 'Measure',
        'Color/Size', 'Color/Filter', 'Filter', 'Filter'
    ]
}

dict_df = pd.DataFrame(data_dict)
dict_df.to_csv('data/tableau/data_dictionary.csv', index=False)
print(f"✅ Exported: data_dictionary.csv")

print("\n" + "="*70)
print("EXPORT COMPLETE ✅")
print("="*70)
print(f"\nFiles exported to: data/tableau/")
print(f"  1. agse_main_dataset.csv       - Main dataset with predictions")
print(f"  2. agse_hourly_patterns.csv    - Hourly aggregates")
print(f"  3. agse_daily_summary.csv      - Daily aggregates")
print(f"  4. agse_risk_events.csv        - High risk periods only")
print(f"  5. agse_monthly_summary.csv    - Monthly aggregates")
print(f"  6. data_dictionary.csv         - Column descriptions")
print(f"\nReady for Tableau import!")
