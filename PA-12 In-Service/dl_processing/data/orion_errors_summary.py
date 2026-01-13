#!/usr/bin/env python
# Script to extract and summarize operators where Orion is wrong

import pandas as pd
import os

def generate_orion_errors_summary():
    """Generate a simple text summary of operators where Orion is wrong"""
    print("Generating summary of Orion errors...")
    
    # Check if the CSV files exist
    dl_mismatches_file = 'dl_mismatches.csv'
    exp_mismatches_file = 'exp_mismatches.csv'
    
    orion_errors = []
    
    # Process expiration date mismatches
    if os.path.exists(exp_mismatches_file):
        print(f"Reading {exp_mismatches_file}...")
        exp_df = pd.read_csv(exp_mismatches_file)
        print(f"Columns in {exp_mismatches_file}: {list(exp_df.columns)}")
        
        # Find the error column - it might have different spacing
        error_col = None
        for col in exp_df.columns:
            if "wrong" in col.lower():
                error_col = col
                break
        
        if error_col:
            print(f"Found error column: '{error_col}'")
            exp_orion_errors = exp_df[exp_df[error_col].str.strip() == 'Orion wrong']
            
            if not exp_orion_errors.empty:
                for _, row in exp_orion_errors.iterrows():
                    orion_errors.append({
                        'Operator Name': row['Formatted Name'],
                        'Type': 'Expiration Date',
                        'AI Value': row['Extracted Exp Date'],
                        'Orion Value': row['CSV Exp Date']
                    })
        else:
            print("Error column not found in expiration date mismatches file")
    
    # Process license number mismatches
    if os.path.exists(dl_mismatches_file):
        print(f"Reading {dl_mismatches_file}...")
        dl_df = pd.read_csv(dl_mismatches_file)
        print(f"Columns in {dl_mismatches_file}: {list(dl_df.columns)}")
        
        # Find the error column - it might have different spacing
        error_col = None
        for col in dl_df.columns:
            if "wrong" in col.lower():
                error_col = col
                break
        
        if error_col:
            print(f"Found error column: '{error_col}'")
            dl_orion_errors = dl_df[dl_df[error_col].str.strip() == 'Orion wrong']
            
            if not dl_orion_errors.empty:
                for _, row in dl_orion_errors.iterrows():
                    orion_errors.append({
                        'Operator Name': row['Formatted Name'],
                        'Type': 'License Number',
                        'AI Value': row['Extracted DL'],
                        'Orion Value': row['CSV DL'],
                        'Similarity': row['Similarity']
                    })
        else:
            print("Error column not found in license number mismatches file")
    
    # Write summary to text file
    with open('orion_errors_summary.txt', 'w') as f:
        f.write("SUMMARY OF OPERATORS WHERE ORION DATA IS INCORRECT\n")
        f.write("=" * 50 + "\n\n")
        
        if not orion_errors:
            f.write("No Orion errors found in the data.\n")
        else:
            f.write(f"Total Orion errors found: {len(orion_errors)}\n\n")
            
            for i, error in enumerate(orion_errors, 1):
                f.write(f"{i}. Operator: {error['Operator Name']}\n")
                f.write(f"   Error Type: {error['Type']}\n")
                f.write(f"   AI Value: {error['AI Value']}\n")
                f.write(f"   Orion Value: {error['Orion Value']}\n")
                if 'Similarity' in error:
                    f.write(f"   Similarity: {error['Similarity']}\n")
                f.write("\n")
    
    print(f"Summary saved to orion_errors_summary.txt")

if __name__ == "__main__":
    try:
        generate_orion_errors_summary()
        print("\nScript completed successfully!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc() 