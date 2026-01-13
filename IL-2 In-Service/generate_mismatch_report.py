#!/usr/bin/env python
# Script to generate a comprehensive report with visualizations of mismatches

import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime
import numpy as np

def generate_report():
    """Generate a comprehensive report with visualizations of mismatches"""
    print("Generating comprehensive mismatch report...")
    
    # Check if the CSV files exist
    dl_mismatches_file = 'dl_mismatches.csv'
    exp_mismatches_file = 'exp_mismatches.csv'
    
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
    
    # Create standardized columns for combining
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
    
    # Create a timestamp for the output files
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Create a directory for the report if it doesn't exist
    report_dir = f'mismatch_report_{timestamp}'
    os.makedirs(report_dir, exist_ok=True)
    
    # Generate visualizations
    
    # 1. Bar chart of mismatch types
    plt.figure(figsize=(10, 6))
    type_counts = combined['Mismatch Type'].value_counts()
    type_counts.plot(kind='bar', color=['#3498db', '#e74c3c'])
    plt.title('Mismatches by Type')
    plt.xlabel('Mismatch Type')
    plt.ylabel('Count')
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'mismatch_types.png'))
    plt.close()
    
    # 2. Pie chart of error sources
    plt.figure(figsize=(10, 6))
    error_counts = combined['Error Source'].value_counts()
    plt.pie(error_counts, labels=error_counts.index, autopct='%1.1f%%', startangle=90, colors=['#3498db', '#e74c3c', '#2ecc71'])
    plt.axis('equal')
    plt.title('Error Sources')
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'error_sources.png'))
    plt.close()
    
    # 3. Bar chart of error sources by mismatch type
    plt.figure(figsize=(12, 7))
    error_by_type = pd.crosstab(combined['Mismatch Type'], combined['Error Source'])
    error_by_type.plot(kind='bar', stacked=True, color=['#3498db', '#e74c3c', '#2ecc71'])
    plt.title('Error Sources by Mismatch Type')
    plt.xlabel('Mismatch Type')
    plt.ylabel('Count')
    plt.legend(title='Error Source')
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'error_by_type.png'))
    plt.close()
    
    # 4. Histogram of similarity scores for license number mismatches
    plt.figure(figsize=(10, 6))
    # Convert similarity from string to float
    dl_std['Similarity_Float'] = dl_std['Similarity'].str.rstrip('%').astype('float') / 100.0
    plt.hist(dl_std['Similarity_Float'], bins=10, alpha=0.7, color='#3498db')
    plt.title('Distribution of Similarity Scores for License Number Mismatches')
    plt.xlabel('Similarity Score')
    plt.ylabel('Frequency')
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, 'similarity_distribution.png'))
    plt.close()
    
    # Generate HTML report
    html_report = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Driver's License Mismatch Report</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                box-shadow: 0 0 10px rgba(0,0,0,0.1);
            }}
            h1, h2, h3 {{
                color: #2c3e50;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 20px;
            }}
            th, td {{
                border: 1px solid #ddd;
                padding: 8px;
                text-align: left;
            }}
            th {{
                background-color: #f2f2f2;
            }}
            tr:nth-child(even) {{
                background-color: #f9f9f9;
            }}
            .chart-container {{
                display: flex;
                flex-wrap: wrap;
                justify-content: space-between;
                margin-bottom: 20px;
            }}
            .chart {{
                width: 48%;
                margin-bottom: 20px;
            }}
            .chart img {{
                width: 100%;
                height: auto;
                border: 1px solid #ddd;
            }}
            .summary {{
                background-color: #f8f9fa;
                padding: 15px;
                border-radius: 5px;
                margin-bottom: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Driver's License Mismatch Report</h1>
            <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            
            <div class="summary">
                <h2>Summary</h2>
                <p>Total mismatches: {len(combined)}</p>
                <p>License number mismatches: {len(dl_mismatches)}</p>
                <p>Expiration date mismatches: {len(exp_mismatches)}</p>
            </div>
            
            <h2>Visualizations</h2>
            <div class="chart-container">
                <div class="chart">
                    <h3>Mismatches by Type</h3>
                    <img src="mismatch_types.png" alt="Mismatches by Type">
                </div>
                <div class="chart">
                    <h3>Error Sources</h3>
                    <img src="error_sources.png" alt="Error Sources">
                </div>
                <div class="chart">
                    <h3>Error Sources by Mismatch Type</h3>
                    <img src="error_by_type.png" alt="Error Sources by Mismatch Type">
                </div>
                <div class="chart">
                    <h3>Similarity Score Distribution</h3>
                    <img src="similarity_distribution.png" alt="Similarity Score Distribution">
                </div>
            </div>
            
            <h2>License Number Mismatches</h2>
            <table>
                <tr>
                    <th>Operator Name</th>
                    <th>AI Value</th>
                    <th>Orion Value</th>
                    <th>Similarity</th>
                    <th>Error Source</th>
                </tr>
    """
    
    # Add rows for license number mismatches
    for _, row in dl_std.iterrows():
        html_report += f"""
                <tr>
                    <td>{row['Operator Name']}</td>
                    <td>{row['AI Value']}</td>
                    <td>{row['Orion Value']}</td>
                    <td>{row['Similarity']}</td>
                    <td>{row['Error Source']}</td>
                </tr>
        """
    
    html_report += """
            </table>
            
            <h2>Expiration Date Mismatches</h2>
            <table>
                <tr>
                    <th>Operator Name</th>
                    <th>AI Value</th>
                    <th>Orion Value</th>
                    <th>Error Source</th>
                </tr>
    """
    
    # Add rows for expiration date mismatches
    for _, row in exp_std.iterrows():
        html_report += f"""
                <tr>
                    <td>{row['Operator Name']}</td>
                    <td>{row['AI Value']}</td>
                    <td>{row['Orion Value']}</td>
                    <td>{row['Error Source']}</td>
                </tr>
        """
    
    html_report += """
            </table>
        </div>
    </body>
    </html>
    """
    
    # Write the HTML report
    with open(os.path.join(report_dir, 'report.html'), 'w') as f:
        f.write(html_report)
    
    # Save the combined data to Excel
    output_file = os.path.join(report_dir, 'combined_mismatches.xlsx')
    with pd.ExcelWriter(output_file) as writer:
        # Write each dataframe to a different sheet
        dl_mismatches.to_excel(writer, sheet_name='License Number Mismatches', index=False)
        exp_mismatches.to_excel(writer, sheet_name='Expiration Date Mismatches', index=False)
        combined.to_excel(writer, sheet_name='All Mismatches', index=False)
        
        # Create summary sheets
        error_counts_df = pd.DataFrame({
            'Error Source': error_counts.index,
            'Count': error_counts.values
        })
        
        type_counts_df = pd.DataFrame({
            'Mismatch Type': type_counts.index,
            'Count': type_counts.values
        })
        
        error_by_type_df = error_by_type.reset_index()
        
        # Write summary sheets
        error_counts_df.to_excel(writer, sheet_name='Error Source Summary', index=False)
        type_counts_df.to_excel(writer, sheet_name='Mismatch Type Summary', index=False)
        error_by_type_df.to_excel(writer, sheet_name='Error by Type', index=False)
    
    print(f"\nReport generated in directory: {report_dir}")
    print(f"HTML report: {os.path.join(report_dir, 'report.html')}")
    print(f"Excel file: {output_file}")
    print("\nThe report includes:")
    print("- HTML report with tables and visualizations")
    print("- Excel file with detailed data")
    print("- Visualizations of mismatch types and error sources")

if __name__ == "__main__":
    try:
        generate_report()
        print("\nScript completed successfully!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
