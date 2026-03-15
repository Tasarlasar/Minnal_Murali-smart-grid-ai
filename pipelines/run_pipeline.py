#!/usr/bin/env python3
"""
Smart Grid Data Pipeline - Master Execution Script

This script runs the complete data pipeline in the correct order:
1. Download raw data
2. Clean individual datasets
3. Merge datasets
4. Engineer features
5. Validate final dataset
"""

import subprocess
import sys
import os

def run_script(script_name):
    """Run a pipeline script and handle errors"""
    print(f"\n{'='*60}")
    print(f"Running: {script_name}")
    print(f"{'='*60}\n")
    
    result = subprocess.run(
        [sys.executable, script_name],
        cwd=os.path.dirname(os.path.abspath(__file__)),
        capture_output=False
    )
    
    if result.returncode != 0:
        print(f"\n✗ Error in {script_name}")
        return False
    
    print(f"\n✓ {script_name} completed successfully")
    return True

def main():
    """Execute the complete pipeline"""
    print("\n" + "="*60)
    print("SMART GRID DATA PIPELINE")
    print("="*60)
    
    pipeline_steps = [
        'download_data.py',
        'clean_opsd.py',
        'clean_pjm.py',
        'clean_ev.py',
        'clean_pecan.py',
        'merge_datasets.py',
        'feature_engineering.py',
        'data_validation.py'
    ]
    
    for step in pipeline_steps:
        if not run_script(step):
            print(f"\n✗ Pipeline failed at: {step}")
            sys.exit(1)
    
    print("\n" + "="*60)
    print("✓ PIPELINE COMPLETED SUCCESSFULLY")
    print("="*60)
    print("\nMaster dataset is ready in PostgreSQL table: master_dataset")
    print("Validation report available in table: validation_report")

if __name__ == '__main__':
    main()
