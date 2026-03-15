#!/usr/bin/env python3
import pandas as pd
import numpy as np

df = pd.read_csv('data/merged/smart_grid_master_dataset.csv')

print('=== DATASET STATISTICS ===\n')
print(f'Total records: {len(df)}\n')

cols = ['grid_demand', 'solar', 'wind', 'EV_load', 'grid_stress']

for col in cols:
    print(f'{col}:')
    print(f'  min:    {df[col].min():>8.0f} MW')
    print(f'  p5:     {df[col].quantile(0.05):>8.0f} MW')
    print(f'  p25:    {df[col].quantile(0.25):>8.0f} MW')
    print(f'  median: {df[col].median():>8.0f} MW')
    print(f'  p75:    {df[col].quantile(0.75):>8.0f} MW')
    print(f'  p95:    {df[col].quantile(0.95):>8.0f} MW')
    print(f'  p99:    {df[col].quantile(0.99):>8.0f} MW')
    print(f'  max:    {df[col].max():>8.0f} MW')
    print()
