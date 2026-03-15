import pandas as pd
from sqlalchemy import create_engine
import os

# Database connection
DB_USER = os.getenv('DB_USER', 'home')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'smart_grid')

engine = create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

print("Merging datasets...")

# Load all processed datasets
opsd = pd.read_sql('SELECT * FROM processed_opsd', engine)
opsd['timestamp'] = pd.to_datetime(opsd['timestamp']).dt.tz_localize(None)

try:
    pjm = pd.read_sql('SELECT * FROM processed_pjm', engine)
    pjm['timestamp'] = pd.to_datetime(pjm['timestamp']).dt.tz_localize(None)
except:
    print("  PJM data not available")
    pjm = pd.DataFrame(columns=['timestamp', 'grid_demand'])

try:
    ev = pd.read_sql('SELECT * FROM processed_ev', engine)
    ev['timestamp'] = pd.to_datetime(ev['timestamp']).dt.tz_localize(None)
except:
    print("  EV data not available")
    ev = pd.DataFrame(columns=['timestamp', 'EV_load'])

try:
    pecan = pd.read_sql('SELECT * FROM processed_pecan', engine)
    pecan['timestamp'] = pd.to_datetime(pecan['timestamp']).dt.tz_localize(None)
except:
    print("  Pecan data not available")
    pecan = pd.DataFrame(columns=['timestamp', 'prosumer_solar', 'prosumer_demand'])

# Start with OPSD as base (most complete dataset)
merged = opsd.copy()

# Merge PJM data (use PJM grid_demand if OPSD is missing)
if not pjm.empty:
    merged = merged.merge(pjm, on='timestamp', how='left', suffixes=('', '_pjm'))
    if 'grid_demand_pjm' in merged.columns:
        merged['grid_demand'] = merged['grid_demand'].fillna(merged['grid_demand_pjm'])
        merged = merged.drop(columns=['grid_demand_pjm'])

# Merge EV data
if not ev.empty:
    merged = merged.merge(ev, on='timestamp', how='left')
else:
    merged['EV_load'] = 0

# Merge Pecan data
if not pecan.empty:
    merged = merged.merge(pecan, on='timestamp', how='left')
else:
    merged['prosumer_solar'] = 0
    merged['prosumer_demand'] = 0

# Fill missing values with 0 for load columns
for col in ['EV_load', 'prosumer_solar', 'prosumer_demand']:
    if col in merged.columns:
        merged[col] = merged[col].fillna(0)

# Ensure all required columns exist
required_cols = ['timestamp', 'grid_demand', 'solar', 'wind', 'price', 'EV_load', 'prosumer_solar', 'prosumer_demand']
for col in required_cols:
    if col not in merged.columns:
        merged[col] = 0

# Select and order columns
merged = merged[required_cols]

# Sort by timestamp
merged = merged.sort_values('timestamp').reset_index(drop=True)

# Store in database
merged.to_sql('merged_dataset', engine, if_exists='replace', index=False)

print(f"✓ Merged dataset created: {len(merged)} rows")
print(f"  Date range: {merged['timestamp'].min()} to {merged['timestamp'].max()}")
print(f"  Columns: {', '.join(merged.columns)}")
