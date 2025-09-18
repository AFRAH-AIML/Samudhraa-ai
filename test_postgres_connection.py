#!/usr/bin/env python3
"""
PostgreSQL Connection Test Script
Tests connection to the PostgreSQL database and creates necessary tables
"""

import psycopg2
import sys
from datetime import datetime

# PostgreSQL connection details (from your existing config)
postgres_conn = {
    "dbname": "argo_db",
    "user": "Afrah", 
    "password": "Afrah#27",
    "host": "localhost",
    "port": "5432"
}

def test_connection():
    """Test PostgreSQL connection"""
    print("🔌 Testing PostgreSQL Connection...")
    print(f"Host: {postgres_conn['host']}:{postgres_conn['port']}")
    print(f"Database: {postgres_conn['dbname']}")
    print(f"User: {postgres_conn['user']}")
    print("-" * 50)
    
    try:
        # Test connection
        conn = psycopg2.connect(**postgres_conn)
        cursor = conn.cursor()
        
        # Test basic query
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        print(f"✅ Connection successful!")
        print(f"📊 PostgreSQL Version: {version}")
        
        # Test database info
        cursor.execute("SELECT current_database(), current_user, now();")
        db_info = cursor.fetchone()
        print(f"📁 Current Database: {db_info[0]}")
        print(f"👤 Current User: {db_info[1]}")
        print(f"🕐 Server Time: {db_info[2]}")
        
        cursor.close()
        conn.close()
        return True
        
    except psycopg2.OperationalError as e:
        print(f"❌ Connection failed: {e}")
        print("\n🔧 Troubleshooting:")
        print("1. Make sure PostgreSQL is running")
        print("2. Check if database 'argo_db' exists")
        print("3. Verify user 'argo_user' exists and has permissions")
        print("4. Confirm password 'argo_pass' is correct")
        print("5. Check if PostgreSQL is listening on port 5432")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def create_ocean_data_table():
    """Create the ocean_data table if it doesn't exist"""
    print("\n🏗️  Creating ocean_data table...")
    
    try:
        conn = psycopg2.connect(**postgres_conn)
        cursor = conn.cursor()
        
        # Create ocean_data table (matching your schema)
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS ocean_data (
            id SERIAL PRIMARY KEY,
            platform_id VARCHAR(50),
            date DATE,
            temperature FLOAT,
            salinity FLOAT,
            chlorophyll FLOAT,
            latitude FLOAT,
            longitude FLOAT,
            depth FLOAT
        );
        """
        
        cursor.execute(create_table_sql)
        
        # Create indexes for better performance
        indexes_sql = [
            "CREATE INDEX IF NOT EXISTS idx_ocean_data_date ON ocean_data(date);",
            "CREATE INDEX IF NOT EXISTS idx_ocean_data_latitude ON ocean_data(latitude);", 
            "CREATE INDEX IF NOT EXISTS idx_ocean_data_longitude ON ocean_data(longitude);",
            "CREATE INDEX IF NOT EXISTS idx_ocean_data_platform_id ON ocean_data(platform_id);"
        ]
        
        for index_sql in indexes_sql:
            cursor.execute(index_sql)
        
        conn.commit()
        print("✅ ocean_data table created successfully!")
        print("✅ Indexes created for better performance!")
        
        # Check table structure
        cursor.execute("""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = 'ocean_data' 
            ORDER BY ordinal_position;
        """)
        
        columns = cursor.fetchall()
        print("\n📋 Table Structure:")
        for col in columns:
            print(f"  - {col[0]}: {col[1]} ({'NULL' if col[2] == 'YES' else 'NOT NULL'})")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error creating table: {e}")
        return False

def insert_sample_data():
    """Insert some sample oceanographic data"""
    print("\n📊 Inserting sample data...")
    
    try:
        conn = psycopg2.connect(**postgres_conn)
        cursor = conn.cursor()
        
        # Sample oceanographic data
        sample_data = [
            ('ARGO_001', '2024-01-15', 25.5, 35.2, 0.8, 15.0, 65.0, 10.0),
            ('ARGO_002', '2024-01-16', 26.1, 35.1, 0.9, 16.0, 66.0, 15.0),
            ('ARGO_003', '2024-01-17', 24.8, 35.3, 0.7, 14.0, 64.0, 5.0),
            ('FLOAT_123', '2024-01-18', 27.2, 34.9, 1.1, 17.0, 67.0, 20.0),
            ('ARGO_004', '2024-01-19', 25.9, 35.0, 0.8, 15.5, 65.5, 12.0),
        ]
        
        insert_sql = """
        INSERT INTO ocean_data (platform_id, date, temperature, salinity, chlorophyll, latitude, longitude, depth)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING;
        """
        
        cursor.executemany(insert_sql, sample_data)
        conn.commit()
        
        # Count records
        cursor.execute("SELECT COUNT(*) FROM ocean_data;")
        count = cursor.fetchone()[0]
        print(f"✅ Sample data inserted! Total records: {count}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error inserting sample data: {e}")
        return False

def test_sql_query():
    """Test a sample SQL query"""
    print("\n🔍 Testing SQL query...")
    
    try:
        conn = psycopg2.connect(**postgres_conn)
        cursor = conn.cursor()
        
        # Test query: find max temperature
        test_query = """
        SELECT 
            platform_id,
            date,
            temperature,
            latitude,
            longitude
        FROM ocean_data 
        WHERE temperature = (SELECT MAX(temperature) FROM ocean_data)
        LIMIT 1;
        """
        
        cursor.execute(test_query)
        result = cursor.fetchone()
        
        if result:
            print("✅ SQL query executed successfully!")
            print(f"📊 Result: Platform {result[0]} on {result[1]} had max temperature {result[2]}°C at ({result[3]}, {result[4]})")
        else:
            print("⚠️  Query executed but no results found")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error testing SQL query: {e}")
        return False

if __name__ == "__main__":
    print("🌊 PostgreSQL Oceanographic Database Setup")
    print("=" * 50)
    
    # Test connection
    if not test_connection():
        print("\n❌ Cannot proceed without database connection")
        sys.exit(1)
    
    # Create table
    if not create_ocean_data_table():
        print("\n❌ Cannot proceed without table creation")
        sys.exit(1)
    
    # Insert sample data
    insert_sample_data()
    
    # Test SQL query
    test_sql_query()
    
    print("\n🎉 PostgreSQL setup complete!")
    print("Your database is ready for oceanographic queries!")
