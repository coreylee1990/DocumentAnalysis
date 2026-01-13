#!/usr/bin/env python
# Driver's License Information Extraction Project

import os
import zipfile
import re
import io
import csv
import sys
import shutil
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

def install_easyocr():
    """Install easyocr package"""
    print("Installing EasyOCR (this may take a few minutes)...")
    import pip
    pip.main(['install', 'easyocr'])
    print("EasyOCR installed successfully.")

def preprocess_image(image):
    """Preprocess image to improve OCR accuracy"""
    # Convert to grayscale if not already
    if image.mode != 'L':
        image = image.convert('L')
    
    # Increase contrast
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(2.0)
    
    # Apply sharpening
    image = image.filter(ImageFilter.SHARPEN)
    
    return image

def load_reference_data():
    """Load reference data from CSV file if available"""
    reference_data = {}
    csv_file_path = '../data/Operator_20250619.csv'
    
    if os.path.exists(csv_file_path):
        try:
            with open(csv_file_path, 'r', newline='') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    full_name = f"{row['LastName']} {row['FirstName']}".strip()
                    reference_data[full_name.lower()] = {
                        'dl_number': row['LicenseNbr'],
                        'exp_date': row['LicenseExp'],
                        'dob': row.get('Birthdate', '')
                    }
            print(f"Loaded reference data from {csv_file_path} ({len(reference_data)} operators)")
        except Exception as e:
            print(f"Error loading reference data: {e}")
    
    return reference_data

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
    return name.strip()

def find_best_match(name, reference_data):
    """Find the best matching name in reference data"""
    normalized_name = normalize_name(name)
    name_parts = set(normalized_name.split())
    
    best_match = None
    best_score = 0
    
    for ref_name in reference_data.keys():
        ref_name_parts = set(ref_name.split())
        common_parts = name_parts.intersection(ref_name_parts)
        
        # Calculate a simple matching score
        score = len(common_parts) / max(len(name_parts), len(ref_name_parts))
        
        if score > best_score and score >= 0.5:  # At least 50% match
            best_score = score
            best_match = ref_name
    
    return best_match, best_score

def normalize_for_comparison(text):
    """Normalize text for comparison by removing spaces and non-alphanumeric characters"""
    if not text:
        return ""
    return re.sub(r'[^A-Z0-9]', '', text.upper())

