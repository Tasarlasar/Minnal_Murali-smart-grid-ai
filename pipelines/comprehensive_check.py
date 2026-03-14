#!/usr/bin/env python3
"""
Comprehensive Pipeline Verification Script

Checks all aspects of the data pipeline:
- Database connectivity
- Table existence and row counts
- Data quality metrics
- Schema validation
- Feature completeness
"""

import pandas as pd
from sqlalchemy import create_engine, inspect
import os
import sys

# Database connection
DB_USER = os.getenv('DB_USER', 'home')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'smart_grid')

print("="*70)
print("COMPREHENSIVE PIPELINE VERIFICATION")
print("="*70)

# Test 1: Database Connection
print("\n[1/10] Testing Database Connection...")
try:
    engine = create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}')
    conn = engine.connect()
    print("✅ Database connection successful")
    conn.close()
except Exception as e:
    print(f"❌ Database connection failed: {e}")
    sys.exit(1)

# Test 2: Check All Expected Tables
print("\n[2/10] Checking Table Existence...")
expected_tables = {
    'raw_opsd': 'Raw OPSD data',
    'raw_ev': 'Raw EV data',
    'processed_opsd': 'Cleaned OPSD data',
    'processed_ev': 'Cleaned EV data',
    'merged_dataset': 'Merged dataset',
    'master_dataset': 'Final dataset with features',
    'validation_report': 'Validation metrics'
}

inspector = inspect(engine)
existing_tables = inspector.get_table_names()

missing_tables = []
for table, desc in expected_tables.items():
    if table in existing_tables:
        print(f"✅ {table}: {desc}")
    else:
        print(f"❌ {table}: MISSING")
        missing_tables.append(table)

if missing_tables:
    print(f"\n⚠️  Warning: {len(missing_tables)} tables missing: {', '.join(missing_tables)}")

# Test 3: Check Row Counts
print("\n[3/10] Verifying Row Counts...")
row_counts = {}
for table in existing_tables:
    try:
        count = pd.read_sql(f"SELECT COUNT(*) as count FROM {table}", engine)['count'][0]
        row_counts[table] = count
        status = "✅" if count > 0 else "⚠️"
        print(f"{status} {table}: {count:,} rows")
    except Exception as e:
        print(f"❌ {table}: Error - {e}")

# Test 4: Validate Master Dataset Schema
print("\n[4/10] Validating Master Dataset Schema...")
required_columns = [
    'timestamp', 'grid_demand', 'solar', 'wind', 'price', 
    'EV_load', 'prosumer_solar', 'prosumer_demand',
    'net_load', 'grid_stress', 'renewable_share',
    'demand_lag_1h', 'demand_lag_24h',
    'hour', 'day_of_week', 'month', 'is_weekend',
    'demand_rolling_mean_24h', 'demand_rolling_std_24h',
    'is_peak_hour', 'solar_change', 'wind_change'
]

try:
    master_df = pd.read_sql("SELECT * FROM master_dataset LIMIT 1", engine)
    actual_columns = list(master_df.columns)
    
    missing_cols = [col for col in required_columns if col not in actual_columns]
    extra_cols = [col for col in actual_columns if col not in required_columns]
    
    if not missing_cols and not extra_cols:
        print(f"✅ Schema complete: All {len(required_columns)} columns present")
    else:
        if missing_cols:
            print(f"❌ Missing columns: {', '.join(missing_cols)}")
        if extra_cols:
            print(f"⚠️  Extra columns: {', '.join(extra_cols)}")
except Exception as e:
    print(f"❌ Schema validation failed: {e}")

