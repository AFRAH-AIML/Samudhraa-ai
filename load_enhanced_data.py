#!/usr/bin/env python3
"""
Enhanced Data Loading Script for Samudhraa AI
Loads data from multiple months/years for richer oceanographic analysis
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pipelines import nc_csv_pipeline as nc_csv
from pipelines import data_db_process_pipeline as data_pipeline
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_enhanced_dataset():
    """Load a richer dataset for better trend analysis and system intelligence."""
    
    print("🌊 Samudhraa AI - Enhanced Data Loading")
    print("=" * 50)
    
    # Configuration for richer dataset
    years = ["2000"]  # Start with 2000, can add more years
    months = ["01", "02", "03", "04", "05", "06"]  # First 6 months
    limit_per_month = 8  # More files per month
    
    print(f"📅 Loading data for years: {years}")
    print(f"📅 Loading data for months: {months}")
    print(f"📊 Files per month: {limit_per_month}")
    print(f"🎯 Expected total files: {len(years) * len(months) * limit_per_month}")
    
    try:
        # Load CSV files from multiple months
        csv_files = nc_csv.load_multiple_months_data(
            years=years,
            months=months, 
            limit_per_month=limit_per_month
        )
        
        if not csv_files:
            print("❌ No CSV files loaded. Check FTP connection and data availability.")
            return False
            
        print(f"\n🔄 Processing {len(csv_files)} CSV files into PostgreSQL...")
        
        # Process each CSV file
        processed_count = 0
        for csv_file in csv_files:
            try:
                print(f"📄 Processing: {csv_file}")
                data_pipeline.process_csv(csv_file)
                processed_count += 1
                print(f"✅ Processed {processed_count}/{len(csv_files)} files")
            except Exception as e:
                print(f"❌ Failed to process {csv_file}: {e}")
                continue
        
        print(f"\n🎉 Data loading complete!")
        print(f"✅ Successfully processed: {processed_count}/{len(csv_files)} files")
        
        # Test the enhanced dataset
        print(f"\n🧪 Testing enhanced dataset...")
        test_enhanced_data()
        
        return True
        
    except Exception as e:
        print(f"❌ Enhanced data loading failed: {e}")
        return False

def test_enhanced_data():
    """Test the enhanced dataset with sample queries."""
    try:
        from pipelines.sql_execution_pipeline import SQLExecutionPipeline
        
        sql_pipeline = SQLExecutionPipeline()
        
        # Test 1: Check total records
        result = sql_pipeline.execute_query("SELECT COUNT(*) as total_records FROM ocean_data")
        if result['success']:
            total_records = result['data'][0]['total_records']
            print(f"📊 Total records in database: {total_records}")
        
        # Test 2: Check year distribution
        result = sql_pipeline.execute_query("""
            SELECT 
                EXTRACT(YEAR FROM date) as year,
                COUNT(*) as record_count,
                AVG(temperature) as avg_temp,
                MIN(temperature) as min_temp,
                MAX(temperature) as max_temp
            FROM ocean_data 
            GROUP BY EXTRACT(YEAR FROM date)
            ORDER BY year
        """)
        
        if result['success']:
            print(f"📈 Year distribution:")
            for row in result['data']:
                print(f"   {int(row['year'])}: {row['record_count']} records, "
                      f"temp range {row['min_temp']:.1f}°C - {row['max_temp']:.1f}°C "
                      f"(avg: {row['avg_temp']:.1f}°C)")
        
        # Test 3: Check month distribution
        result = sql_pipeline.execute_query("""
            SELECT 
                EXTRACT(MONTH FROM date) as month,
                COUNT(*) as record_count
            FROM ocean_data 
            GROUP BY EXTRACT(MONTH FROM date)
            ORDER BY month
        """)
        
        if result['success']:
            print(f"📅 Month distribution:")
            for row in result['data']:
                print(f"   Month {int(row['month'])}: {row['record_count']} records")
        
        print(f"✅ Enhanced dataset test completed successfully!")
        
    except Exception as e:
        print(f"❌ Dataset test failed: {e}")

if __name__ == "__main__":
    print("Starting enhanced data loading...")
    success = load_enhanced_dataset()
    
    if success:
        print(f"\n🎉 Enhanced data loading completed successfully!")
        print(f"🚀 Your system now has much more data for intelligent analysis!")
        print(f"💡 Try queries like:")
        print(f"   - 'find temperature trends over time'")
        print(f"   - 'show me seasonal temperature patterns'")
        print(f"   - 'analyze temperature distribution by month'")
    else:
        print(f"\n❌ Enhanced data loading failed. Check the errors above.")
