#!/usr/bin/env python3
"""
Quick Data Loading with Progress Monitoring
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pipelines import nc_csv_pipeline as nc_csv
from pipelines import data_db_process_pipeline as data_pipeline
import time

def quick_load_with_progress():
    """Load data with progress monitoring."""
    
    print("🌊 Samudhraa AI - Quick Data Loading")
    print("=" * 40)
    
    # Smaller, faster configuration
    years = ["2000"]
    months = ["01", "02"]  # Only 2 months
    limit_per_month = 3   # Only 3 files per month
    
    print(f"📅 Loading: {years} - {months}")
    print(f"📊 Files per month: {limit_per_month}")
    print(f"🎯 Total files: {len(years) * len(months) * limit_per_month}")
    
    start_time = time.time()
    
    try:
        # Load CSV files
        print(f"\n🔄 Step 1: Downloading NetCDF files...")
        csv_files = nc_csv.load_multiple_months_data(
            years=years,
            months=months, 
            limit_per_month=limit_per_month
        )
        
        download_time = time.time() - start_time
        print(f"✅ Downloaded {len(csv_files)} files in {download_time:.1f}s")
        
        if not csv_files:
            print("❌ No files downloaded")
            return False
        
        # Process files
        print(f"\n🔄 Step 2: Processing to PostgreSQL...")
        process_start = time.time()
        
        processed_count = 0
        for i, csv_file in enumerate(csv_files, 1):
            try:
                print(f"📄 [{i}/{len(csv_files)}] Processing: {os.path.basename(csv_file)}")
                data_pipeline.process_csv(csv_file)
                processed_count += 1
                
                # Show progress
                elapsed = time.time() - process_start
                avg_time = elapsed / i
                remaining = (len(csv_files) - i) * avg_time
                print(f"   ✅ Processed in {avg_time:.1f}s (Est. {remaining:.1f}s remaining)")
                
            except Exception as e:
                print(f"   ❌ Failed: {e}")
                continue
        
        total_time = time.time() - start_time
        print(f"\n🎉 Quick loading complete!")
        print(f"✅ Processed: {processed_count}/{len(csv_files)} files")
        print(f"⏱️ Total time: {total_time:.1f}s")
        
        # Quick test
        print(f"\n🧪 Quick test...")
        from pipelines.sql_execution_pipeline import SQLExecutionPipeline
        sql_pipeline = SQLExecutionPipeline()
        result = sql_pipeline.execute_query("SELECT COUNT(*) as total FROM ocean_data")
        if result['success']:
            print(f"📊 Total records: {result['data'][0]['total']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Quick loading failed: {e}")
        return False

if __name__ == "__main__":
    print("Starting quick data loading...")
    success = quick_load_with_progress()
    
    if success:
        print(f"\n🚀 Quick loading successful!")
        print(f"💡 Your system now has more data for better analysis!")
    else:
        print(f"\n❌ Quick loading failed.")
