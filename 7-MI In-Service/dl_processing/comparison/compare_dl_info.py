import csv
import os
import re
from datetime import datetime

# Determine the absolute path to the project directory regardless of where the script is run from
def get_project_paths():
    """Get absolute paths to important directories"""
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Navigate to parent directories to find the main project paths
    project_dir = os.path.abspath(os.path.join(script_dir, '..', '..'))
    
    paths = {
        'project_dir': project_dir,
        'data_dir': os.path.join(script_dir, '..', 'data'),
        'output_dir': os.path.join(script_dir, '..', 'data', 'output'),
    }
    
    # Create directories if they don't exist
    for path in [paths['data_dir'], paths['output_dir']]:
        if not os.path.exists(path):
            os.makedirs(path)
    
    return paths

# Global variables for verbose output
not_found_in_csv = []
not_found_in_extracted = []

STATE_CODE = "MI"
STATE_NAME = "Michigan"
CSV_FILE = 'Operators.csv'

def normalize_name(name):
    """Normalize a name for comparison by removing special characters and converting to lowercase"""
    # Remove file extensions and suffixes
    name = os.path.splitext(name)[0]
    name = name.replace('_DriversLicense', '').replace('_DRIVERSLICENSEw_CHAUFENDORSE', '')
    
    # Handle "Jr" suffix
    if name.lower().endswith('jr'):
        name = name[:-2] + ' Jr'
        
    # Replace underscores with spaces and normalize
    name = name.replace('_', ' ')
    name = re.sub(r'\s+', ' ', name).strip()
    
    # Standardize case and remove non-alphanumeric characters
    name = name.lower()
    name = re.sub(r'[^a-z0-9\s]', '', name)
    
    return name

def normalize_license_number(license_num):
    """Normalize a license number by removing spaces and special characters"""
    if not license_num or license_num == "Not found":
        return ""
    # Remove spaces and special characters
    return re.sub(r'[^\w]', '', str(license_num))

