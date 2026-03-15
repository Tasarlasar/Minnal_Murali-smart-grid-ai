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

print("Cleaning Pecan Street dataset...")

try:
    # Load raw data
    df = pd.read_sql('SELECT * FROM raw_pecan', engine)
    
    # Identify timestamp column
    timestamp_cols = [col for col in df.columns if 'time' in col.lower() or 'date' in col.lower()]
    if timestamp_cols:
        timestamp_col = timestamp_cols[0]
    else:
        timestamp_col = df.columns[0]
    
    df['timestamp'] = pd.to_datetime(df[timestamp_col], errors='coerce')
    
    # Identify solar and demand columns
    solar_cols = [col for col in df.columns if 'solar' in col.lower() or 'pv' in col.lower()]
    demand_cols = [col for col in df.columns if 'use' in col.lower() or 'grid' in col.lower() or 'demand' in col.lower()]
    
    # Aggregate prosumer solar generation
    if solar_cols:
        df['prosumer_solar'] = df[solar_cols].sum(axis=1)
    else:
        df['prosumer_solar'] = 0
    
    # Aggregate prosumer demand
    if demand_cols:
        df['prosumer_demand'] = df[demand_cols].sum(axis=1)
    else:
        # Use total consumption columns
        consumption_cols = [col for col in df.columns if col not in [timestamp_col] and df[col].dtype in ['float64', 'int64']]
        if consumption_cols:
            df['prosumer_demand'] = df[consumption_cols].sum(axis=1)
        else:
            df['prosumer_demand'] = 0
    
    # Create cleaned dataframe
    cleaned = df[['timestamp', 'prosumer_solar', 'prosumer_demand']].copy()
    
    # Remove rows with invalid timestamps
    cleaned = cleaned.dropna(subset=['timestamp'])
    
    # Remove duplicates
    cleaned = cleaned.drop_duplicates(subset=['timestamp'])
    
    # Remove negative values
    cleaned['prosumer_solar'] = cleaned['prosumer_solar'].clip(lower=0)
    cleaned['prosumer_demand'] = cleaned['prosumer_demand'].clip(lower=0)
    
    # Handle missing values
    cleaned = cleaned.sort_values('timestamp')
    cleaned = cleaned.fillna(0)
    
    # Resample to hourly (mean for minute-level data)
    cleaned = cleaned.set_index('timestamp').resample('h').mean().reset_index()
    
    # Store in database
    cleaned.to_sql('processed_pecan', engine, if_exists='replace', index=False)
    
    print(f"✓ Cleaned Pecan Street data: {len(cleaned)} rows")
    print(f"  Date range: {cleaned['timestamp'].min()} to {cleaned['timestamp'].max()}")
    
except Exception as e:
    print(f"✗ Failed to clean Pecan Street data: {str(e)}")
