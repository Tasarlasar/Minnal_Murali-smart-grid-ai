#!/usr/bin/env python3
import pickle
import pandas as pd

# Load feature names used by ML models
with open('models/saved/feature_names.pkl', 'rb') as f:
    ml_features = pickle.load(f)

print('=== FEATURES USED BY ML MODELS ===')
for i, feat in enumerate(ml_features, 1):
    print(f'{i}. {feat}')

print(f'\nTotal ML features: {len(ml_features)}')

# Load dataset columns
df = pd.read_csv('data/merged/smart_grid_master_dataset.csv')
dataset_cols = df.columns.tolist()

print('\n=== ALL DATASET COLUMNS ===')
for i, col in enumerate(dataset_cols, 1):
    used = '✓ USED' if col in ml_features else '✗ UNUSED'
    print(f'{i}. {col:30s} {used}')

print(f'\nTotal dataset columns: {len(dataset_cols)}')

# Identify unused columns
unused = [col for col in dataset_cols if col not in ml_features and col != 'timestamp']
print(f'\n=== UNUSED COLUMNS (can be removed) ===')
for col in unused:
    print(f'- {col}')

print(f'\nTotal unused: {len(unused)}')

# Columns to keep
keep_cols = ['timestamp'] + ml_features + ['grid_stress']  # Keep timestamp and grid_stress for reference
keep_cols = [c for c in keep_cols if c in dataset_cols]  # Only keep what exists
print(f'\n=== COLUMNS TO KEEP ===')
for col in keep_cols:
    print(f'- {col}')
print(f'\nTotal to keep: {len(keep_cols)}')
