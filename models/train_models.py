#!/usr/bin/env python3
"""
AGSE Model Training Pipeline
Trains XGBoost and Random Forest models for grid stress prediction
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import os
import pickle
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import xgboost as xgb
import warnings
warnings.filterwarnings('ignore')

# Database connection
DB_USER = os.getenv('DB_USER', 'home')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'smart_grid')

engine = create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

print("="*70)
print("AGSE MODEL TRAINING PIPELINE")
print("="*70)

# Load data
print("\n[1/6] Loading master dataset...")
df = pd.read_sql('SELECT * FROM master_dataset', engine)
df['timestamp'] = pd.to_datetime(df['timestamp'])
print(f"✅ Loaded {len(df):,} records")

# Prepare features
print("\n[2/6] Preparing features...")
feature_cols = [
    'grid_demand', 'solar', 'wind', 'EV_load',
    'net_load', 'renewable_share',
    'demand_lag_1h', 'demand_lag_24h',
    'hour', 'day_of_week', 'month', 'is_weekend',
    'demand_rolling_mean_24h', 'demand_rolling_std_24h',
    'is_peak_hour', 'solar_change', 'wind_change'
]

target = 'grid_stress'

# Remove rows with NaN
df_clean = df[feature_cols + [target]].dropna()
print(f"✅ Clean dataset: {len(df_clean):,} records")

X = df_clean[feature_cols]
y = df_clean[target]

# Train-test split (80-20)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, shuffle=False
)
print(f"✅ Train: {len(X_train):,} | Test: {len(X_test):,}")

# Train XGBoost model
print("\n[3/6] Training XGBoost model...")
xgb_model = xgb.XGBRegressor(
    n_estimators=100,
    max_depth=6,
    learning_rate=0.1,
    random_state=42,
    n_jobs=-1
)
xgb_model.fit(X_train, y_train)

y_pred_xgb = xgb_model.predict(X_test)
rmse_xgb = np.sqrt(mean_squared_error(y_test, y_pred_xgb))
mae_xgb = mean_absolute_error(y_test, y_pred_xgb)
r2_xgb = r2_score(y_test, y_pred_xgb)

print(f"✅ XGBoost trained")
print(f"   RMSE: {rmse_xgb:.2f}")
print(f"   MAE: {mae_xgb:.2f}")
print(f"   R²: {r2_xgb:.4f}")

# Train Random Forest model
print("\n[4/6] Training Random Forest model...")
rf_model = RandomForestRegressor(
    n_estimators=100,
    max_depth=10,
    random_state=42,
    n_jobs=-1
)
rf_model.fit(X_train, y_train)

y_pred_rf = rf_model.predict(X_test)
rmse_rf = np.sqrt(mean_squared_error(y_test, y_pred_rf))
mae_rf = mean_absolute_error(y_test, y_pred_rf)
r2_rf = r2_score(y_test, y_pred_rf)

print(f"✅ Random Forest trained")
print(f"   RMSE: {rmse_rf:.2f}")
print(f"   MAE: {mae_rf:.2f}")
print(f"   R²: {r2_rf:.4f}")

# Train Isolation Forest for anomaly detection
print("\n[5/6] Training Isolation Forest (anomaly detection)...")
iso_forest = IsolationForest(
    contamination=0.05,
    random_state=42,
    n_jobs=-1
)
iso_forest.fit(X_train)
print(f"✅ Isolation Forest trained")

# Save models
print("\n[6/6] Saving models...")
os.makedirs('models/saved', exist_ok=True)

with open('models/saved/xgb_model.pkl', 'wb') as f:
    pickle.dump(xgb_model, f)

with open('models/saved/rf_model.pkl', 'wb') as f:
    pickle.dump(rf_model, f)

with open('models/saved/iso_forest.pkl', 'wb') as f:
    pickle.dump(iso_forest, f)

# Save feature names
with open('models/saved/feature_names.pkl', 'wb') as f:
    pickle.dump(feature_cols, f)

# Save model metrics
metrics = {
    'xgboost': {'rmse': rmse_xgb, 'mae': mae_xgb, 'r2': r2_xgb},
    'random_forest': {'rmse': rmse_rf, 'mae': mae_rf, 'r2': r2_rf}
}

with open('models/saved/metrics.pkl', 'wb') as f:
    pickle.dump(metrics, f)

print(f"✅ Models saved to models/saved/")

# Feature importance
print("\n" + "="*70)
print("FEATURE IMPORTANCE (XGBoost)")
print("="*70)
importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': xgb_model.feature_importances_
}).sort_values('importance', ascending=False)

for idx, row in importance.head(10).iterrows():
    print(f"  {row['feature']:30s} {row['importance']:.4f}")

print("\n" + "="*70)
print("MODEL TRAINING COMPLETE ✅")
print("="*70)
print(f"\nBest Model: {'XGBoost' if r2_xgb > r2_rf else 'Random Forest'}")
print(f"Prediction Accuracy: {max(r2_xgb, r2_rf)*100:.2f}%")
