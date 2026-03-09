"""
Test script to verify we can read the Payer column from Excel
"""
import pandas as pd

print("="*60)
print("Testing Excel File: Claim Data.xlsx")
print("="*60)

try:
    # Read the Excel file
    df = pd.read_excel('data/input/Claim Data.xlsx')
    
    print(f"\n✅ Successfully read Excel file")
    print(f"   Total rows: {len(df)}")
    print(f"   Total columns: {len(df.columns)}")
    
    # Show all column names
    print("\n📋 All Column Names:")
    print("-" * 60)
    for i, col in enumerate(df.columns):
        print(f"   Column {i:2d}: '{col}'")
        print(f"              Type: {type(col).__name__}")
        print(f"              Repr: {repr(col)}")
        print()
    
    # Try to find Payer column (case-insensitive)
    print("\n🔍 Searching for 'Payer' column...")
    print("-" * 60)
    
    payer_column = None
    for col in df.columns:
        col_str = str(col).strip()
        if col_str.upper() == 'PAYER':
            payer_column = col
            print(f"   ✅ Found 'Payer' column: '{col}'")
            break
    
    if payer_column is None:
        print("   ❌ 'Payer' column not found!")
        print("\n   Columns containing 'pay' (case-insensitive):")
        for col in df.columns:
            if 'pay' in str(col).lower():
                print(f"      - '{col}'")
    else:
        # Show first 10 values from Payer column
        print(f"\n📊 First 10 values from '{payer_column}' column:")
        print("-" * 60)
        for i in range(min(10, len(df))):
            value = df.iloc[i][payer_column]
            print(f"   Row {i}: {value} (type: {type(value).__name__})")
        
        # Check for any null values
        null_count = df[payer_column].isna().sum()
        print(f"\n   Null/Empty values: {null_count} out of {len(df)}")
        
        # Show unique payer values
        unique_payers = df[payer_column].dropna().unique()
        print(f"\n   Unique payer values ({len(unique_payers)}):")
        for payer in unique_payers:
            count = (df[payer_column] == payer).sum()
            print(f"      - '{payer}' ({count} rows)")
    
    # Try direct access with 'Payer'
    print("\n🧪 Testing direct access with df['Payer']:")
    print("-" * 60)
    try:
        test_col = df['Payer']
        print(f"   ✅ SUCCESS! Can access df['Payer']")
        print(f"   First value: {test_col.iloc[0]}")
    except KeyError as e:
        print(f"   ❌ FAILED! KeyError: {e}")
        print(f"   Available columns: {list(df.columns)}")
    
except FileNotFoundError:
    print("\n❌ Error: File 'data/input/Claim Data.xlsx' not found!")
    print("   Please make sure the file exists at the correct path.")
except Exception as e:
    print(f"\n❌ Error reading Excel file:")
    print(f"   {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("Test Complete")
print("="*60)