def parse_date(date_str):
    """Parse a date string into a datetime object"""
    if not date_str or date_str == "Not found":
        return None
    
    # Try different date formats
    date_formats = [
        '%m/%d/%Y',  # MM/DD/YYYY
        '%m-%d-%Y',  # MM-DD-YYYY
        '%Y/%m/%d',  # YYYY/MM/DD
        '%Y-%m-%d',  # YYYY-MM-DD
        '%m/%d/%y',  # MM/DD/YY
        '%m-%d-%y',  # MM-DD-YY
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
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

def format_extracted_name(name):
    """Format extracted name from file name format to match CSV format (LastName, FirstName)"""
    # Remove known suffixes
    name = name.replace('_DriversLicense', '').replace('_DRIVERSLICENSEw_CHAUFENDORSE', '')
    
    # Handle "Jr" and other suffixes
    suffix = ''
    if name.lower().endswith('jr'):
        suffix = ' Jr.'
        name = name[:-2]
    
    # Split by underscore and format
    parts = name.split('_')
    if len(parts) >= 2:
        # Assuming the last part is the first name and the rest is the last name
        last_name = ' '.join(parts[:-1]).title()
        first_name = parts[-1].title()
        
        # Combine and add suffix back
        return f"{last_name} {first_name}{suffix}".strip()
    else:
        # Fallback for single-part names
        return name.title()

def is_valid_dl(dl_number):
    """Validate MI driver's license format: 1 letter, 12 numbers."""
    return re.match(r'^[A-Z]\d{12}$', dl_number, re.IGNORECASE) is not None

def get_reference_data(file_path):
    # Standardize column names
    if 'MI' in df.columns:
        df.rename(columns={'MI': 'LicenseNumber'}, inplace=True)
    elif 'License Number' in df.columns:
        df.rename(columns={'License Number': 'LicenseNumber'}, inplace=True)

def compare_dl_info(verbose=False):
    """Compare extracted driver's license information with the provided CSV file"""
    print(f"Starting {STATE_NAME} Driver's License Comparison...")
    
    # Get project paths
    paths = get_project_paths()
    
    # Load our extracted data
    extracted_data = {}
    extracted_csv_path = os.path.join(paths['data_dir'], 'driver_license_info.csv')
    print(f"\nLoading extracted data from {extracted_csv_path}...")
    
    # Ensure output directory exists
    os.makedirs(paths['output_dir'], exist_ok=True)
    
    with open(extracted_csv_path, 'r', newline='') as file:
        reader = csv.DictReader(file)
        for row in reader:
            # Format the extracted name to match CSV format
            original_name = row['Operator Name']
            formatted_name = format_extracted_name(original_name)
            normalized_name = normalize_name(formatted_name)
            
            extracted_data[normalized_name] = {
                'dl_number': normalize_license_number(row['Driver License Number']),
                'exp_date': parse_date(row['Expiration Date']),
                'dob': row['Date of Birth'],
                'original_name': original_name,
                'formatted_name': formatted_name
            }
    
    # Load the provided CSV data
    csv_data = {}
    csv_file_path = os.path.join(paths['data_dir'], 'Operators.csv')
    print(f"\nLoading operator data from {csv_file_path}...")
    with open(csv_file_path, 'r', newline='') as file:
        reader = csv.DictReader(file)
        for row in reader:
            full_name = f"{row['LastName']} {row['FirstName']}".strip()
            name = normalize_name(full_name)
            
            csv_data[name] = {
                'dl_number': normalize_license_number(row['LicenseNbr']),
                'exp_date': parse_date(row['LicenseExp']),
                'dob': row['Birthdate'],
                'original_name': full_name
            }
    
    # Create a direct mapping between extracted names and CSV names
    # This will be used for exact name matching
    name_mapping = {}
    for extracted_name, data in extracted_data.items():
        formatted_name = data['formatted_name'].lower()
        
        # Find exact match in CSV data
        exact_match = None
        for csv_name, csv_info in csv_data.items():
            if formatted_name == csv_name:
                exact_match = csv_name
                break
        
        if exact_match:
            name_mapping[extracted_name] = exact_match
    
    # Compare the data
    matches = []
    dl_matches = []
    dl_mismatches = []
    exp_matches = []
    exp_mismatches = []
    expired_licenses = []
    expiring_soon = []  # Licenses expiring within 90 days
    potential_csv_errors = []  # New list for potential CSV errors
    
    # Debug: Print the first few entries from each dataset
    print("\nFirst few extracted entries:")
    for i, (name, data) in enumerate(list(extracted_data.items())[:3]):
        print(f"  {name} ({data['formatted_name']}): DL={data['dl_number']}, Exp={data['exp_date']}")
    
    print("\nFirst few CSV entries:")
    for i, (name, data) in enumerate(list(csv_data.items())[:3]):
        print(f"  {name}: DL={data['dl_number']}, Exp={data['exp_date']}")
    
    # For each extracted operator, try to find a match in the CSV
    print("\nComparing extracted data with CSV data...")
    for name, data in extracted_data.items():
        formatted_name = data['formatted_name'].lower()
        found = False
        
        # First try exact match with formatted name
        for csv_name, csv_info in csv_data.items():
            # Try exact match first
            if formatted_name == csv_name:
                found = True
                match_info = {
                    'extracted_name': data['original_name'],
                    'formatted_name': data['formatted_name'],
                    'csv_name': csv_info['original_name'],
                    'extracted_dl': data['dl_number'],
                    'csv_dl': csv_info['dl_number'],
                    'extracted_exp': data['exp_date'],
                    'csv_exp': csv_info['exp_date'],
                    'extracted_dob': data['dob'],
                    'csv_dob': csv_info['dob']
                }
                matches.append(match_info)
                
                # Check if license numbers match
                if data['dl_number'] and csv_info['dl_number']:
                    # Calculate similarity between license numbers
                    dl_similarity = calculate_similarity(data['dl_number'], csv_info['dl_number'])
                    match_info['dl_similarity'] = dl_similarity
                    
                    if data['dl_number'] == csv_info['dl_number']:
                        dl_matches.append(match_info)
                    else:
                        dl_mismatches.append(match_info)
                        
                        # If similarity is high but not exact, it might be a CSV error
                        if dl_similarity > 0.7:  # 70% similar
                            potential_csv_errors.append({
                                'type': 'license_number',
                                'operator': data['formatted_name'],
                                'extracted': data['dl_number'],
                                'csv': csv_info['dl_number'],
                                'similarity': dl_similarity,
                                'recommendation': 'Check license number in CSV'
                            })
                
                # Check if expiration dates match
                if data['exp_date'] and csv_info['exp_date']:
                    if data['exp_date'].date() == csv_info['exp_date'].date():
                        exp_matches.append(match_info)
                    else:
                        exp_mismatches.append(match_info)
                        
                        # If extracted date is more recent, it might be a CSV error
                        if data['exp_date'] > csv_info['exp_date']:
                            potential_csv_errors.append({
                                'type': 'expiration_date',
                                'operator': data['formatted_name'],
                                'extracted': data['exp_date'].strftime('%m/%d/%Y'),
                                'csv': csv_info['exp_date'].strftime('%m/%d/%Y'),
                                'similarity': 'N/A',
                                'recommendation': 'CSV expiration date may be outdated'
                            })
                
                # Check if license is expired or expiring soon
                if data['exp_date']:
                    today = datetime.now()
                    days_until_expiration = (data['exp_date'] - today).days
                    
                    if days_until_expiration < 0:
                        expired_licenses.append(match_info)
                    elif days_until_expiration <= 90:  # Expiring within 90 days
                        expiring_info = match_info.copy()
                        expiring_info['days_remaining'] = days_until_expiration
                        expiring_soon.append(expiring_info)
                
                break
        
        # If no exact match found, try removing extra spaces
        if not found:
            formatted_name_no_spaces = re.sub(r'\s+', '', formatted_name)
            for csv_name, csv_info in csv_data.items():
                csv_name_no_spaces = re.sub(r'\s+', '', csv_name)
                if formatted_name_no_spaces == csv_name_no_spaces:
                    found = True
                    match_info = {
                        'extracted_name': data['original_name'],
                        'formatted_name': data['formatted_name'],
                        'csv_name': csv_info['original_name'],
                        'extracted_dl': data['dl_number'],
                        'csv_dl': csv_info['dl_number'],
                        'extracted_exp': data['exp_date'],
                        'csv_exp': csv_info['exp_date'],
                        'extracted_dob': data['dob'],
                        'csv_dob': csv_info['dob']
                    }
                    matches.append(match_info)
                    
                    # Check if license numbers match
                    if data['dl_number'] and csv_info['dl_number']:
                        # Calculate similarity between license numbers
                        dl_similarity = calculate_similarity(data['dl_number'], csv_info['dl_number'])
                        match_info['dl_similarity'] = dl_similarity
                        
                        if data['dl_number'] == csv_info['dl_number']:
                            dl_matches.append(match_info)
                        else:
                            dl_mismatches.append(match_info)
                            
                            # If similarity is high but not exact, it might be a CSV error
                            if dl_similarity > 0.7:  # 70% similar
                                potential_csv_errors.append({
                                    'type': 'license_number',
                                    'operator': data['formatted_name'],
                                    'extracted': data['dl_number'],
                                    'csv': csv_info['dl_number'],
                                    'similarity': dl_similarity,
                                    'recommendation': 'Check license number in CSV'
                                })
                    
                    # Check if expiration dates match
                    if data['exp_date'] and csv_info['exp_date']:
                        if data['exp_date'].date() == csv_info['exp_date'].date():
                            exp_matches.append(match_info)
                        else:
                            exp_mismatches.append(match_info)
                            
                            # If extracted date is more recent, it might be a CSV error
                            if data['exp_date'] > csv_info['exp_date']:
                                potential_csv_errors.append({
                                    'type': 'expiration_date',
                                    'operator': data['formatted_name'],
                                    'extracted': data['exp_date'].strftime('%m/%d/%Y'),
                                    'csv': csv_info['exp_date'].strftime('%m/%d/%Y'),
                                    'similarity': 'N/A',
                                    'recommendation': 'CSV expiration date may be outdated'
                                })
                    
                    # Check if license is expired or expiring soon
                    if data['exp_date']:
                        today = datetime.now()
                        days_until_expiration = (data['exp_date'] - today).days
                        
                        if days_until_expiration < 0:
                            expired_licenses.append(match_info)
                        elif days_until_expiration <= 90:  # Expiring within 90 days
                            expiring_info = match_info.copy()
                            expiring_info['days_remaining'] = days_until_expiration
                            expiring_soon.append(expiring_info)
                    
                    break
        
        if not found:
            not_found_in_csv.append(data['formatted_name'])
    
    # Check for operators in CSV but not in our extracted data
    print("\nChecking for operators in CSV but not in extracted data...")
    for name, data in csv_data.items():
        found = False
        name_no_spaces = re.sub(r'\s+', '', name)
        
        for extracted_name, ext_data in extracted_data.items():
            formatted_name = ext_data['formatted_name'].lower()
            formatted_name_no_spaces = re.sub(r'\s+', '', formatted_name)
            
            # Try both with and without spaces
            if formatted_name == name or formatted_name_no_spaces == name_no_spaces:
                found = True
                break
        
        if not found:
            not_found_in_extracted.append(data['original_name'])
    
    # Write the results to CSV files
    print("\nWriting results to CSV files...")
    
    # Write matches to CSV
    with open(os.path.join(paths['output_dir'], 'dl_matches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Extracted Name', 'Formatted Name', 'CSV Name', 'Extracted DL', 'CSV DL', 'DL Match', 'Extracted Exp Date', 'CSV Exp Date', 'Exp Match', 'Is Expired'])
        for match in matches:
            extracted_exp = match['extracted_exp']
            csv_exp = match['csv_exp']
            
            dl_match = "Yes" if match['extracted_dl'] and match['csv_dl'] and match['extracted_dl'] == match['csv_dl'] else "No"
            exp_match = "Yes" if extracted_exp and csv_exp and extracted_exp.date() == csv_exp.date() else "No"
            is_expired = check_expired(extracted_exp)
            
            writer.writerow([
                match['extracted_name'], 
                match['formatted_name'],
                match['csv_name'], 
                match['extracted_dl'], 
                match['csv_dl'],
                dl_match,
                extracted_exp.strftime('%m/%d/%Y') if extracted_exp else 'Not found',
                csv_exp.strftime('%m/%d/%Y') if csv_exp else 'Not found',
                exp_match,
                is_expired
            ])
    
    # Write expired licenses to CSV
    with open(os.path.join(paths['output_dir'], 'expired_licenses.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name', 'Driver License Number', 'Expiration Date'])
        for expired in expired_licenses:
            writer.writerow([
                expired['formatted_name'],
                expired['extracted_dl'],
                expired['extracted_exp'].strftime('%m/%d/%Y') if expired['extracted_exp'] else 'Not found'
            ])
    
    # Write expiring soon licenses to CSV
    with open(os.path.join(paths['output_dir'], 'expiring_soon.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name', 'Driver License Number', 'Expiration Date', 'Days Remaining'])
        for expiring in expiring_soon:
            writer.writerow([
                expiring['formatted_name'],
                expiring['extracted_dl'],
                expiring['extracted_exp'].strftime('%m/%d/%Y') if expiring['extracted_exp'] else 'Not found',
                expiring['days_remaining']
            ])
    
    # Write license number mismatches to CSV
    with open(os.path.join(paths['output_dir'], 'dl_mismatches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Extracted Name', 'Formatted Name', 'CSV Name', 'Extracted DL', 'CSV DL', 'Similarity'])
        for mismatch in dl_mismatches:
            similarity = mismatch.get('dl_similarity', 0) * 100
            writer.writerow([
                mismatch['extracted_name'],
                mismatch['formatted_name'],
                mismatch['csv_name'],
                mismatch['extracted_dl'],
                mismatch['csv_dl'],
                f"{similarity:.1f}%"
            ])
    
    # Write expiration date mismatches to CSV
    with open(os.path.join(paths['output_dir'], 'exp_mismatches.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Extracted Name', 'Formatted Name', 'CSV Name', 'Extracted Exp Date', 'CSV Exp Date'])
        for mismatch in exp_mismatches:
            extracted_exp = mismatch['extracted_exp']
            csv_exp = mismatch['csv_exp']
            writer.writerow([
                mismatch['extracted_name'],
                mismatch['formatted_name'],
                mismatch['csv_name'],
                extracted_exp.strftime('%m/%d/%Y') if extracted_exp else 'Not found',
                csv_exp.strftime('%m/%d/%Y') if csv_exp else 'Not found'
            ])
    
    # Write operators not found in CSV to CSV
    with open(os.path.join(paths['output_dir'], 'not_in_csv.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name'])
        for name in not_found_in_csv:
            writer.writerow([name])
    
    # Write operators not found in extracted data to CSV
    with open(os.path.join(paths['output_dir'], 'not_in_extracted.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name'])
        for name in not_found_in_extracted:
            writer.writerow([name])
    
    # Write potential CSV errors to CSV
    with open(os.path.join(paths['output_dir'], 'potential_csv_errors.csv'), 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Operator Name', 'Type', 'Extracted Value', 'CSV Value', 'Similarity', 'Recommendation'])
        for error in potential_csv_errors:
            writer.writerow([
                error['operator'],
                error['type'],
                error['extracted'],
                error['csv'],
                f"{error['similarity'] * 100:.1f}%" if error['similarity'] != 'N/A' else 'N/A',
                error['recommendation']
            ])
    
    # Calculate percentages
    total_extracted = len(extracted_data)
    total_csv = len(csv_data)
    total_matches = len(matches)
    
    match_percent = (total_matches / total_extracted) * 100 if total_extracted > 0 else 0
    dl_match_percent = (len(dl_matches) / total_matches) * 100 if total_matches > 0 else 0
    dl_mismatch_percent = (len(dl_mismatches) / total_matches) * 100 if total_matches > 0 else 0
    exp_match_percent = (len(exp_matches) / total_matches) * 100 if total_matches > 0 else 0
    exp_mismatch_percent = (len(exp_mismatches) / total_matches) * 100 if total_matches > 0 else 0
    expired_percent = (len(expired_licenses) / total_extracted) * 100 if total_extracted > 0 else 0
    expiring_soon_percent = (len(expiring_soon) / total_extracted) * 100 if total_extracted > 0 else 0
    not_found_in_csv_percent = (len(not_found_in_csv) / total_extracted) * 100 if total_extracted > 0 else 0
    not_found_in_extracted_percent = (len(not_found_in_extracted) / total_csv) * 100 if total_csv > 0 else 0
    potential_errors_percent = (len(potential_csv_errors) / total_matches) * 100 if total_matches > 0 else 0
    
    # Write comparison summary
    with open(os.path.join(paths['output_dir'], 'comparison_summary.txt'), 'w') as file:
        file.write(f"Comparison Summary\n")
        file.write(f"=================\n\n")
        file.write(f"Total operators processed: {len(extracted_data)}\n")
        file.write(f"Total operators in CSV: {len(csv_data)}\n")
        file.write(f"Operators matched: {len(matches)}\n")
        file.write(f"DL matches: {len(dl_matches)}\n")
        file.write(f"DL mismatches: {len(dl_mismatches)}\n")
        file.write(f"Expiration date matches: {len(exp_matches)}\n")
        file.write(f"Expiration date mismatches: {len(exp_mismatches)}\n")
        file.write(f"Expired licenses: {len(expired_licenses)}\n")
        file.write(f"Licenses expiring soon: {len(expiring_soon)}\n")
        file.write(f"Operators not found in CSV: {len(not_found_in_csv)}\n")
        file.write(f"Operators not found in extracted data: {len(not_found_in_extracted)}\n")
        file.write(f"Potential CSV errors: {len(potential_csv_errors)}\n")
    
    # Print summary to console
    print("\nComparison Summary:")
    print(f"Total operators processed: {len(extracted_data)}")
    print(f"Total operators in CSV: {len(csv_data)}")
    print(f"Operators matched: {len(matches)}")
    print(f"DL matches: {len(dl_matches)}")
    print(f"DL mismatches: {len(dl_mismatches)}")
    print(f"Expiration date matches: {len(exp_matches)}")
    print(f"Expiration date mismatches: {len(exp_mismatches)}")
    print(f"Expired licenses: {len(expired_licenses)}")
    print(f"Licenses expiring soon: {len(expiring_soon)}")
    print(f"Operators not found in CSV: {len(not_found_in_csv)}")
    print(f"Operators not found in extracted data: {len(not_found_in_extracted)}")
    print(f"Potential CSV errors: {len(potential_csv_errors)}")
    
    print("\nResults written to CSV files in {paths['output_dir']} directory")
    
    return {
        'matches': matches,
        'dl_matches': dl_matches,
        'dl_mismatches': dl_mismatches,
        'exp_matches': exp_matches,
        'exp_mismatches': exp_mismatches,
        'expired_licenses': expired_licenses,
        'expiring_soon': expiring_soon,
        'not_found_in_csv': not_found_in_csv,
        'not_found_in_extracted': not_found_in_extracted,
        'potential_csv_errors': potential_csv_errors
    }

if __name__ == "__main__":
    compare_dl_info(verbose=True) 