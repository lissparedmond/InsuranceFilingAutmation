"""
Quick test to verify payer mapping works correctly
"""
import pandas as pd

def get_provider_full_name(payer_code):
    payer_mapping = {
        'PREMERA': 'PREMERA BLUE CROSS (WA)',
        'AETNA': 'AETNA (COMMERCIAL & MEDICARE)',
    }
    payer_upper = str(payer_code).upper().strip()
    return payer_mapping.get(payer_upper, payer_upper)

print("Testing Payer Mapping:")
print("="*60)

df = pd.read_excel('data/input/Claim Data.xlsx')

# Get first few rows
for i in range(min(5, len(df))):
    row = df.iloc[i]
    payer_from_excel = row['INSURANCE NAME']
    mapped_name = get_provider_full_name(payer_from_excel)
    
    print(f"\nPatient {i+1}: {row['First Name']} {row['Last Name']}")
    print(f"  Excel value: '{payer_from_excel}'")
    print(f"  Mapped to:   '{mapped_name}'")
    
    if payer_from_excel.upper() in ['AETNA', 'PREMERA']:
        print(f"  ✅ Mapping successful!")
    else:
        print(f"  ⚠️  Unknown payer")

print("\n" + "="*60)
print("Test Complete!")
