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

print("Cleaning PJM dataset...")

try:
    # Load raw data
    df = pd.read_sql('SELECT * FROM raw_pjm', engine)
    
    # Convert timestamp to datetime
    timestamp_col = df.columns[0]  # First column is usually timestamp
    df['timestamp'] = pd.to_datetime(df[timestamp_col])
    
    # Get load column (usually second column)
    load_col = df.columns[1]
    df['grid_demand'] = pd.to_numeric(df[load_col], errors='coerce')
    
    # Create cleaned dataframe
    cleaned = df[['timestamp', 'grid_demand']].copy()
    
    # Remove duplicates
    cleaned = cleaned.drop_duplicates(subset=['timestamp'])
    
    # Remove negative values
    cleaned['grid_demand'] = cleaned['grid_demand'].clip(lower=0)
    
    # Handle missing values
    cleaned = cleaned.sort_values('timestamp')
    cleaned = cleaned.ffill().bfill()
    
    # Resample to hourly
    cleaned = cleaned.set_index('timestamp').resample('h').mean().reset_index()
    
    # Store in database
    cleaned.to_sql('processed_pjm', engine, if_exists='replace', index=False)
    
    print(f"✓ Cleaned PJM data: {len(cleaned)} rows")
    print(f"  Date range: {cleaned['timestamp'].min()} to {cleaned['timestamp'].max()}")
    
except Exception as e:
    print(f"✗ Failed to clean PJM data: {str(e)}")
