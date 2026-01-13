# 5-CA Driver's License Information System

This system extracts and compares driver's license information from operator ZIP files against reference data.

## Project Structure

```
5-CA In-Service/
├── dl_processing/              # Main processing directory
│   ├── extraction/             # License extraction scripts
│   ├── comparison/             # Data comparison scripts
│   ├── reports/                # Report generation scripts
│   │   └── reports/            # Generated HTML reports
│   ├── data/                   # Data files and outputs
│   │   └── output/             # Generated output files
│   ├── tests/                  # Test scripts and files
│   ├── archive/                # Archived files
│   └── run_all.py              # Main script to run all steps
├── operator_file_management/   # Scripts for managing operator files
└── zip_files/                  # ZIP files containing operator documents
```

## Prerequisites

1. Python 3.6 or higher

## Installation

1. Install the required Python packages:
   ```
   pip install -r requirements.txt
   ```

2. EasyOCR will be installed automatically from requirements.txt. The extraction script will also attempt to install it if not found.

## Running the System

You can run the entire processing pipeline with a single command:
```
cd dl_processing
python run_all.py
```

This will execute all the steps in sequence:
1. Extract driver's license information from ZIP files
2. Compare the extracted data with the reference CSV
3. Combine mismatches into a single Excel file
4. Generate a comprehensive HTML report with visualizations
5. Generate a summary of Orion errors

## Individual Scripts

### 1. Data Extraction (`dl_processing/extraction/extract_dl_info.py`)

Extracts driver's license information from images in Documents:
```
python dl_processing/extraction/extract_dl_info.py
```
- Processes each file in the `Documents` directory
- Extracts driver's license numbers, expiration dates, and DOB
- Saves results to `dl_processing/data/driver_license_info.csv`

### 2. Data Comparison (`dl_processing/comparison/compare_dl_info.py`)

Compares extracted data with reference CSV:
```
python dl_processing/comparison/compare_dl_info.py
```
- Compares extracted data with reference data in `dl_processing/data/Operator_20250619.csv`
- Identifies mismatches in license numbers and expiration dates
- Generates reports for mismatches, expired licenses, and licenses expiring soon

### 3. Mismatch Combination (`dl_processing/reports/combine_mismatches.py`)

Combines mismatch reports into a single Excel file:
```
python dl_processing/reports/combine_mismatches.py
```
- Combines mismatch CSV files into a single Excel file
- Creates separate sheets for license number mismatches and expiration date mismatches
- Generates a combined view and summary statistics

### 4. Comprehensive Reporting (`dl_processing/reports/generate_mismatch_report.py`)

Generates a comprehensive HTML report with visualizations:
```
python dl_processing/reports/generate_mismatch_report.py
```
- Creates visualizations of mismatch types and error sources
- Generates an interactive HTML report with tables and charts
- Provides detailed Excel data for further analysis

## Output Files

All output files are stored in the `dl_processing/data/output/` directory:
- `driver_license_info.csv`: Extracted license information
- `dl_mismatches.csv`: License number mismatches
- `exp_mismatches.csv`: Expiration date mismatches
- `expired_licenses.csv`: Licenses that have expired
- `expiring_soon.csv`: Licenses expiring within 6 months
- `combined_mismatches_*.xlsx`: Combined Excel report of all mismatches
- `comparison_summary.txt`: Summary of comparison results
- `potential_csv_errors.csv`: Potential errors in the reference CSV

Reports are stored in the `dl_processing/reports/reports/` directory:
- `mismatch_report_*/`: Directory containing comprehensive HTML report and visualizations

## Notes

- The system uses EasyOCR for extracting information from driver's license images
- The system handles various driver's license formats, with special support for California licenses
- Error sources are categorized as "AI wrong" (extraction error), "Orion wrong" (reference data error), or "Script wrong"
- Similarity scores help identify potential typos vs. major discrepancies