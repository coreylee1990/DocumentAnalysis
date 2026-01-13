import csv
import os
import re
from datetime import datetime

# Global variables for verbose output
not_found_in_csv = []
not_found_in_extracted = []

def get_project_paths():
    """Get absolute paths to important directories"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.abspath(os.path.join(script_dir, '..', '..'))
    paths = {
        'project_dir': project_dir,
        'data_dir': os.path.join(script_dir, '..', 'data'),
        'output_dir': os.path.join(script_dir, '..', 'data', 'output'),
    }
    os.makedirs(paths['output_dir'], exist_ok=True)
    return paths

def normalize_name(name):
    """Normalize a name for comparison - removes spaces, punctuation, and converts to lowercase."""
    if not isinstance(name, str): 
        return ""
    # Remove all non-alphanumeric characters and convert to lowercase
    normalized = re.sub(r'[^\w]', '', name).lower()
    return normalized

def normalize_license_number(license_num):
    """Normalize a license number by removing spaces and special characters"""
    if not license_num or license_num == "Not found":
        return ""
    # Remove spaces and special characters
    return re.sub(r'[^\w]', '', str(license_num))

def format_extracted_name(name):
    """Formats a filename-style name into a standard 'Lastname Firstname' format."""
    # Remove common license-related suffixes (case insensitive)
    name = re.sub(r'(_?drivers?_?licen[sc]e?w?|\d+|licensew.*|\(id\))', '', name, flags=re.IGNORECASE)
    # Replace underscores and handle camelCase
    name = re.sub(r'[_\s]+|(?<=[a-z])(?=[A-Z])', ' ', name)
    # Split, capitalize each part, and rejoin
    parts = [p.capitalize() for p in name.split() if p]
    return ' '.join(parts).strip()

def format_reference_name(last_name, first_name):
    """Format reference name from separate last/first name fields."""
    # Clean up each part separately
    last = (last_name or '').strip()
    first = (first_name or '').strip()
    
    # Capitalize properly
    if last:
        last = last.capitalize()
    if first:
        first = first.capitalize()
    
    # Combine with single space
    return f"{last} {first}".strip()

def parse_date(date_str):
    """Parse a date string into a datetime object."""
    if not date_str or date_str in ["Not found", "nan"]: return None
    for fmt in ['%m/%d/%Y', '%m-%d-%Y', '%Y-%m-%d']:
        try:
            return datetime.strptime(str(date_str).split()[0], fmt)
        except (ValueError, TypeError):
            continue
    return None

def check_expired(exp_date):
    """Check if a date is expired"""
    if not exp_date:
        return "Unknown"
    today = datetime.now()
    return "Yes" if exp_date < today else "No"

def calculate_similarity(str1, str2):
    """Calculate a simple similarity score between two strings"""
    if not str1 or not str2:
        return 0.0
    
    # Convert to uppercase for comparison
    str1 = str1.upper()
    str2 = str2.upper()
    
    # Calculate Levenshtein distance
    m, n = len(str1), len(str2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if str1[i-1] == str2[j-1]:
                dp[i][j] = dp[i-1][j-1]
            else:
                dp[i][j] = min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1]) + 1
    
    # Convert distance to similarity (0-1)
    max_len = max(m, n)
    if max_len == 0:
        return 1.0  # Both strings are empty
    
    similarity = 1.0 - (dp[m][n] / max_len)
    return similarity

def compare_dl_info(verbose=False):
    """Main comparison logic."""
    print("Starting Oregon Driver's License Comparison...")
    paths = get_project_paths()

    # Load extracted data
    extracted_data = {}
    extracted_csv_path = os.path.join(paths['data_dir'], 'driver_license_info.csv')
    try:
        with open(extracted_csv_path, 'r', newline='') as file:
            reader = csv.DictReader(file)
            for row in reader:
                formatted_name = format_extracted_name(row['Operator Name'])
                normalized_name = normalize_name(formatted_name)
                extracted_data[normalized_name] = {
                    'dl_number': row.get('Driver License Number', ''),
                    'exp_date': parse_date(row.get('Expiration Date')),
                    'formatted_name': formatted_name
                }
    except FileNotFoundError:
        print(f"ERROR: Extracted data file not found at {extracted_csv_path}")
        return

    # Load reference data
    reference_data = {}
    op_file_path = os.path.join(paths['data_dir'], 'Operators.csv')
    try:
        with open(op_file_path, 'r', newline='') as file:
            reader = csv.DictReader(file)
            for row in reader:
                full_name = format_reference_name(row.get('LastName', ''), row.get('FirstName', ''))
                normalized_name = normalize_name(full_name)
                reference_data[normalized_name] = {
                    'dl_number': row.get('LicenseNbr', ''),
                    'exp_date': parse_date(row.get('LicenseExp')),
                    'original_name': full_name
                }
    except FileNotFoundError:
        print(f"ERROR: Operator data file not found at {op_file_path}")
        return

    # Comparison
    matches, mismatches = [], []
    dl_only_mismatches = []  # License number different, dates match
    exp_only_mismatches = []  # Dates different, license numbers match  
    both_mismatches = []  # Both license and dates different
    extracted_names = set(extracted_data.keys())
    ref_names = set(reference_data.keys())

    # Debug output if verbose
    if verbose:
        print("\n--- Debug: Name Normalization ---")
        print("All Extracted names:")
        for norm_name, data in extracted_data.items():
            print(f"  Normalized: '{norm_name}' -> Original: '{data['formatted_name']}'")
        
        print("\nAll Reference names:")
        for norm_name, data in reference_data.items():
            print(f"  Normalized: '{norm_name}' -> Original: '{data['original_name']}'")
        
        print(f"\nIntersection count: {len(extracted_names.intersection(ref_names))}")
        matching_names = extracted_names.intersection(ref_names)
        if matching_names:
            print("Matching normalized names:")
            for name in matching_names:
                print(f"  '{name}'")
        else:
            print("No matching names found!")
        print("--------------------------------\n")

    for norm_name in extracted_names.intersection(ref_names):
        extracted_info = extracted_data[norm_name]
        ref_info = reference_data[norm_name]
        
        # Normalize license numbers for comparison
        extracted_dl_norm = normalize_license_number(extracted_info['dl_number'])
        ref_dl_norm = normalize_license_number(ref_info['dl_number'])
        
        # Check if license numbers match
        dl_match = extracted_dl_norm == ref_dl_norm and extracted_dl_norm != ""
        
        # Check if expiration dates match
        exp_match = False
        if extracted_info['exp_date'] and ref_info['exp_date']:
            exp_match = extracted_info['exp_date'].date() == ref_info['exp_date'].date()
        
        info = {
            'name': extracted_info['formatted_name'],
            'extracted_dl': extracted_info['dl_number'],
            'csv_dl': ref_info['dl_number'],
            'extracted_exp': extracted_info['exp_date'],
            'csv_exp': ref_info['exp_date'],
            'dl_match': dl_match,
            'exp_match': exp_match
        }
        
        # Categorize based on what matches/doesn't match
        if dl_match and exp_match:
            matches.append(info)
        else:
            mismatches.append(info)
            # Further categorize the type of mismatch
            if not dl_match and exp_match:
                dl_only_mismatches.append(info)
            elif dl_match and not exp_match:
                exp_only_mismatches.append(info)
            elif not dl_match and not exp_match:
                both_mismatches.append(info)
    
    not_found_in_ref = [extracted_data[name]['formatted_name'] for name in extracted_names - ref_names]
    not_found_in_extracted = [reference_data[name]['original_name'] for name in ref_names - extracted_names]

    # --- Summary ---
    print("\n--- Comparison Summary ---")
    print(f"Total Extracted: {len(extracted_data)}")
    print(f"Total Reference: {len(reference_data)}")
    print(f"Perfect Matches: {len(matches)}")
    print(f"Total Mismatches: {len(mismatches)}")
    print(f"  - License Number Only: {len(dl_only_mismatches)}")
    print(f"  - Expiration Date Only: {len(exp_only_mismatches)}")
    print(f"  - Both Different: {len(both_mismatches)}")
    print(f"Not Found In Reference: {len(not_found_in_ref)}")
    print(f"Not Found In Extracted: {len(not_found_in_extracted)}")
    print("--------------------------")

    # Write the results to CSV files
    print("\nWriting results to CSV files...")
    
    # Write matches to CSV
    with open(os.path.join(paths['output_dir'], 'dl_matches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Extracted Name', 'Formatted Name', 'CSV Name', 'Extracted DL', 'CSV DL', 'DL Match', 'Extracted Exp Date', 'CSV Exp Date', 'Exp Match', 'Is Expired'])
        for match in matches:
            extracted_exp = match['extracted_exp']
            csv_exp = match['csv_exp']
            
            is_expired = check_expired(extracted_exp)
            
            writer.writerow([
                match['name'], 
                match['name'],
                match['name'], 
                match['extracted_dl'], 
                match['csv_dl'],
                "Yes" if match['dl_match'] else "No",
                extracted_exp.strftime('%m/%d/%Y') if extracted_exp else 'Not found',
                csv_exp.strftime('%m/%d/%Y') if csv_exp else 'Not found',
                "Yes" if match['exp_match'] else "No",
                is_expired
            ])
    
    # Write all mismatches to CSV (simplified format)
    with open(os.path.join(paths['output_dir'], 'dl_mismatches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Name', 'Extracted DL', 'CSV DL'])
        # Only include entries where license numbers are actually different
        license_mismatches = [m for m in mismatches if not m['dl_match']]
        for mismatch in license_mismatches:
            writer.writerow([
                mismatch['name'],
                mismatch['extracted_dl'],
                mismatch['csv_dl']
            ])
    
    # Write expiration date only mismatches to separate CSV
    with open(os.path.join(paths['output_dir'], 'exp_date_mismatches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name', 'Extracted Exp Date', 'CSV Exp Date', 'License Number (Same)'])
        for mismatch in exp_only_mismatches:
            extracted_exp = mismatch['extracted_exp']
            csv_exp = mismatch['csv_exp']
            writer.writerow([
                mismatch['name'],
                extracted_exp.strftime('%m/%d/%Y') if extracted_exp else 'Not found',
                csv_exp.strftime('%m/%d/%Y') if csv_exp else 'Not found',
                mismatch['extracted_dl']
            ])
    
    # Write license number only mismatches to separate CSV  
    with open(os.path.join(paths['output_dir'], 'license_num_mismatches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name', 'Extracted License', 'CSV License', 'Exp Date (Same)'])
        for mismatch in dl_only_mismatches:
            extracted_exp = mismatch['extracted_exp']
            writer.writerow([
                mismatch['name'],
                mismatch['extracted_dl'],
                mismatch['csv_dl'],
                extracted_exp.strftime('%m/%d/%Y') if extracted_exp else 'Not found'
            ])
    
    # Write ALL expiration date mismatches (simplified format)
    all_exp_mismatches = [m for m in mismatches if not m['exp_match']]
    with open(os.path.join(paths['output_dir'], 'exp_mismatches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Name', 'Extracted Exp Date', 'CSV Exp Date'])
        for mismatch in all_exp_mismatches:
            extracted_exp = mismatch['extracted_exp']
            csv_exp = mismatch['csv_exp']
            writer.writerow([
                mismatch['name'],
                extracted_exp.strftime('%m/%d/%Y') if extracted_exp else 'Not found',
                csv_exp.strftime('%m/%d/%Y') if csv_exp else 'Not found'
            ])
    
    # Write operators not found in reference to CSV
    with open(os.path.join(paths['output_dir'], 'not_in_reference.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name'])
        for name in not_found_in_ref:
            writer.writerow([name])
    
    # Write operators not found in extracted data to CSV
    with open(os.path.join(paths['output_dir'], 'not_in_extracted.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name'])
        for name in not_found_in_extracted:
            writer.writerow([name])
    
    # Calculate percentages
    total_extracted = len(extracted_data)
    total_reference = len(reference_data)
    total_matches = len(matches)
    
    match_percent = (total_matches / total_extracted) * 100 if total_extracted > 0 else 0
    mismatch_percent = (len(mismatches) / total_matches) * 100 if total_matches > 0 else 0
    not_found_in_ref_percent = (len(not_found_in_ref) / total_extracted) * 100 if total_extracted > 0 else 0
    not_found_in_extracted_percent = (len(not_found_in_extracted) / total_reference) * 100 if total_reference > 0 else 0
    
    # Write comparison summary
    with open(os.path.join(paths['output_dir'], 'comparison_summary.txt'), 'w') as file:
        file.write(f"Comparison Summary\n")
        file.write(f"=================\n\n")
        file.write(f"Total operators processed: {len(extracted_data)}\n")
        file.write(f"Total operators in reference: {len(reference_data)}\n")
        file.write(f"Operators matched: {len(matches)}\n")
        file.write(f"DL mismatches: {len(mismatches)}\n")
        file.write(f"Operators not found in reference: {len(not_found_in_ref)}\n")
        file.write(f"Operators not found in extracted data: {len(not_found_in_extracted)}\n")
    
    # Print summary to console
    print("\nComparison Summary:")
    print(f"Total operators processed: {len(extracted_data)}")
    print(f"Total operators in reference: {len(reference_data)}")
    print(f"Perfect matches: {len(matches)}")
    print(f"Total mismatches: {len(mismatches)}")
    print(f"  - License number only: {len(dl_only_mismatches)}")
    print(f"  - Expiration date only: {len(exp_only_mismatches)}")
    print(f"  - Both different: {len(both_mismatches)}")
    print(f"Operators not found in reference: {len(not_found_in_ref)}")
    print(f"Operators not found in extracted data: {len(not_found_in_extracted)}")
    
    print(f"\nResults written to CSV files in {paths['output_dir']} directory")
    print("New files created:")
    print("  - exp_date_mismatches.csv: Operators with only expiration date differences")
    print("  - license_num_mismatches.csv: Operators with only license number differences")
    print("  - exp_mismatches.csv: ALL operators with expiration date differences (any type)")
    
    return {
        'matches': matches,
        'mismatches': mismatches,
        'dl_only_mismatches': dl_only_mismatches,
        'exp_only_mismatches': exp_only_mismatches,
        'both_mismatches': both_mismatches,
        'not_found_in_ref': not_found_in_ref,
        'not_found_in_extracted': not_found_in_extracted
    }

if __name__ == "__main__":
    compare_dl_info(verbose=True) 