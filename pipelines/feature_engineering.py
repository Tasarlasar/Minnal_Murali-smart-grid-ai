import pandas as pd
from sqlalchemy import create_engine
import os
import numpy as np

# Database connection
DB_USER = os.getenv('DB_USER', 'home')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'smart_grid')

engine = create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

print("Engineering features...")

# Load merged dataset
df = pd.read_sql('SELECT * FROM merged_dataset', engine)
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Feature 1: Net grid load (demand minus renewable generation)
df['net_load'] = df['grid_demand'] - (df['solar'] + df['wind'])

# Feature 2: Grid stress index (net load plus EV demand)
df['grid_stress'] = df['net_load'] + df['EV_load']

# Feature 3: Renewable penetration (renewable share of total demand)
df['renewable_share'] = np.where(
    df['grid_demand'] > 0,
    (df['solar'] + df['wind']) / df['grid_demand'],
    0
)
df['renewable_share'] = df['renewable_share'].clip(0, 1)

# Feature 4: Demand lag features
df = df.sort_values('timestamp')
df['demand_lag_1h'] = df['grid_demand'].shift(1)
df['demand_lag_24h'] = df['grid_demand'].shift(24)

# Feature 5: Time-based features
df['hour'] = df['timestamp'].dt.hour
df['day_of_week'] = df['timestamp'].dt.dayofweek
df['month'] = df['timestamp'].dt.month
df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)

# Feature 6: Rolling statistics
df['demand_rolling_mean_24h'] = df['grid_demand'].rolling(window=24, min_periods=1).mean()
df['demand_rolling_std_24h'] = df['grid_demand'].rolling(window=24, min_periods=1).std()

# Feature 7: Peak demand indicator
df['is_peak_hour'] = ((df['hour'] >= 17) & (df['hour'] <= 21)).astype(int)

# Feature 8: Renewable volatility
df['solar_change'] = df['solar'].diff().abs()
df['wind_change'] = df['wind'].diff().abs()

# Fill NaN values from lag and rolling features
df = df.ffill().bfill()

# Store in database
df.to_sql('master_dataset', engine, if_exists='replace', index=False)

print(f"✓ Feature engineering complete: {len(df)} rows, {len(df.columns)} features")
print(f"\nFeatures added:")
print("  - net_load: demand minus renewable generation")
print("  - grid_stress: net load plus EV demand")
print("  - renewable_share: renewable penetration ratio")
print("  - demand_lag_1h, demand_lag_24h: lagged demand")
print("  - hour, day_of_week, month, is_weekend: temporal features")
print("  - demand_rolling_mean_24h, demand_rolling_std_24h: rolling statistics")
print("  - is_peak_hour: peak demand indicator")
print("  - solar_change, wind_change: renewable volatility")
