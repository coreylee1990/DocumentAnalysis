#!/usr/bin/env python
# Script to combine DL and expiration date mismatches into a single Excel file

import pandas as pd
import os
from datetime import datetime

def combine_mismatches():
    """Combine DL and expiration date mismatches into a single Excel file"""
    print("Combining mismatches into a single Excel file...")
    
    # Check if the CSV files exist
    dl_mismatches_file = '../data/output/dl_mismatches.csv'
    exp_mismatches_file = '../data/output/exp_mismatches.csv'
    
    if not os.path.exists(dl_mismatches_file):
        print(f"Error: {dl_mismatches_file} not found")
        return
    
    if not os.path.exists(exp_mismatches_file):
        print(f"Error: {exp_mismatches_file} not found")
        return
    
    # Read the CSV files
    dl_mismatches = pd.read_csv(dl_mismatches_file)
    exp_mismatches = pd.read_csv(exp_mismatches_file)
    
    # Check if the Error Source column exists, if not, add a default
    if 'AI wrong or Orion wrong or Script wrong' not in dl_mismatches.columns:
        dl_mismatches['Error Source'] = 'Unknown'
    else:
        dl_mismatches.rename(columns={'AI wrong or Orion wrong or Script wrong': 'Error Source'}, inplace=True)
    
    if 'AI wrong or Orion wrong or Script wrong' not in exp_mismatches.columns:
        exp_mismatches['Error Source'] = 'Unknown'
    else:
        exp_mismatches.rename(columns={'AI wrong or Orion wrong or Script wrong': 'Error Source'}, inplace=True)
    
    # Add a type column to identify the mismatch type
    dl_mismatches['Mismatch Type'] = 'License Number'
    exp_mismatches['Mismatch Type'] = 'Expiration Date'
    
    # Create a new Excel writer
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'../data/output/combined_mismatches_{timestamp}.xlsx'
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with pd.ExcelWriter(output_file) as writer:
        # Write each dataframe to a different sheet
        dl_mismatches.to_excel(writer, sheet_name='License Number Mismatches', index=False)
        exp_mismatches.to_excel(writer, sheet_name='Expiration Date Mismatches', index=False)
        
        # Create a combined sheet
        # First, standardize column names for merging
        dl_cols = {
            'Formatted Name': 'Operator Name',
            'Extracted DL': 'AI Value',
            'CSV DL': 'Orion Value',
            'Similarity': 'Similarity'
        }
        exp_cols = {
            'Formatted Name': 'Operator Name',
            'Extracted Exp Date': 'AI Value',
            'CSV Exp Date': 'Orion Value'
        }
        
        # Create copies with renamed columns
        dl_std = dl_mismatches.rename(columns=dl_cols)
        exp_std = exp_mismatches.rename(columns=exp_cols)
        
        # Select the columns we want
        dl_cols_to_keep = ['Operator Name', 'AI Value', 'Orion Value', 'Similarity', 'Mismatch Type', 'Error Source']
        exp_cols_to_keep = ['Operator Name', 'AI Value', 'Orion Value', 'Mismatch Type', 'Error Source']
        
        # Make sure all columns exist
        for col in dl_cols_to_keep:
            if col not in dl_std.columns:
                dl_std[col] = ''
                
        for col in exp_cols_to_keep:
            if col not in exp_std.columns:
                exp_std[col] = ''
        
        # Select only the columns we want
        dl_std = dl_std[dl_cols_to_keep]
        exp_std = exp_std[exp_cols_to_keep]
        
        # Add similarity column to exp_std (N/A for expiration dates)
        exp_std['Similarity'] = 'N/A'
        
        # Ensure columns are in the same order
        exp_std = exp_std[dl_cols_to_keep]
        
        # Combine the dataframes
        combined = pd.concat([dl_std, exp_std], ignore_index=True)
        
        # Sort by operator name
        combined = combined.sort_values('Operator Name')
        
        # Write to Excel
        combined.to_excel(writer, sheet_name='All Mismatches', index=False)
        
        # Create a summary sheet with error source counts
        error_counts = combined['Error Source'].value_counts().reset_index()
        error_counts.columns = ['Error Source', 'Count']
        
        # Create summary by mismatch type
        type_counts = combined['Mismatch Type'].value_counts().reset_index()
        type_counts.columns = ['Mismatch Type', 'Count']
        
        # Create a combined summary
        summary_data = {
            'Category': [
                'Total License Number Mismatches',
                'Total Expiration Date Mismatches',
                'Total Mismatches'
            ],
            'Count': [
                len(dl_mismatches),
                len(exp_mismatches),
                len(dl_mismatches) + len(exp_mismatches)
            ]
        }
        summary_df = pd.DataFrame(summary_data)
        
        # Write summary sheets
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        error_counts.to_excel(writer, sheet_name='Error Source Summary', index=False)
        type_counts.to_excel(writer, sheet_name='Mismatch Type Summary', index=False)
    
    print(f"Combined mismatches saved to {output_file}")
    print("\nThe Excel file contains the following sheets:")
    print("- License Number Mismatches: All license number mismatches")
    print("- Expiration Date Mismatches: All expiration date mismatches")
    print("- All Mismatches: Combined view of all mismatches")
    print("- Summary: Overall summary statistics")
    print("- Error Source Summary: Breakdown by error source (AI, Orion, Script)")
    print("- Mismatch Type Summary: Breakdown by mismatch type")

if __name__ == "__main__":
    try:
        combine_mismatches()
        print("\nScript completed successfully!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc() 