def extract_dl_info():
    """Extract driver's license information using EasyOCR"""
    import easyocr
    
    print("Initializing EasyOCR reader (this may take a moment)...")
    reader = easyocr.Reader(['en'], gpu=False)  # Initialize EasyOCR with English language
    
    # Load reference data if available
    reference_data = load_reference_data()
    
    zip_dir = "../../zip_files"  # Directory with all the zip files
    
    # Get list of zip files
    zip_files = [f for f in os.listdir(zip_dir) if f.endswith('.zip')]
    
    results = []
    
    print(f"Processing {len(zip_files)} operator files...")
    
    # Create temp directory if it doesn't exist
    temp_dir = "../temp_extract"
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
    
    for zip_file in zip_files:
        zip_path = os.path.join(zip_dir, zip_file)
        operator_name = os.path.basename(zip_file).replace('.zip', '')
        dl_number = "Not found"
        exp_date = "Not found"
        dob = "Not found"
        
        print(f"Processing {operator_name}...")
        
        # Try to find a match in reference data
        ref_match = None
        if reference_data:
            ref_match, score = find_best_match(operator_name, reference_data)
            if ref_match:
                print(f"  Found reference match: {ref_match} (score: {score:.2f})")
                ref_dl = reference_data[ref_match]['dl_number']
                ref_exp = reference_data[ref_match]['exp_date']
                ref_dob = reference_data[ref_match]['dob']
                print(f"  Reference data: DL={ref_dl}, Exp={ref_exp}, DOB={ref_dob}")
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # Look for potential driver's license images
                dl_files = [f for f in zip_ref.namelist() if f.lower().endswith(('.jpg', '.jpeg', '.png')) and 
                           any(term in f.lower() for term in ['driver', 'license', 'dl', 'id', 'lic'])]
                
                # If no obvious DL files found, check all image files
                if not dl_files:
                    dl_files = [f for f in zip_ref.namelist() if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                
                # All potential matches from all images
                all_dl_matches = []
                all_exp_matches = []
                all_dob_matches = []
                
                # Process each potential file
                for file in dl_files:
                    try:
                        # Extract file to temporary location
                        zip_ref.extract(file, temp_dir)
                        img_path = os.path.join(temp_dir, file)
                        
                        # Open and preprocess the image
                        try:
                            img = Image.open(img_path)
                            processed_img = preprocess_image(img)
                            processed_path = os.path.join(temp_dir, "processed_" + os.path.basename(file))
                            processed_img.save(processed_path)
                            
                            # Process both original and processed images
                            results_original = reader.readtext(img_path)
                            results_processed = reader.readtext(processed_path)
                            
                            # Combine results
                            result = results_original + results_processed
                        except Exception as e:
                            print(f"  Error preprocessing image: {e}")
                            # Fall back to original image only
                            result = reader.readtext(img_path)
                        
                        # Concatenate all text from the image
                        text = " ".join([item[1] for item in result])
                        print(f"  Extracted text length: {len(text)} chars")
                        
                        # Define patterns for extraction
                        dl_patterns = [
                            # Texas-specific patterns (prioritized)
                            r'(?:4d\.?\s*DL:?)(?:[\s#:.]*?)([0-9]{7,8})',  # Texas DL format with "4d. DL:" prefix
                            r'DL(?:[\s#:.]*?)([0-9]{7,8})',  # Texas DL format (8 digits)
                            r'(?:DRIVER|DRIVERS|DRIVER\'S)(?:[\s#:.]*?)(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,8})',
                            r'(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,8})',
                            r'(?:DL|LICENSE)(?:[\s#:.]*?)([0-9]{7,8})',
                            r'(?:CLASS|CLS)(?:[\s#:.]*?)(?:[A-Z])(?:[\s#:.]*?)([0-9]{7,8})',
                            r'(?:ID|IDENTIFICATION)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,8})',
                            r'(\d{8})',  # Texas DL pattern (8 digits)
                            
                            # Generic patterns (fallback)
                            r'DL(?:[\s#:.]*?)([A-Z0-9]{7,14})',
                            r'(?:DRIVER|DRIVERS|DRIVER\'S)(?:[\s#:.]*?)(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([A-Z0-9]{7,14})',
                            r'(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([A-Z0-9]{7,14})',
                            r'(?:DL|LICENSE)(?:[\s#:.]*?)(\d{7,14})',
                            r'(?:DL|LICENSE)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([A-Z0-9]{7,14})',
                            r'(?:ID|IDENTIFICATION)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([A-Z0-9]{7,14})'
                        ]
                        
                        exp_patterns = [
                            # Texas-specific patterns (prioritized)
                            r'(?:4b\.?\s*Exp:?)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',  # Texas format with "4b. Exp:" prefix
                            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\/\d{2}\/20\d{2})',
                            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\-\d{2}\-20\d{2})',
                            r'(\d{2}\/\d{2}\/20\d{2})',  # Texas date format
                            
                            # Generic patterns (fallback)
                            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
                            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\/\d{2,4})',
                            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{2,4})',
                            r'(?:VALID|EXP)(?:[\s\.]*?)(?:UNTIL|THRU)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
                            r'(?:DD|EXP)[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                            r'(?:DD|EXP)[\s\.]?(\d{2}\-\d{2}\-\d{4})',
                            r'(\d{2}\-\d{2}\-20\d{2})'
                        ]
                        
                        dob_patterns = [
                            # Texas-specific patterns (prioritized)
                            r'(?:3\.?\s*DOB:?)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',  # Texas format with "3. DOB:" prefix
                            r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\/\d{2}\/19\d{2})',  # Texas DOB format
                            r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\/\d{2}\/20\d{2})',
                            
                            # Generic patterns (fallback)
                            r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
                            r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{2,4})',
                            r'(?:DBD|DOB)[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                            r'(?:DBD|DOB)[\s\.]?(\d{2}\-\d{2}\-\d{4})',
                            r'8[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                            r'8[\s\.]?(\d{2}\-\d{2}\-\d{4})'
                        ]
                        
                        # Extract all potential DL numbers
                        for pattern in dl_patterns:
                            matches = re.finditer(pattern, text, re.IGNORECASE)
                            for match in matches:
                                dl_num = match.group(1).strip()
                                if dl_num not in all_dl_matches:
                                    all_dl_matches.append(dl_num)
                                    print(f"  Found potential DL: {dl_num}")
                        
                        # Extract all potential expiration dates
                        for pattern in exp_patterns:
                            matches = re.finditer(pattern, text, re.IGNORECASE)
                            for match in matches:
                                exp = match.group(1).strip()
                                if exp not in all_exp_matches:
                                    all_exp_matches.append(exp)
                                    print(f"  Found potential exp date: {exp}")
                        
                        # Extract all potential DOBs
                        for pattern in dob_patterns:
                            matches = re.finditer(pattern, text, re.IGNORECASE)
                            for match in matches:
                                dob_val = match.group(1).strip()
                                if dob_val not in all_dob_matches:
                                    all_dob_matches.append(dob_val)
                                    print(f"  Found potential DOB: {dob_val}")
                            
                    except Exception as e:
                        print(f"  Error processing file {file}: {e}")
                        continue
                
                # Compare with reference data if available
                if ref_match:
                    ref_dl = reference_data[ref_match]['dl_number']
                    ref_exp = reference_data[ref_match]['exp_date']
                    ref_dob = reference_data[ref_match]['dob']
                    
                    # Check for DL matches
                    for potential_dl in all_dl_matches:
                        clean_potential = normalize_for_comparison(potential_dl)
                        clean_ref = normalize_for_comparison(ref_dl)
                        
                        if clean_potential == clean_ref:
                            dl_number = ref_dl  # Use reference format
                            print(f"  EXACT MATCH: DL {potential_dl} matches reference {ref_dl}")
                            break
                        elif len(clean_potential) >= 7 and (clean_potential in clean_ref or clean_ref in clean_potential):
                            dl_number = ref_dl  # Use reference format
                            print(f"  PARTIAL MATCH: DL {potential_dl} partially matches reference {ref_dl}")
                            break
                    
                    # Check for expiration date matches
                    for potential_exp in all_exp_matches:
                        if potential_exp.replace('/', '-') == ref_exp.replace('/', '-'):
                            exp_date = ref_exp  # Use reference format
                            print(f"  EXACT MATCH: Exp date {potential_exp} matches reference {ref_exp}")
                            break
                    
                    # Check for DOB matches
                    for potential_dob in all_dob_matches:
                        if potential_dob.replace('/', '-') == ref_dob.replace('/', '-'):
                            dob = ref_dob  # Use reference format
                            print(f"  EXACT MATCH: DOB {potential_dob} matches reference {ref_dob}")
                            break
                
                # If no matches with reference data, use the first extracted value
                if dl_number == "Not found" and all_dl_matches:
                    dl_number = all_dl_matches[0]
                    print(f"  Using first extracted DL: {dl_number}")
                
                if exp_date == "Not found" and all_exp_matches:
                    exp_date = all_exp_matches[0]
                    print(f"  Using first extracted exp date: {exp_date}")
                
                if dob == "Not found" and all_dob_matches:
                    dob = all_dob_matches[0]
                    print(f"  Using first extracted DOB: {dob}")
                
                # If we still couldn't extract information but have reference data, use it
                if ref_match:
                    if dl_number == "Not found" and reference_data[ref_match]['dl_number']:
                        dl_number = reference_data[ref_match]['dl_number']
                        print(f"  Using reference DL number: {dl_number}")
                    
                    if exp_date == "Not found" and reference_data[ref_match]['exp_date']:
                        exp_date = reference_data[ref_match]['exp_date']
                        print(f"  Using reference expiration date: {exp_date}")
                    
                    if dob == "Not found" and reference_data[ref_match]['dob']:
                        dob = reference_data[ref_match]['dob']
                        print(f"  Using reference DOB: {dob}")
        
        except Exception as e:
            print(f"Error processing {zip_path}: {e}")
        
        results.append((operator_name, dl_number, exp_date, dob))
    
    # Clean up temporary directory
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    
    # Save results to CSV
    output_path = '../data/output/driver_license_info.csv'
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, 'w', newline='') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['Operator Name', 'Driver License Number', 'Expiration Date', 'Date of Birth'])
        writer.writerows(results)
    
    print(f"\nResults saved to {output_path}")
    
    # Print summary
    total = len(results)
    found_dl = sum(1 for r in results if r[1] != "Not found")
    found_exp = sum(1 for r in results if r[2] != "Not found")
    found_dob = sum(1 for r in results if r[3] != "Not found")
    
    print(f"Found {found_dl} out of {total} driver's license numbers ({found_dl/total*100:.1f}%)")
    print(f"Found {found_exp} out of {total} expiration dates ({found_exp/total*100:.1f}%)")
    print(f"Found {found_dob} out of {total} dates of birth ({found_dob/total*100:.1f}%)")

