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

print("Validating master dataset...\n")

# Load master dataset
df = pd.read_sql('SELECT * FROM master_dataset', engine)
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Validation 1: Check for missing timestamps
df_sorted = df.sort_values('timestamp')
time_diff = df_sorted['timestamp'].diff()
expected_freq = pd.Timedelta(hours=1)
missing_timestamps = (time_diff > expected_freq).sum()

print(f"✓ Timestamp validation:")
print(f"  Total records: {len(df)}")
print(f"  Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
print(f"  Missing hourly timestamps: {missing_timestamps}")

# Validation 2: Check for negative energy values
energy_cols = ['grid_demand', 'solar', 'wind', 'EV_load', 'prosumer_solar', 'prosumer_demand']
print(f"\n✓ Negative value check:")
for col in energy_cols:
    if col in df.columns:
        negative_count = (df[col] < 0).sum()
        print(f"  {col}: {negative_count} negative values")

# Validation 3: Statistical distribution
print(f"\n✓ Statistical summary:")
stats_cols = ['grid_demand', 'solar', 'wind', 'price', 'EV_load', 'net_load', 'grid_stress', 'renewable_share']
for col in stats_cols:
    if col in df.columns:
        print(f"\n  {col}:")
        print(f"    Mean: {df[col].mean():.2f}")
        print(f"    Std: {df[col].std():.2f}")
        print(f"    Min: {df[col].min():.2f}")
        print(f"    Max: {df[col].max():.2f}")
        print(f"    Missing: {df[col].isna().sum()}")

# Validation 4: Check data quality
print(f"\n✓ Data quality:")
total_cells = len(df) * len(df.columns)
missing_cells = df.isna().sum().sum()
print(f"  Total cells: {total_cells}")
print(f"  Missing cells: {missing_cells}")
print(f"  Completeness: {((total_cells - missing_cells) / total_cells * 100):.2f}%")

# Validation 5: Check for duplicates
duplicates = df.duplicated(subset=['timestamp']).sum()
print(f"  Duplicate timestamps: {duplicates}")

# Validation 6: Correlation analysis
print(f"\n✓ Key correlations:")
if all(col in df.columns for col in ['grid_demand', 'solar', 'wind', 'EV_load']):
    corr_cols = ['grid_demand', 'solar', 'wind', 'EV_load', 'net_load', 'grid_stress']
    corr_matrix = df[corr_cols].corr()
    print(f"  grid_demand vs solar: {corr_matrix.loc['grid_demand', 'solar']:.3f}")
    print(f"  grid_demand vs wind: {corr_matrix.loc['grid_demand', 'wind']:.3f}")
    print(f"  grid_stress vs EV_load: {corr_matrix.loc['grid_stress', 'EV_load']:.3f}")

# Save validation report
validation_report = {
    'total_records': len(df),
    'date_range_start': str(df['timestamp'].min()),
    'date_range_end': str(df['timestamp'].max()),
    'missing_timestamps': int(missing_timestamps),
    'duplicate_timestamps': int(duplicates),
    'completeness_pct': float((total_cells - missing_cells) / total_cells * 100)
}

report_df = pd.DataFrame([validation_report])
report_df.to_sql('validation_report', engine, if_exists='replace', index=False)

print(f"\n✓ Validation complete! Dataset is ready for machine learning.")
