#!/usr/bin/env python3
"""
Database Query Utility

Quick queries to explore the smart grid dataset
"""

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

def list_tables():
    """List all tables in database"""
    query = """
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public'
    ORDER BY table_name;
    """
    tables = pd.read_sql(query, engine)
    print("\n📊 Available Tables:")
    for table in tables['table_name']:
        count_query = f"SELECT COUNT(*) as count FROM {table}"
        count = pd.read_sql(count_query, engine)['count'][0]
        print(f"  • {table}: {count:,} rows")

def show_sample_data(table='master_dataset', n=5):
    """Show sample data from a table"""
    query = f"SELECT * FROM {table} LIMIT {n}"
    df = pd.read_sql(query, engine)
    print(f"\n📋 Sample data from {table}:")
    print(df)

def show_statistics():
    """Show key statistics"""
    query = """
    SELECT 
        COUNT(*) as total_records,
        MIN(timestamp) as start_date,
        MAX(timestamp) as end_date,
        AVG(grid_demand) as avg_demand,
        AVG(solar) as avg_solar,
        AVG(wind) as avg_wind,
        AVG(renewable_share) as avg_renewable_share,
        MAX(grid_stress) as max_grid_stress
    FROM master_dataset
    """
    stats = pd.read_sql(query, engine)
    print("\n📈 Dataset Statistics:")
    for col in stats.columns:
        print(f"  {col}: {stats[col][0]}")

def find_peak_stress_events(top_n=10):
    """Find top grid stress events"""
    query = f"""
    SELECT 
        timestamp,
        grid_demand,
        solar,
        wind,
        "EV_load",
        grid_stress,
        renewable_share
    FROM master_dataset
    ORDER BY grid_stress DESC
    LIMIT {top_n}
    """
    events = pd.read_sql(query, engine)
    print(f"\n⚠️  Top {top_n} Grid Stress Events:")
    print(events)

def hourly_patterns():
    """Show average demand by hour"""
    query = """
    SELECT 
        hour,
        AVG(grid_demand) as avg_demand,
        AVG(solar) as avg_solar,
        AVG(wind) as avg_wind,
        AVG("EV_load") as avg_ev_load
    FROM master_dataset
    GROUP BY hour
    ORDER BY hour
    """
    patterns = pd.read_sql(query, engine)
    print("\n🕐 Hourly Patterns:")
    print(patterns)

if __name__ == '__main__':
    print("="*60)
    print("SMART GRID DATABASE QUERY UTILITY")
    print("="*60)
    
    list_tables()
    show_statistics()
    show_sample_data()
    find_peak_stress_events(5)
    hourly_patterns()