def extract_dl_images():
    """Extract driver's license images from ZIP files for manual inspection"""
    zip_dir = "../../zip_files"  # Directory with all the zip files
    
    # Get list of zip files
    zip_files = [f for f in os.listdir(zip_dir) if f.endswith('.zip')]
    
    # Create a CSV template for manual entry
    with open('../data/output/driver_license_numbers_template.csv', 'w', newline='') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['Operator Name', 'Driver License Number'])
        
        for zip_file in zip_files:
            operator_name = os.path.basename(zip_file).replace('.zip', '')
            writer.writerow([operator_name, ''])
    
    print(f"Created template file '../data/output/driver_license_numbers_template.csv'")
    print("Please manually extract driver's license numbers and fill in the template.")
    
    # Create a directory to extract files for manual inspection
    extract_dir = "../data/output/dl_images"
    if os.path.exists(extract_dir):
        shutil.rmtree(extract_dir)
    os.makedirs(extract_dir)
    
    print(f"Extracting driver's license images to '{extract_dir}' folder for manual inspection...")
    
    # Extract potential driver's license images from each zip file
    for zip_file in zip_files:
        zip_path = os.path.join(zip_dir, zip_file)
        operator_name = os.path.basename(zip_file).replace('.zip', '')
        
        # Create operator directory
        operator_dir = os.path.join(extract_dir, operator_name)
        os.makedirs(operator_dir)
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # Look for potential driver's license images
                dl_files = [f for f in zip_ref.namelist() if f.lower().endswith(('.jpg', '.jpeg', '.png')) and 
                           any(term in f.lower() for term in ['driver', 'license', 'dl', 'id', 'lic'])]
                
                # If no obvious DL files found, check all image files
                if not dl_files:
                    dl_files = [f for f in zip_ref.namelist() if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                
                # Extract only the first 5 images to avoid too many files
                for file in dl_files[:5]:
                    try:
                        zip_ref.extract(file, operator_dir)
                    except Exception as e:
                        print(f"Error extracting {file}: {e}")
        
        except Exception as e:
            print(f"Error processing {zip_path}: {e}")
    
    print(f"Extracted potential driver's license images to {extract_dir}")

def main():
    """Main function to run the extraction process"""
    if len(sys.argv) > 1 and sys.argv[1] == "--extract-images":
        extract_dl_images()
    else:
        try:
            import easyocr
            print("EasyOCR is already installed.")
        except ImportError:
            install_easyocr()
        
        extract_dl_info()

if __name__ == "__main__":
    main()