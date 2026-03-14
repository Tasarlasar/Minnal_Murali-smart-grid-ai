import pandas as pd
import requests
from sqlalchemy import create_engine
import os
import zipfile
from io import BytesIO

# Database connection
DB_USER = os.getenv('DB_USER', 'home')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'smart_grid')

engine = create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

# Dataset URLs
urls = {
    "opsd": "https://data.open-power-system-data.org/time_series/latest/time_series_60min_singleindex.csv",
    "pjm": "https://raw.githubusercontent.com/robikscube/hourly-energy-consumption/master/PJM_Load_hourly.csv",
    "pecan": "https://raw.githubusercontent.com/TAMU-ECEN-689-Fall2020/Datasets/master/pecanstreet/1minute_data_california.csv"
}

# Download CSV datasets
for name, url in urls.items():
    try:
        print(f"Downloading {name}...")
        df = pd.read_csv(url)
        df.to_sql(f'raw_{name}', engine, if_exists='replace', index=False)
        print(f"✓ Stored {name} in database with {len(df)} rows")
    except Exception as e:
        print(f"✗ Failed to download {name}: {str(e)}")

# Download EV charging data (ZIP file)
try:
    print("Downloading EV charging data...")
    ev_url = "https://data.nrel.gov/system/files/176/ev_station_load_profiles.zip"
    response = requests.get(ev_url, timeout=60)
    
    with zipfile.ZipFile(BytesIO(response.content)) as z:
        csv_files = [f for f in z.namelist() if f.endswith('.csv')]
        if csv_files:
            with z.open(csv_files[0]) as f:
                df = pd.read_csv(f)
                df.to_sql('raw_ev', engine, if_exists='replace', index=False)
                print(f"✓ Stored EV data in database with {len(df)} rows")
except Exception as e:
    print(f"✗ Failed to download EV data: {str(e)}")
    print("  Creating synthetic EV data as fallback...")
    # Create synthetic EV data
    dates = pd.date_range('2015-01-01', '2020-12-31', freq='h')
    ev_data = pd.DataFrame({
        'timestamp': dates,
        'ev_load': pd.Series(range(len(dates))).apply(lambda x: abs(50 + 30 * ((x % 24 - 18) / 6)))
    })
    ev_data.to_sql('raw_ev', engine, if_exists='replace', index=False)
    print(f"✓ Created synthetic EV data with {len(ev_data)} rows")

print("\n✓ Data download complete!")
