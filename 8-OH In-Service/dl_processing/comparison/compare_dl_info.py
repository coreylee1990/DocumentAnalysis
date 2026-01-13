import csv
import os
import re
from datetime import datetime, timedelta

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

STATE_CODE = "OH"
STATE_NAME = "Ohio"
CSV_FILE = 'Operators.csv'

def normalize_name(name):
    """Normalize a name for comparison by removing special characters and converting to lowercase"""
    # Remove the date suffix if present
    name = re.sub(r'-\d+\.\d+\.\d+$', '', name)
    # Replace underscores with spaces
    name = name.replace('_', ' ')
    # Convert to lowercase
    name = name.lower()
    # Remove special characters
    name = re.sub(r'[^\w\s]', '', name)
    # Normalize whitespace (replace multiple spaces with single space)
    name = re.sub(r'\s+', ' ', name)
    return name.strip()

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
    """Calculate Levenshtein distance similarity between two strings"""
    if not str1 or not str2: return 0.0
    str1, str2 = str1.upper(), str2.upper()
    m, n = len(str1), len(str2)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            temp = dp[j]
            if str1[i-1] == str2[j-1]:
                dp[j] = prev
            else:
                dp[j] = 1 + min(dp[j], dp[j-1], prev)
            prev = temp
    max_len = max(m, n)
    if max_len == 0: return 1.0
    return 1.0 - (dp[n] / max_len)

def format_extracted_name(name):
    """Format extracted name from file name to 'Lastname Firstname'"""
    name = re.sub(r'-\d+\.\d+\.\d+$', '', name)
    name = name.replace('_', ' ')
    parts = [part.capitalize() for part in name.split()]
    name = ' '.join(parts)
    return re.sub(r'\s+', ' ', name).strip()

def is_valid_dl(dl_number):
    """Validate OH driver's license format: 2 letters, 6 numbers."""
    return re.match(r'^[A-Z]{2}\d{6}$', dl_number, re.IGNORECASE) is not None

def get_reference_data(file_path):
    # Standardize column names
    if 'OH' in df.columns:
        df.rename(columns={'OH': 'LicenseNumber'}, inplace=True)
    elif 'License Number' in df.columns:
        df.rename(columns={'License Number': 'LicenseNumber'}, inplace=True)

def compare_dl_info(verbose=False):
    """Main comparison logic"""
    print(f"Starting {STATE_NAME} Driver's License Comparison...")
    paths = get_project_paths()

    # Load extracted data
    extracted_data = {}
    extracted_csv_path = os.path.join(paths['data_dir'], 'driver_license_info.csv')
    print(f"\nLoading extracted data from {extracted_csv_path}...")
    try:
        with open(extracted_csv_path, 'r', newline='') as file:
            reader = csv.DictReader(file)
            for row in reader:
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
    except FileNotFoundError:
        print(f"ERROR: Extracted data file not found at {extracted_csv_path}")
        return

    # Load reference CSV data
    csv_data = {}
    csv_file_path = os.path.join(paths['data_dir'], 'Operators.csv')
    print(f"\nLoading operator data from {csv_file_path}...")
    try:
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
    except FileNotFoundError:
        print(f"ERROR: Operator data file not found at {csv_file_path}")
        return

    # --- Comparison Logic ---
    matches, dl_matches, dl_mismatches, exp_matches, exp_mismatches = [], [], [], [], []
    expired_licenses, expiring_soon, potential_csv_errors = [], [], []

    print("\nComparing extracted data with CSV data...")
    for norm_name, extracted_info in extracted_data.items():
        match_info = None
        if norm_name in csv_data:
            csv_info = csv_data[norm_name]
            match_info = {
                'extracted_name': extracted_info['original_name'], 'formatted_name': extracted_info['formatted_name'],
                'csv_name': csv_info['original_name'], 'extracted_dl': extracted_info['dl_number'],
                'csv_dl': csv_info['dl_number'], 'extracted_exp': extracted_info['exp_date'],
                'csv_exp': csv_info['exp_date'], 'extracted_dob': extracted_info['dob'], 'csv_dob': csv_info['dob']
            }
            matches.append(match_info)

            # DL comparison
            if extracted_info['dl_number'] and csv_info['dl_number']:
                dl_similarity = calculate_similarity(extracted_info['dl_number'], csv_info['dl_number'])
                match_info['dl_similarity'] = dl_similarity
                if extracted_info['dl_number'] == csv_info['dl_number']:
                    dl_matches.append(match_info)
                else:
                    dl_mismatches.append(match_info)
                    if dl_similarity > 0.7:
                        potential_csv_errors.append({'type': 'license_number', 'operator': extracted_info['formatted_name'], 'extracted': extracted_info['dl_number'], 'csv': csv_info['dl_number'], 'similarity': dl_similarity, 'recommendation': 'Check license number in CSV'})

            # Expiration date comparison
            if extracted_info['exp_date'] and csv_info['exp_date']:
                if extracted_info['exp_date'].date() == csv_info['exp_date'].date():
                    exp_matches.append(match_info)
                else:
                    exp_mismatches.append(match_info)
                    if extracted_info['exp_date'] > csv_info['exp_date']:
                        potential_csv_errors.append({'type': 'expiration_date', 'operator': extracted_info['formatted_name'], 'extracted': extracted_info['exp_date'].strftime('%m/%d/%Y'), 'csv': csv_info['exp_date'].strftime('%m/%d/%Y'), 'similarity': 'N/A', 'recommendation': 'CSV expiration date may be outdated'})

            # Check for expired or expiring soon
            if extracted_info['exp_date']:
                if extracted_info['exp_date'] < datetime.now():
                    expired_licenses.append(match_info)
                elif (extracted_info['exp_date'] - datetime.now()) <= timedelta(days=90):
                    expiring_soon.append(match_info)

    # --- Find missing operators ---
    extracted_names = set(extracted_data.keys())
    csv_names = set(csv_data.keys())
    not_found_in_csv = [extracted_data[name]['formatted_name'] for name in extracted_names - csv_names]
    not_found_in_extracted = [csv_data[name]['original_name'] for name in csv_names - extracted_names]

    # --- Generate Reports ---
    write_csv_report(os.path.join(paths['output_dir'], 'dl_mismatches.csv'), ['Extracted Name', 'Formatted Name', 'CSV Name', 'Extracted DL', 'CSV DL', 'Similarity'], dl_mismatches)
    write_csv_report(os.path.join(paths['output_dir'], 'exp_mismatches.csv'), ['Extracted Name', 'Formatted Name', 'CSV Name', 'Extracted Exp Date', 'CSV Exp Date'], exp_mismatches)
    write_csv_report(os.path.join(paths['output_dir'], 'expired_licenses.csv'), ['Operator Name', 'Driver License Number', 'Expiration Date'], expired_licenses, 'exp')
    write_csv_report(os.path.join(paths['output_dir'], 'expiring_soon.csv'), ['Operator Name', 'Driver License Number', 'Expiration Date', 'Days Remaining'], expiring_soon, 'exp_soon')
    
    with open(os.path.join(paths['output_dir'], 'potential_csv_errors.csv'), 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['type', 'operator', 'extracted', 'csv', 'similarity', 'recommendation'])
        writer.writeheader()
        writer.writerows(potential_csv_errors)

    # --- Print Summary ---
    summary = {
        'total_extracted': len(extracted_data), 'total_csv': len(csv_data), 'matches': len(matches),
        'dl_matches': len(dl_matches), 'dl_mismatches': len(dl_mismatches), 'exp_matches': len(exp_matches),
        'exp_mismatches': len(exp_mismatches), 'expired_licenses': len(expired_licenses), 'expiring_soon': len(expiring_soon),
        'not_found_in_csv': len(not_found_in_csv), 'not_found_in_extracted': len(not_found_in_extracted),
        'potential_csv_errors': len(potential_csv_errors)
    }
    print_summary(summary)
    save_summary_report(summary, paths, not_found_in_csv, not_found_in_extracted)
    print(f"\nReports saved to {paths['output_dir']}")

