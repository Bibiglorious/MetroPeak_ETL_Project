import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from database import save_to_database


def extract_data(file_path: str):
    df =pd.read_csv(file_path)
    print(df.info())
    return df



def check_data_quality(df):
    
    print(f"Total rows: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    missing_values = df.isnull().sum()
    missing_percentage = (missing_values / len(df)) * 100
    missing_df = (pd.DataFrame({
        'Missing Values': missing_values, 
        'Percentage': missing_percentage.round(2)
        }))
    return missing_df



def transform_data(df):
    df = df.copy()
    
    df = df.rename(columns= {
        'brokered_by': 'broker_name',
        'status': 'property_status',
        'price': 'listing_price',
        'bed': 'bedrooms',
        'bath': 'bathrooms',
        'acre_lot': 'lot_size_acres',
        'street': 'street_address',
        'city': 'city_name',
        'state': 'state_code',
        'zip_code': 'postal_code',
        'house_size': 'house_size_sqft',
        'prev_sold_date': 'previous_sale_date'
    })

     # Numeric columns
    numeric_cols = ['listing_price', 'bedrooms', 'bathrooms', 'lot_size_acres', 'house_size_sqft']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Date columns
    if 'previous_sale_date' in df.columns:
        df['previous_sale_date'] = pd.to_datetime(df['previous_sale_date'], errors='coerce')
    
    # String columns
    string_cols = ['broker_name', 'property_status', 'street_address', 'city_name', 'state_code']
    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace('nan', pd.NA)
    
    # Postal code
    if 'postal_code' in df.columns:
        df['postal_code'] = df['postal_code'].astype(str).str.strip()
        df['postal_code'] = df['postal_code'].replace('nan', pd.NA)
    
    print("Data types standardized")

    

    # Handle missing values
    num_cols = df.select_dtypes(include=["number"]).columns.to_list()
    cat_cols = df.select_dtypes(include=["object"]).columns.to_list()

    if 'postal_code' in num_cols:
        num_cols.remove('postal_code')
        cat_cols.append('postal_code')
    
    for col in num_cols:
        if df[col].isnull().sum() > 0:
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)
            print(f"   - {col}: Filled {df[col].isnull().sum()} values with median ({median_val:.2f})")


    for col in cat_cols:
        if df[col].isnull().sum() > 0:
            if not df[col].mode().empty:
                mode_val = df[col].mode()[0]
                df[col] = df[col].fillna(mode_val)
                print(f"   - {col}: Filled with mode ('{mode_val}')")
            else:
                df[col] = df[col].fillna("Unknown")
                print(f"   - {col}: Filled with 'Unknown'")
    
    print("Missing values handled")



    # Remove duplicates
    initial_rows = len(df)
    df = df.drop_duplicates()
    duplicates_removed = initial_rows - len(df)
    
    if duplicates_removed > 0:
        print(f"Removed {duplicates_removed:,} duplicate rows")
    else:
        print("No duplicates found")
    
    
    
    # Feature engineering
    if 'listing_price' in df.columns and 'house_size_sqft' in df.columns:
            df['price_per_sqft'] = (df['listing_price'] / df['house_size_sqft']).round(2)
            print("Added 'price_per_sqft' column")
        
    if 'bedrooms' in df.columns:
        df['property_type'] = df['bedrooms'].apply(
            lambda x: 'Studio' if x == 0 else
                    'Small' if x <= 2 else
                    'Medium' if x <= 4 else
                    'Large'
        )
        print("Added 'property_type' column")
    
    print("Transformation completed")

    return df

    

# Load data to database
def load_data(df, table_name="metropeak_real_estate"):
    
    print(f"Loading data to database table: {table_name}")    
    success = save_to_database(df, table_name=table_name, if_exists="replace")        
    if success:        
        print(f"Successfully loaded {len(df):,} records to database") 
    else:
        print("Failed to load data to database.")
    
    return success



# Save cleaned data to CSV
def save_to_csv(df, file_path="clean_metropeak_real_estate.csv"):
    df.to_csv(file_path, index=False)
    print(f"Saved {len(df):,} records to CSV")



# Complete ETL process
def run_etl():
    print("Starting ETL Pipeline...")

    df = extract_data("metropeak_data/raw_metropeak_data.csv")

    df_clean = transform_data(df)

    load_data(df_clean)
    
    print("ETL Complete")
    
    return df_clean


# main execution
if __name__ == "__main__":
    cleaned_data = run_etl()
