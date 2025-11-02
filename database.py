import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine


def db_details():
    load_dotenv()
    
    user = os.getenv("user")
    password = os.getenv("password")
    host = os.getenv("host")
    port = os.getenv("port")
    dbname = os.getenv("dbname")
    
    if not all([user, password, host, port, dbname]):
        raise ValueError("Missing required database environment variables in .env file")
    
    return user, password, host, port, dbname


def get_db_engine():
    
    try:
        user, password, host, port, dbname = db_details()
        db_engine = create_engine(f'postgresql://{user}:{password}@{host}:{port}/{dbname}')
        print(" Database connection established")
        return db_engine
    except Exception as e:
        print(f" Database connection failed: {e}")
        return None


def load_data_from_csv(file_path: str):
   
    try:
        df = pd.read_csv(file_path)
        print(f" Loaded {len(df):,} rows from CSV: {file_path}")
        return df
    except FileNotFoundError:
        print(f" Error: File '{file_path}' not found!")
        return None
    except Exception as e:
        print(f" Error loading CSV: {e}")
        return None


def load_data_from_db(table_name="metropeak_real_estate"):
    
    try:
        db_engine = get_db_engine()
        if db_engine is None:
            return None
        
        query = f"SELECT * FROM {table_name}"
        df = pd.read_sql(query, db_engine)
        db_engine.dispose()
        print(f"Loaded {len(df):,} rows from database table: {table_name}")
        return df
    except Exception as e:
        print(f"error loading data from database: {e}")
        return None


def save_to_database(df, table_name="metropeak_real_estate", if_exists="replace"):
   
    db_engine = get_db_engine()
    
    if db_engine is not None:
        try:
            df.to_sql(table_name, db_engine, if_exists=if_exists, index=False)
            print(f" Successfully uploaded {len(df):,} rows to table: {table_name}")
            db_engine.dispose()
            return True
        except Exception as e:
            print(f"✗ Upload failed: {e}")
            return False
    else:
        print(" No database connection available - skipping upload")
        return False


def load_data(source="csv", csv_path="raw_metropeak_data.csv", table_name="metropeak_real_estate"):
    
    df = None
    
    if source.lower() == "csv":
        print(f"Loading data from CSV: {csv_path}")
        df = load_data_from_csv(csv_path)
        
        # Fallback to database if CSV fails
        if df is None:
            print("CSV load failed. Trying database...")
            df = load_data_from_db(table_name)
            
    elif source.lower() == "database":
        print(f"Loading data from database: {table_name}")
        df = load_data_from_db(table_name)
        
        # Fallback to CSV if database fails
        if df is None:
            print("Database load failed. Trying CSV...")
            df = load_data_from_csv(csv_path)
    else:
        raise ValueError("Source must be either 'csv' or 'database'")
    
    if df is None:
        print(" Failed to load data from any source!")
    
    return df


def test_connection():
    
    try:
        db_engine = get_db_engine()
        if db_engine is None:
            return False
        
        # Test with a simple query
        with db_engine.connect() as conn:
            result = conn.execute("SELECT 1")
            result.fetchone()
        
        db_engine.dispose()
        print("Database connection test successful!")
        return True
    except Exception as e:
        print(f"Database connection test failed: {e}")
        return False


# For testing when run directly
if __name__ == "__main__":
    
    print("1. Testing database connection...")
    test_connection()
    
    print("\n2. Testing CSV load...")
    df_csv = load_data_from_csv("metropeak_data/raw_metropeak_data.csv")
    if df_csv is not None:
        print(df_csv.info())
    
    print("\n3. Testing database load...")
    df_db = load_data_from_db("metropeak_real_estate")
    if df_db is not None:
        print(df_db.head())
    
    print("\n4. Testing smart load (with fallback)...")
    df = load_data(source="csv", csv_path="metropeak_data/raw_metropeak_data.csv")
    if df is not None:
        print(f"Successfully loaded {len(df):,} rows")