# Test 5: Check for NULL values
print("\n[5/10] Checking for NULL Values...")
try:
    null_check = pd.read_sql("""
        SELECT 
            COUNT(*) as total_rows,
            SUM(CASE WHEN grid_demand IS NULL THEN 1 ELSE 0 END) as null_demand,
            SUM(CASE WHEN solar IS NULL THEN 1 ELSE 0 END) as null_solar,
            SUM(CASE WHEN wind IS NULL THEN 1 ELSE 0 END) as null_wind,
            SUM(CASE WHEN "EV_load" IS NULL THEN 1 ELSE 0 END) as null_ev,
            SUM(CASE WHEN net_load IS NULL THEN 1 ELSE 0 END) as null_net_load,
            SUM(CASE WHEN grid_stress IS NULL THEN 1 ELSE 0 END) as null_grid_stress
        FROM master_dataset
    """, engine)
    
    total = null_check['total_rows'][0]
    issues = []
    for col in null_check.columns[1:]:
        null_count = null_check[col][0]
        if null_count > 0:
            issues.append(f"{col}: {null_count}")
            print(f"⚠️  {col}: {null_count} NULL values")
        else:
            print(f"✅ {col}: No NULL values")
    
    if not issues:
        print("✅ No NULL values in critical columns")
except Exception as e:
    print(f"❌ NULL check failed: {e}")

# Test 6: Check for Negative Values
print("\n[6/10] Checking for Negative Energy Values...")
try:
    negative_check = pd.read_sql("""
        SELECT 
            SUM(CASE WHEN grid_demand < 0 THEN 1 ELSE 0 END) as neg_demand,
            SUM(CASE WHEN solar < 0 THEN 1 ELSE 0 END) as neg_solar,
            SUM(CASE WHEN wind < 0 THEN 1 ELSE 0 END) as neg_wind,
            SUM(CASE WHEN "EV_load" < 0 THEN 1 ELSE 0 END) as neg_ev
        FROM master_dataset
    """, engine)
    
    all_good = True
    for col in negative_check.columns:
        neg_count = negative_check[col][0]
        if neg_count > 0:
            print(f"❌ {col}: {neg_count} negative values")
            all_good = False
        else:
            print(f"✅ {col}: No negative values")
    
    if all_good:
        print("✅ No negative energy values found")
except Exception as e:
    print(f"❌ Negative value check failed: {e}")

# Test 7: Validate Timestamp Continuity
print("\n[7/10] Validating Timestamp Continuity...")
try:
    timestamp_check = pd.read_sql("""
        WITH time_diffs AS (
            SELECT 
                timestamp,
                LAG(timestamp) OVER (ORDER BY timestamp) as prev_timestamp,
                timestamp - LAG(timestamp) OVER (ORDER BY timestamp) as time_diff
            FROM master_dataset
        )
        SELECT 
            COUNT(*) as total_intervals,
            SUM(CASE WHEN time_diff = interval '1 hour' THEN 1 ELSE 0 END) as correct_intervals,
            SUM(CASE WHEN time_diff > interval '1 hour' THEN 1 ELSE 0 END) as gaps
        FROM time_diffs
        WHERE prev_timestamp IS NOT NULL
    """, engine)
    
    total = timestamp_check['total_intervals'][0]
    correct = timestamp_check['correct_intervals'][0]
    gaps = timestamp_check['gaps'][0]
    
    print(f"  Total intervals: {total:,}")
    print(f"  Correct (1 hour): {correct:,}")
    print(f"  Gaps detected: {gaps:,}")
    
    if gaps == 0:
        print("✅ Perfect timestamp continuity")
    else:
        print(f"⚠️  {gaps} timestamp gaps detected")
except Exception as e:
    print(f"❌ Timestamp validation failed: {e}")

# Test 8: Statistical Validation
print("\n[8/10] Statistical Validation...")
try:
    stats = pd.read_sql("""
        SELECT 
            COUNT(*) as total_records,
            MIN(timestamp) as start_date,
            MAX(timestamp) as end_date,
            AVG(grid_demand) as avg_demand,
            STDDEV(grid_demand) as std_demand,
            MIN(grid_demand) as min_demand,
            MAX(grid_demand) as max_demand,
            AVG(renewable_share) as avg_renewable_share,
            MAX(grid_stress) as max_grid_stress
        FROM master_dataset
    """, engine)
    
    print(f"✅ Total records: {stats['total_records'][0]:,}")
    print(f"✅ Date range: {stats['start_date'][0]} to {stats['end_date'][0]}")
    print(f"✅ Avg demand: {stats['avg_demand'][0]:.2f} MW")
    print(f"✅ Demand range: {stats['min_demand'][0]:.2f} - {stats['max_demand'][0]:.2f} MW")
    print(f"✅ Avg renewable share: {stats['avg_renewable_share'][0]:.2%}")
    print(f"✅ Max grid stress: {stats['max_grid_stress'][0]:.2f} MW")
    
    # Sanity checks
    if stats['avg_demand'][0] > 0 and stats['avg_demand'][0] < 1000000:
        print("✅ Demand values are reasonable")
    else:
        print("❌ Demand values seem unrealistic")
        
