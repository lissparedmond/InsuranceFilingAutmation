import pandas as pd

# Read the Claim Data.xlsx file
df = pd.read_excel('data/input/Claim Data.xlsx')

print("Columns in Claim Data.xlsx:")
print(df.columns.tolist())

print("\nFirst row of data:")
for col in df.columns:
    print(f"{col}: {df[col].iloc[0]}")

print(f"\nTotal rows: {len(df)}")
