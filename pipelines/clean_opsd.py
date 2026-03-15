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

print("Cleaning OPSD dataset...")

# Load raw data
df = pd.read_sql('SELECT * FROM raw_opsd', engine)

# Convert timestamp to datetime
df['timestamp'] = pd.to_datetime(df['utc_timestamp'])

# Select relevant columns (grid demand, solar, wind, price)
# OPSD columns vary by country - we'll use DE (Germany) as primary
columns_map = {
    'DE_load_actual_entsoe_transparency': 'grid_demand',
    'DE_solar_generation_actual': 'solar',
    'DE_wind_generation_actual': 'wind',
    'DE_price_day_ahead': 'price'
}

# Create cleaned dataframe
cleaned = pd.DataFrame()
cleaned['timestamp'] = df['timestamp']

for old_col, new_col in columns_map.items():
    if old_col in df.columns:
        cleaned[new_col] = df[old_col]
    else:
        cleaned[new_col] = None

# Remove duplicates
cleaned = cleaned.drop_duplicates(subset=['timestamp'])

# Remove negative values
for col in ['grid_demand', 'solar', 'wind']:
    if col in cleaned.columns:
        cleaned[col] = cleaned[col].clip(lower=0)

# Handle missing values - forward fill then backward fill
cleaned = cleaned.sort_values('timestamp')
cleaned = cleaned.ffill().bfill()

# Resample to hourly (already hourly but ensures consistency)
cleaned = cleaned.set_index('timestamp').resample('h').mean().reset_index()

# Store in database
cleaned.to_sql('processed_opsd', engine, if_exists='replace', index=False)

print(f"✓ Cleaned OPSD data: {len(cleaned)} rows")
print(f"  Date range: {cleaned['timestamp'].min()} to {cleaned['timestamp'].max()}")