def write_csv_report(file_path, headers, data, report_type=None):
    """Utility function to write data to a CSV file"""
    with open(file_path, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        for item in data:
            if report_type == 'exp':
                row = [item['formatted_name'], item['extracted_dl'], item['extracted_exp'].strftime('%m/%d/%Y')]
            elif report_type == 'exp_soon':
                days = (item['extracted_exp'] - datetime.now()).days
                row = [item['formatted_name'], item['extracted_dl'], item['extracted_exp'].strftime('%m/%d/%Y'), days]
            else:
                row = [item.get(h.lower().replace(' ', '_'), '') for h in headers]
                if 'Similarity' in headers and 'dl_similarity' in item:
                    row[headers.index('Similarity')] = f"{item['dl_similarity']*100:.1f}%"
                if 'Extracted Exp Date' in headers and item.get('extracted_exp'):
                    row[headers.index('Extracted Exp Date')] = item['extracted_exp'].strftime('%m/%d/%Y')
                if 'CSV Exp Date' in headers and item.get('csv_exp'):
                    row[headers.index('CSV Exp Date')] = item['csv_exp'].strftime('%m/%d/%Y')
            writer.writerow(row)

def print_summary(summary):
    """Prints a summary of the comparison results to the console"""
    print("\n--- Comparison Summary ---")
    for key, value in summary.items():
        title = key.replace('_', ' ').title()
        print(f"{title}: {value}")
    print("--------------------------")

def save_summary_report(summary, paths, not_found_in_csv, not_found_in_extracted):
    """Saves a detailed summary report to a text file."""
    summary_path = os.path.join(paths['output_dir'], 'comparison_summary.txt')
    with open(summary_path, 'w') as file:
        file.write(f"{STATE_NAME} Driver's License Comparison Summary\n")
        file.write("="*40 + "\n")
        for key, value in summary.items():
            file.write(f"{key.replace('_', ' ').title()}: {value}\n")
        
        file.write("\n--- Operators Not Found in CSV ---\n")
        for name in not_found_in_csv:
            file.write(f"- {name}\n")
            
        file.write("\n--- Operators in CSV Not Found in Extracted Data ---\n")
        for name in not_found_in_extracted:
            file.write(f"- {name}\n")

if __name__ == "__main__":
    compare_dl_info(verbose=True) 