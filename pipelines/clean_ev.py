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

print("Cleaning EV dataset...")

try:
    # Load raw data
    df = pd.read_sql('SELECT * FROM raw_ev', engine)
    
    # Identify timestamp column
    timestamp_cols = [col for col in df.columns if 'time' in col.lower() or 'date' in col.lower()]
    if timestamp_cols:
        timestamp_col = timestamp_cols[0]
    else:
        timestamp_col = df.columns[0]
    
    df['timestamp'] = pd.to_datetime(df[timestamp_col], errors='coerce')
    
    # Identify load columns (sum all EV charging columns)
    load_cols = [col for col in df.columns if 'load' in col.lower() or 'power' in col.lower() or 'kw' in col.lower()]
    
    if load_cols:
        df['EV_load'] = df[load_cols].sum(axis=1)
    else:
        # Use second column as load
        df['EV_load'] = pd.to_numeric(df[df.columns[1]], errors='coerce')
    
    # Create cleaned dataframe
    cleaned = df[['timestamp', 'EV_load']].copy()
    
    # Remove rows with invalid timestamps
    cleaned = cleaned.dropna(subset=['timestamp'])
    
    # Remove duplicates
    cleaned = cleaned.drop_duplicates(subset=['timestamp'])
    
    # Remove negative values
    cleaned['EV_load'] = cleaned['EV_load'].clip(lower=0)
    
    # Handle missing values
    cleaned = cleaned.sort_values('timestamp')
    cleaned['EV_load'] = cleaned['EV_load'].fillna(0)
    
    # Resample to hourly (sum for energy consumption)
    cleaned = cleaned.set_index('timestamp').resample('h').sum().reset_index()
    
    # Store in database
    cleaned.to_sql('processed_ev', engine, if_exists='replace', index=False)
    
    print(f"✓ Cleaned EV data: {len(cleaned)} rows")
    print(f"  Date range: {cleaned['timestamp'].min()} to {cleaned['timestamp'].max()}")
    
except Exception as e:
    print(f"✗ Failed to clean EV data: {str(e)}")
