# Smart Grid AI - Data Pipeline

Complete automated data pipeline for smart-grid machine learning system. Creates a master dataset representing grid demand, renewable generation, EV charging demand, electricity prices, and prosumer solar production.

## Project Structure

```
smart-grid-ai/
├── data/
│   ├── raw/          # Raw downloaded data
│   ├── processed/    # Cleaned individual datasets
│   └── merged/       # Final merged dataset
├── pipelines/        # Data processing scripts
├── models/           # ML models (future)
└── dashboard/        # Visualization dashboard (future)
```

## Data Sources

1. **OPSD** - Grid demand, renewable generation, prices
2. **PJM** - Regional grid load data
3. **NREL** - EV charging load profiles
4. **Pecan Street** - Prosumer smart-meter data

## Pipeline Steps

1. `download_data.py` - Download raw datasets
2. `clean_opsd.py` - Clean OPSD dataset
3. `clean_pjm.py` - Clean PJM dataset
4. `clean_ev.py` - Clean EV charging data
5. `clean_pecan.py` - Clean prosumer data
6. `merge_datasets.py` - Merge all datasets
7. `feature_engineering.py` - Create ML features
8. `data_validation.py` - Validate final dataset

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure PostgreSQL

```bash
# Start PostgreSQL
brew services start postgresql@15

# Create database
createdb smart_grid
```

### 3. Configure Environment

Copy `.env.example` to `.env` and update:

```bash
DB_USER=your_username
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=smart_grid
```

## Usage

### Run Complete Pipeline

```bash
python pipelines/run_pipeline.py
```

### Run Individual Steps

```bash
python pipelines/download_data.py
python pipelines/clean_opsd.py
# ... etc
```

## Output Dataset

The final dataset is stored in PostgreSQL table `master_dataset` with schema:

| Column | Description |
|--------|-------------|
| timestamp | Hourly timestamp |
| grid_demand | Total electricity demand (MW) |
| solar | Solar generation (MW) |
| wind | Wind generation (MW) |
| price | Electricity price (EUR/MWh) |
| EV_load | EV charging demand (MW) |
| prosumer_solar | Distributed solar generation (kW) |
| prosumer_demand | Prosumer electricity demand (kW) |
| net_load | Demand minus renewables |
| grid_stress | Net load plus EV demand |
| renewable_share | Renewable penetration ratio |
| demand_lag_1h | Demand 1 hour ago |
| demand_lag_24h | Demand 24 hours ago |
| hour | Hour of day (0-23) |
| day_of_week | Day of week (0-6) |
| month | Month (1-12) |
| is_weekend | Weekend indicator |
| is_peak_hour | Peak hour indicator (5-9 PM) |
| demand_rolling_mean_24h | 24h rolling mean demand |
| demand_rolling_std_24h | 24h rolling std demand |
| solar_change | Solar generation volatility |
| wind_change | Wind generation volatility |

## Features for ML

The pipeline creates features for detecting:
- Grid stress from renewable volatility
- EV charging demand spikes
- Demand-supply imbalance
- Peak load periods
- Renewable penetration levels

## Database Tables

- `raw_opsd` - Raw OPSD data
- `raw_pjm` - Raw PJM data
- `raw_ev` - Raw EV data
- `raw_pecan` - Raw Pecan Street data
- `processed_opsd` - Cleaned OPSD
- `processed_pjm` - Cleaned PJM
- `processed_ev` - Cleaned EV
- `processed_pecan` - Cleaned Pecan
- `merged_dataset` - Merged data
- `master_dataset` - Final dataset with features
- `validation_report` - Data quality report

## Validation

The pipeline validates:
- No missing timestamps
- No negative energy values
- Statistical distributions
- Data completeness
- Duplicate detection
- Correlation analysis

## Next Steps

1. Build ML models for grid stress prediction
2. Create visualization dashboard
3. Deploy real-time monitoring system