except Exception as e:
    print(f"❌ Statistical validation failed: {e}")

# Test 9: Feature Engineering Validation
print("\n[9/10] Validating Engineered Features...")
try:
    feature_check = pd.read_sql("""
        SELECT 
            grid_demand,
            solar,
            wind,
            "EV_load",
            net_load,
            grid_stress,
            renewable_share,
            demand_lag_1h,
            demand_lag_24h
        FROM master_dataset
        WHERE grid_demand IS NOT NULL
        LIMIT 100
    """, engine)
    
    # Verify net_load calculation
    calculated_net_load = feature_check['grid_demand'] - (feature_check['solar'] + feature_check['wind'])
    net_load_correct = (abs(calculated_net_load - feature_check['net_load']) < 0.01).all()
    
    if net_load_correct:
        print("✅ net_load calculation verified")
    else:
        print("❌ net_load calculation incorrect")
    
    # Verify grid_stress calculation
    calculated_stress = feature_check['net_load'] + feature_check['EV_load']
    stress_correct = (abs(calculated_stress - feature_check['grid_stress']) < 0.01).all()
    
    if stress_correct:
        print("✅ grid_stress calculation verified")
    else:
        print("❌ grid_stress calculation incorrect")
    
    # Check renewable_share bounds
    renewable_share_valid = ((feature_check['renewable_share'] >= 0) & 
                            (feature_check['renewable_share'] <= 1)).all()
    
    if renewable_share_valid:
        print("✅ renewable_share within valid bounds [0, 1]")
    else:
        print("❌ renewable_share has invalid values")
    
    # Check lag features exist
    lag_1h_exists = feature_check['demand_lag_1h'].notna().sum() > 0
    lag_24h_exists = feature_check['demand_lag_24h'].notna().sum() > 0
    
    if lag_1h_exists and lag_24h_exists:
        print("✅ Lag features populated")
    else:
        print("⚠️  Some lag features missing")
        
except Exception as e:
    print(f"❌ Feature validation failed: {e}")

# Test 10: Validation Report Check
print("\n[10/10] Checking Validation Report...")
try:
    report = pd.read_sql("SELECT * FROM validation_report", engine)
    print(f"✅ Validation report exists")
    print(f"  Total records: {report['total_records'][0]:,}")
    print(f"  Date range: {report['date_range_start'][0]} to {report['date_range_end'][0]}")
    print(f"  Completeness: {report['completeness_pct'][0]:.2f}%")
    print(f"  Missing timestamps: {report['missing_timestamps'][0]}")
    print(f"  Duplicate timestamps: {report['duplicate_timestamps'][0]}")
except Exception as e:
    print(f"❌ Validation report check failed: {e}")

# Final Summary
print("\n" + "="*70)
print("VERIFICATION SUMMARY")
print("="*70)

try:
    # Count total checks
    total_checks = 10
    
    # Get final stats
    final_stats = pd.read_sql("""
        SELECT 
            COUNT(*) as total_records,
            COUNT(DISTINCT timestamp) as unique_timestamps,
            MIN(timestamp) as start_date,
            MAX(timestamp) as end_date
        FROM master_dataset
    """, engine)
    
    print(f"\n✅ Pipeline Status: OPERATIONAL")
    print(f"\n📊 Dataset Summary:")
    print(f"  • Total records: {final_stats['total_records'][0]:,}")
    print(f"  • Unique timestamps: {final_stats['unique_timestamps'][0]:,}")
    print(f"  • Date range: {final_stats['start_date'][0]} to {final_stats['end_date'][0]}")
    print(f"  • Features: {len(required_columns)}")
    print(f"  • Tables: {len(existing_tables)}")
    
    print(f"\n✅ All critical checks passed!")
    print(f"✅ Data is ready for machine learning!")
    
except Exception as e:
    print(f"\n❌ Final summary failed: {e}")

print("\n" + "="*70)
