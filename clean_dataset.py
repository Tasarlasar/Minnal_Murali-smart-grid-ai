#!/usr/bin/env python3
"""
Clean dataset by removing unused columns.
Keeps only columns that are actually used by the ML models and system.
"""
import pandas as pd
import os

print("=== CLEANING DATASET ===\n")

# Load original dataset
input_file = 'data/merged/smart_grid_master_dataset.csv'
output_file = 'data/merged/smart_grid_master_dataset_cleaned.csv'
backup_file = 'data/merged/smart_grid_master_dataset_backup.csv'

print(f"Reading: {input_file}")
df = pd.read_csv(input_file)
print(f"Original shape: {df.shape}")
print(f"Original columns: {len(df.columns)}")

# Columns to keep (used by ML models + timestamp for reference + grid_stress as target)
keep_columns = [
    'timestamp',
    'grid_demand',
    'solar',
    'wind',
    'EV_load',
    'renewable_share',
    'demand_lag_1h',
    'demand_lag_24h',
    'hour',
    'day_of_week',
    'month',
    'is_weekend',
    'demand_rolling_mean_24h',
    'demand_rolling_std_24h',
    'is_peak_hour',
    'solar_change',
    'wind_change',
    'grid_stress'  # Keep as target variable
]

# Columns being removed
removed_columns = [col for col in df.columns if col not in keep_columns]

print(f"\n=== REMOVING UNUSED COLUMNS ===")
for col in removed_columns:
    print(f"  - {col}")

# Create cleaned dataset
df_cleaned = df[keep_columns].copy()

print(f"\n=== CLEANED DATASET ===")
print(f"New shape: {df_cleaned.shape}")
print(f"New columns: {len(df_cleaned.columns)}")
print(f"Columns removed: {len(removed_columns)}")
print(f"Size reduction: {len(removed_columns) / len(df.columns) * 100:.1f}%")

# Backup original file
if os.path.exists(input_file):
    print(f"\n=== CREATING BACKUP ===")
    print(f"Backing up original to: {backup_file}")
    df.to_csv(backup_file, index=False)
    print("✓ Backup created")

# Save cleaned dataset
print(f"\n=== SAVING CLEANED DATASET ===")
print(f"Saving to: {output_file}")
df_cleaned.to_csv(output_file, index=False)
print("✓ Cleaned dataset saved")

# Replace original with cleaned version
print(f"\n=== REPLACING ORIGINAL ===")
print(f"Replacing {input_file} with cleaned version")
df_cleaned.to_csv(input_file, index=False)
print("✓ Original file updated")

# Show sample
print(f"\n=== SAMPLE DATA (first 3 rows) ===")
print(df_cleaned.head(3).to_string())

# Show statistics
print(f"\n=== DATASET STATISTICS ===")
print(f"Total records: {len(df_cleaned):,}")
print(f"Date range: {df_cleaned['timestamp'].min()} to {df_cleaned['timestamp'].max()}")
print(f"Memory usage: {df_cleaned.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")

print("\n✅ DATASET CLEANING COMPLETE")
print(f"\nFiles created:")
print(f"  - {output_file} (cleaned version)")
print(f"  - {backup_file} (original backup)")
print(f"  - {input_file} (updated with cleaned data)")
