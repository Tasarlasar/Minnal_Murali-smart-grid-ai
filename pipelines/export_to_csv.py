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

print("Exporting master dataset to CSV...")

# Load master dataset
df = pd.read_sql('SELECT * FROM master_dataset', engine)

# Export to CSV
output_path = 'data/merged/smart_grid_master_dataset.csv'
os.makedirs(os.path.dirname(output_path), exist_ok=True)
df.to_csv(output_path, index=False)

print(f"✓ Exported {len(df)} rows to {output_path}")
print(f"\nDataset preview:")
print(df.head(10))
print(f"\nColumns: {list(df.columns)}")
print(f"\nShape: {df.shape}")
