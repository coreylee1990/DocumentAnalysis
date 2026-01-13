#!/usr/bin/env python
# Main script to run all DL processing steps in sequence

import os
import sys
import subprocess
import time

# Configuration
STATE_CODE = "MI"
STATE_NAME = "Michigan"

def run_script(script_path, description):
    """Run a Python script and print its output"""
    print(f"\n{'='*80}")
    print(f"RUNNING: {description}")
    print(f"{'='*80}\n")
    
    start_time = time.time()
    
    # Run the script and capture its output
    process = subprocess.Popen(
        [sys.executable, script_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True
    )
    
    # Print output in real-time
    for line in process.stdout:
        print(line, end='')
    
    # Wait for the process to finish
    process.wait()
    
    end_time = time.time()
    elapsed_time = end_time - start_time
    
    print(f"\n{'='*80}")
    print(f"COMPLETED: {description} in {elapsed_time:.2f} seconds")
    print(f"{'='*80}\n")
    
    return process.returncode

def main():
    """Run all DL processing steps in sequence"""
    print("Starting DL processing pipeline...")
    
    # Step 1: Extract DL information
    extraction_script = os.path.join("extraction", "extract_dl_info.py")
    extract_result = run_script(extraction_script, "Extracting driver's license information")
    
    if extract_result != 0:
        print("Error in extraction step. Aborting.")
        return
    
    # Step 2: Compare DL information
    print(f"--- Running {STATE_NAME} Comparison ---")
    try:
        # Construct the correct path to compare_dl_info.py
        compare_script_path = os.path.join("comparison", "compare_dl_info.py")
        compare_result = run_script(compare_script_path, "Comparing driver's license information")
    except subprocess.CalledProcessError as e:
        print(f"Error during {STATE_NAME} comparison: {e}")
        sys.exit(1)
    
    if compare_result != 0:
        print("Error in comparison step. Aborting.")
        return
    
    # Step 3: Combine mismatches
    combine_script = os.path.join("reports", "combine_mismatches.py")
    combine_result = run_script(combine_script, "Combining mismatches into Excel file")
    
    if combine_result != 0:
        print("Error in combining mismatches step. Aborting.")
        return
    
    # Step 4: Generate comprehensive report
    print(f"--- Generating {STATE_NAME} Mismatch Reports ---")
    try:
        # Construct the correct path to generate_mismatch_report.py
        report_script_path = os.path.join("reports", "generate_mismatch_report.py")
        report_result = run_script(report_script_path, "Generating comprehensive mismatch report")
    except subprocess.CalledProcessError as e:
        print(f"Error during {STATE_NAME} report generation: {e}")
        sys.exit(1)
    
    if report_result != 0:
        print("Error in report generation step. Aborting.")
        return
    
    # Step 5: Generate Orion errors summary
    orion_script = os.path.join("reports", "orion_errors_simple.py")
    orion_result = run_script(orion_script, "Generating Orion errors summary")
    
    if orion_result != 0:
        print("Error in Orion errors summary step. Aborting.")
        return
    
    print(f"--- {STATE_NAME} Processing Complete ---")
    print("\nAll DL processing steps completed successfully!")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc() 