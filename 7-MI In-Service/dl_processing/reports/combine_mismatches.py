#!/usr/bin/env python
# Script to combine DL and expiration date mismatches into a single Excel file

import pandas as pd
import os
from datetime import datetime
import glob

# Configuration
STATE_CODE = "MI"
STATE_NAME = "Michigan"

def combine_reports(input_dir, output_dir):
    """Combines all mismatch reports from a given directory into a single Excel file."""
    print(f"Combining {STATE_NAME} mismatch reports...")
    
    mismatch_files = glob.glob(os.path.join(input_dir, '*mismatches.csv'))
    
    if not mismatch_files:
        print(f"Error: No mismatch files found in {input_dir}")
        return
    
    # Read the CSV files
    dataframes = []
    for file in mismatch_files:
        df = pd.read_csv(file)
        dataframes.append(df)
    
    # Check if the Error Source column exists, if not, add a default
    for df in dataframes:
        if 'AI wrong or Orion wrong or Script wrong' not in df.columns:
            df['Error Source'] = 'Unknown'
        else:
            df.rename(columns={'AI wrong or Orion wrong or Script wrong': 'Error Source'}, inplace=True)
    
    # Add a type column to identify the mismatch type
    for df in dataframes:
        df['Mismatch Type'] = 'License Number' if 'Extracted DL' in df.columns else 'Expiration Date'
    
    # Create a new Excel writer
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_filename = os.path.join(output_dir, f"combined_mismatches_{STATE_CODE}_{timestamp}.xlsx")
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_filename), exist_ok=True)
    
    with pd.ExcelWriter(output_filename) as writer:
        # Write each dataframe to a different sheet
        for i, df in enumerate(dataframes):
            sheet_name = f'{STATE_NAME} Mismatches' if i == 0 else f'Mismatches from {os.path.basename(mismatch_files[i])}'
            df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        # Create a combined sheet
        # First, standardize column names for merging
        cols = {
            'Formatted Name': 'Operator Name',
            'Extracted DL': 'AI Value',
            'CSV DL': 'Orion Value',
            'Similarity': 'Similarity'
        } if 'Extracted DL' in dataframes[0].columns else {
            'Formatted Name': 'Operator Name',
            'Extracted Exp Date': 'AI Value',
            'CSV Exp Date': 'Orion Value'
        }
        
        # Create copies with renamed columns
        std_dfs = [df.rename(columns=cols) for df in dataframes]
        
        # Select the columns we want
        cols_to_keep = ['Operator Name', 'AI Value', 'Orion Value', 'Similarity', 'Mismatch Type', 'Error Source']
        
        # Make sure all columns exist
        for df in std_dfs:
            for col in cols_to_keep:
                if col not in df.columns:
                    df[col] = ''
        
        # Select only the columns we want
        std_dfs = [df[cols_to_keep] for df in std_dfs]
        
        # Add similarity column to exp_std (N/A for expiration dates)
        if 'Extracted Exp Date' in dataframes[0].columns:
            std_dfs[1]['Similarity'] = 'N/A'
        
        # Ensure columns are in the same order
        std_dfs = [df[cols_to_keep] for df in std_dfs]
        
        # Combine the dataframes
        combined = pd.concat(std_dfs, ignore_index=True)
        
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
                len(dataframes[0]),
                len(dataframes[1]) if 'Extracted Exp Date' in dataframes[1].columns else 0,
                len(dataframes[0]) + len(dataframes[1]) if 'Extracted Exp Date' in dataframes[1].columns else len(dataframes[0])
            ]
        }
        summary_df = pd.DataFrame(summary_data)
        
        # Write summary sheets
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        error_counts.to_excel(writer, sheet_name='Error Source Summary', index=False)
        type_counts.to_excel(writer, sheet_name='Mismatch Type Summary', index=False)
    
    print(f"{STATE_NAME} mismatch reports combined into: {output_filename}")
    print("\nThe Excel file contains the following sheets:")
    for i, file in enumerate(mismatch_files):
        print(f"- {os.path.basename(file)}: All mismatches from this file")
    print("- All Mismatches: Combined view of all mismatches")
    print("- Summary: Overall summary statistics")
    print("- Error Source Summary: Breakdown by error source (AI, Orion, Script)")
    print("- Mismatch Type Summary: Breakdown by mismatch type")

if __name__ == "__main__":
    try:
        combine_reports(data_output_path, reports_path)
        print("\nScript completed successfully!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc() 