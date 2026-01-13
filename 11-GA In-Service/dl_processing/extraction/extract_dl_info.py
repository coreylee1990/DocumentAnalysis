#!/usr/bin/env python
# Driver's License Information Extraction Project - Georgia Version

import os
import re
import csv
import sys
import shutil
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import io

# Determine the absolute path to the project directory regardless of where the script is run from
def get_project_paths():
    """Get absolute paths to important directories"""
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Navigate to parent directories to find the main project paths
    project_dir = os.path.abspath(os.path.join(script_dir, '..', '..'))
    
    paths = {
        'project_dir': project_dir,
        'docs_dir': os.path.join(project_dir, 'Documents'),
        'data_dir': os.path.join(script_dir, '..', 'data'),
        'temp_dir': os.path.join(script_dir, '..', 'temp_extract'),
        'output_dir': os.path.join(script_dir, '..', 'data'),
    }
    
    # Create directories if they don't exist
    for path in [paths['temp_dir'], paths['data_dir'], paths['output_dir']]:
        if not os.path.exists(path):
            os.makedirs(path)
    
    return paths

def install_dependencies():
    """Install required packages"""
    print("Installing required packages...")
    import pip
    packages_to_install = ['easyocr', 'opencv-python']
    for package in packages_to_install:
        print(f"Installing {package}...")
        pip.main(['install', package])
    print("Dependencies installed successfully.")

def preprocess_image(image):
    """Preprocess image to improve OCR accuracy - SIMPLIFIED VERSION"""
    try:
        import cv2
    except ImportError:
        print("OpenCV not found, installing...")
        import pip
        pip.main(['install', 'opencv-python'])
        import cv2
    
    # Convert to grayscale if not already
    if image.mode != 'L':
        image = image.convert('L')
    
    # Create a simplified list with just the most effective processing
    processed_images = []
    
    # 1. High contrast version
    enhancer = ImageEnhance.Contrast(image)
    high_contrast = enhancer.enhance(3.0)
    processed_images.append(high_contrast)
    
    # 2. Convert to numpy for OpenCV processing
    img_array = np.array(high_contrast)
    
    # 3. Simple binary threshold
    _, binary = cv2.threshold(img_array, 140, 255, cv2.THRESH_BINARY)
    binary_pil = Image.fromarray(binary)
    processed_images.append(binary_pil)
    
    # 4. OTSU automatic threshold (if it works)
    try:
        _, otsu = cv2.threshold(img_array, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        otsu_pil = Image.fromarray(otsu)
        processed_images.append(otsu_pil)
    except Exception as e:
        print(f"  OTSU thresholding failed: {e}")
    
    return processed_images

def load_reference_data(paths):
    """Load reference data from CSV file if available"""
    reference_data = {}
    csv_file_path = os.path.join(paths['data_dir'], 'Operators.csv')
    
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
    # Remove file extension if present
    name = os.path.splitext(name)[0]
    # Remove the date suffix if present
    name = re.sub(r'-\d+\.\d+\.\d+$', '', name)
    # Replace underscores with spaces
    name = name.replace('_', ' ')
    # Remove "DriversLicense" suffix
    name = re.sub(r'DriversLicense\d*$', '', name)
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

def extract_regions(image):
    """Extract specific regions from a driver's license image"""
    width, height = image.size
    
    # Define regions where specific information is typically located on GA licenses
    # Format: (left, top, right, bottom) as a fraction of width/height
    regions = {
        # Optimized regions for Georgia licenses based on typical layout
        "dl_number_region": (0.3, 0.15, 0.95, 0.35),   # Top-right area for DL NO.
        "dl_number_region2": (0.2, 0.12, 0.95, 0.4),   # Wider region for DL number
        "dob_region": (0.3, 0.25, 0.95, 0.45),         # Middle section for DOB
        "exp_date_region": (0.3, 0.35, 0.95, 0.55),    # Lower section for EXP
        "name_region": (0.05, 0.4, 0.7, 0.65),         # Left side for name
        "full": (0, 0, 1.0, 1.0)                       # Full image as fallback
    }
    
    extracted_regions = {}
    
    # Extract each region
    for name, (left_pct, top_pct, right_pct, bottom_pct) in regions.items():
        left = int(width * left_pct)
        top = int(height * top_pct)
        right = int(width * right_pct)
        bottom = int(height * bottom_pct)
        
        # Ensure coordinates are within image bounds
        left = max(0, left)
        top = max(0, top)
        right = min(width, right)
        bottom = min(height, bottom)
        
        region = image.crop((left, top, right, bottom))
        extracted_regions[name] = region
    
    return extracted_regions

def is_valid_ga_dl(dl_number):
    """
    Validate if the string is likely a valid GA driver license number
    Georgia licenses are 9 digits (format: #########)
    """
    # Remove any spaces, hyphens, or special characters except letters
    clean_dl = re.sub(r'[^0-9]', '', dl_number)
    
    # Georgia format: 9 digits
    if len(clean_dl) == 9 and clean_dl.isdigit():
        return True
    
    return False

def process_license_image(img_path, reader):
    """Process a license image using region-based approach"""
    try:
        img = Image.open(img_path)
        
        # Extract specific regions
        regions = extract_regions(img)
        
        # Process each region with various filters
        all_results = []
        region_text = {}
        
        for region_name, region_img in regions.items():
            # Save original region for debugging if needed
            # region_img.save(f"debug_{region_name}.png")
            
            # Apply different preprocessing to each region
            processed_images = preprocess_image(region_img)
            
            region_results = []
            for proc_img in processed_images:
                try:
                    # Convert PIL image to a format EasyOCR can read
                    with io.BytesIO() as output:
                        proc_img.save(output, format="PNG")
                        img_bytes = output.getvalue()
                    
                    # Run OCR on the region
                    result = reader.readtext(img_bytes)
                    region_results.extend(result)
                except Exception as e:
                    print(f"  Error processing region {region_name}: {e}")
            
            # Extract text from region
            text = " ".join([item[1] for item in region_results])
            region_text[region_name] = text
            all_results.extend(region_results)
            
            print(f"  Region {region_name}: {len(text)} chars")
        
        print("  DEBUG: Finished processing all regions")
        return all_results, region_text
    except Exception as e:
        print(f"  Error in region processing: {e}")
        return [], {}

def extract_dl_info():
    """Extract driver's license information using EasyOCR"""
    import easyocr
    
    # Get project paths
    paths = get_project_paths()
    
    print("Initializing EasyOCR reader (this may take a moment)...")
    reader = easyocr.Reader(['en'], gpu=False)  # Initialize EasyOCR with English language
    
    # Load reference data if available
    reference_data = load_reference_data(paths)
    
    # Directory with all the driver's license images
    docs_dir = paths['docs_dir']
    print(f"Looking for license images in: {docs_dir}")
    
    # Check if docs directory exists
    if not os.path.exists(docs_dir):
        print(f"ERROR: The Documents directory does not exist at: {docs_dir}")
        print("Please verify the path and try again.")
        return
    
    # Get list of image files
    image_files = [f for f in os.listdir(docs_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.pdf'))]
    
    # Create temp directory if it doesn't exist
    temp_dir = paths['temp_dir']
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
    
    # Initialize the CSV file
    output_path = os.path.join(paths['output_dir'], 'driver_license_info.csv')
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Create the CSV file and write the header
    with open(output_path, 'w', newline='') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['Operator Name', 'Driver License Number', 'Expiration Date', 'Date of Birth'])
    
    print(f"Created CSV file at {output_path}")
    print(f"Processing {len(image_files)} license documents...")
    
    # Track stats for summary
    total = len(image_files)
    found_dl = 0
    found_exp = 0
    found_dob = 0
    
    for image_file in image_files:
        img_path = os.path.join(docs_dir, image_file)
        operator_name = os.path.splitext(image_file)[0].replace('_DriversLicense', '')
        dl_number = "Not found"
        exp_date = "Not found"
        dob = "Not found"
        
        print(f"Processing {operator_name}...")
        
        # Try to find a match in reference data
        ref_match = None
        ref_dl = None
        ref_exp = None
        ref_dob = None
        if reference_data:
            ref_match, score = find_best_match(operator_name, reference_data)
            if ref_match:
                print(f"  Found reference match: {ref_match} (score: {score:.2f})")
                ref_dl = reference_data[ref_match]['dl_number']
                ref_exp = reference_data[ref_match]['exp_date']
                ref_dob = reference_data[ref_match]['dob']
                print(f"  Reference data: DL={ref_dl}, Exp={ref_exp}, DOB={ref_dob}")
                print("  Will compare extracted data with reference (audit mode)")
        
        try:
            # All potential matches from all images
            all_dl_matches = []
            all_exp_matches = []
            all_dob_matches = []
            
            # Handle PDF conversion if needed
            if img_path.lower().endswith('.pdf'):
                try:
                    from pdf2image import convert_from_path
                    print(f"  Converting PDF to image: {img_path}")
                    pages = convert_from_path(img_path, 300)
                    converted_path = os.path.join(temp_dir, os.path.basename(img_path).replace('.pdf', '_converted.jpg'))
                    pages[0].save(converted_path, 'JPEG')
                    img_path = converted_path
                except ImportError:
                    print("  pdf2image package not found. Install it to process PDF files.")
                    print("  Skipping PDF file...")
                    continue
                except Exception as e:
                    print(f"  Error converting PDF: {e}")
                    continue
                
            # Process the image using region-based approach
            print("  Processing image by regions...")
            all_results, region_text = process_license_image(img_path, reader)
            
            print("  DEBUG: Finished processing image, starting data extraction...")
            
            # Process each region specifically for targeted data
            # DL Number Region - Focus on finding DL number pattern
            if "dl_number_region" in region_text:
                dl_text = region_text["dl_number_region"]
                print(f"  Analyzing DL region: {len(dl_text)} chars")
                print(f"  DEBUG: Starting DL pattern matching...")
                
                # Georgia-specific patterns for DL
                dl_patterns = [
                    r'(?:DL\s*NO\.?\s*)([0-9]{9})',                # "DL NO. 059392235" format
                    r'(?:GA|GEORGIA)?(?:[\s\S]*?)([0-9]{9})',      # GA format: 9 digits
                    r'(?:DRIVER.*LICENSE.*NO\.?\s*)([0-9]{9})',    # Driver License Number format
                ]
                
                for i, pattern in enumerate(dl_patterns):
                    print(f"  DEBUG: Trying DL pattern {i+1}: {pattern[:50]}...")
                    matches = re.finditer(pattern, dl_text, re.IGNORECASE)
                    for match in matches:
                        dl_num = match.group(1).strip()
                        # Clean up spaces in DL number
                        dl_num = re.sub(r'\s+', '', dl_num)
                        # Georgia licenses contain 9 digits
                        if dl_num not in all_dl_matches:
                            all_dl_matches.append(dl_num)
                            print(f"  Found potential DL: {dl_num}")
                print(f"  DEBUG: Finished DL pattern matching in region 1")
            
            # Also try the wider DL region
            if "dl_number_region2" in region_text:
                dl_text = region_text["dl_number_region2"]
                print(f"  DEBUG: Processing wider DL region...")
                
                # Extract Georgia license patterns from the text
                ga_patterns = [
                    r'([0-9]{9})'  # GA format: 9 digits
                ]
                for pattern in ga_patterns:
                    matches = re.findall(pattern, dl_text, re.IGNORECASE)
                    for match in matches:
                        clean_match = re.sub(r'[\s\-]', '', match.upper())
                        if clean_match not in all_dl_matches:
                            all_dl_matches.append(clean_match)
                            print(f"  Found GA license in wider DL region: {clean_match}")
                print(f"  DEBUG: Finished wider DL region processing")
            
            # DOB Region - Focus on finding DOB pattern
            if "dob_region" in region_text:
                dob_text = region_text["dob_region"]
                print(f"  Analyzing DOB region: {len(dob_text)} chars")
                print(f"  DEBUG: Starting DOB pattern matching...")
                
                # DOB patterns
                dob_patterns = [
                    r'(?:DOB\s*)(\d{2}\/\d{2}\/\d{4})',                         # "DOB 12/28/1989" format
                    r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                    r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{4})',
                    r'(?:3[\s\.]*DOB)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                    
                    # Generic patterns (fallback)
                    r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
                    r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{2,4})',
                    r'(?:DBD|DOB)[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                    r'(?:DBD|DOB)[\s\.]?(\d{2}\-\d{2}\-\d{4})',
                    r'8[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                    r'8[\s\.]?(\d{2}\-\d{2}\-\d{4})'
                ]
                
                for pattern in dob_patterns:
                    matches = re.finditer(pattern, dob_text, re.IGNORECASE)
                    for match in matches:
                        dob_val = match.group(1).strip()
                        if dob_val not in all_dob_matches:
                            all_dob_matches.append(dob_val)
                            print(f"  Found potential DOB in DOB region: {dob_val}")
                print(f"  DEBUG: Finished DOB pattern matching")
            
            # Expiration Date Region
            if "exp_date_region" in region_text:
                exp_text = region_text["exp_date_region"]
                print(f"  Analyzing EXP region: {len(exp_text)} chars")
                print(f"  DEBUG: Starting EXP pattern matching...")
                        
                # Expiration date patterns
                exp_patterns = [
                    r'(?:EXP\s*)(\d{2}\/\d{2}\/\d{4})',                         # "EXP 12/28/2027" format
                    r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                    r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{4})',
                    r'(?:4[a-d][\s\.]*EXP)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                    r'(\d{2}\/\d{2}\/20\d{2})',  # GA date format
                    
                    # Generic patterns (fallback)
                    r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
                    r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\/\d{2,4})',
                    r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{2,4})',
                    r'(?:VALID|EXP)(?:[\s\.]*?)(?:UNTIL|THRU)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
                    r'(?:DD|EXP)[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                    r'(?:DD|EXP)[\s\.]?(\d{2}\-\d{2}\-\d{4})',
                    r'(\d{2}\-\d{2}\-20\d{2})'
                ]
                
                for pattern in exp_patterns:
                    matches = re.finditer(pattern, exp_text, re.IGNORECASE)
                    for match in matches:
                        exp = match.group(1).strip()
                        if exp not in all_exp_matches:
                            all_exp_matches.append(exp)
                            print(f"  Found potential exp date in EXP region: {exp}")
                print(f"  DEBUG: Finished EXP pattern matching")
            
            # Also check the full text - combine all region texts
            print(f"  DEBUG: Starting full text processing...")
            full_text = " ".join(region_text.values())
            print(f"  DEBUG: Full text length: {len(full_text)} chars")
            
            # Define patterns for extraction - Updated for Georgia format
            dl_patterns = [
                # Georgia-specific patterns (prioritized)
                r'(?:DL\s*NO\.?\s*)([0-9]{9})',                # "DL NO. 059392235" format
                r'(?:DL\.?N\.?|DLN)(?:[\s#:.]*?)([0-9]{9})',   # GA format: 9 digits
                r'(?:DRIVER|DRIVERS|DRIVER\'S)(?:[\s#:.]*?)(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{9})',
                r'(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{9})',
                r'([0-9]{9})',                         # GA DL pattern
                
                # Generic patterns (fallback)
                r'DL(?:[\s#:.]*?)([0-9]{7,14})',
                r'(?:DRIVER|DRIVERS|DRIVER\'S)(?:[\s#:.]*?)(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,14})',
                r'(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,14})',
                r'(?:DL|LICENSE)(?:[\s#:.]*?)(\d{7,14})',
                r'(?:DL|LICENSE)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,14})',
                r'(?:ID|IDENTIFICATION)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,14})'
            ]
            
            exp_patterns = [
                # Georgia-specific patterns (prioritized)
                r'(?:EXP\s*)(\d{2}\/\d{2}\/\d{4})',                         # "EXP 12/28/2027" format
                r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{4})',
                r'(?:4[a-d][\s\.]*EXP)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                r'(\d{2}\/\d{2}\/20\d{2})',  # GA date format
                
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
                # Georgia-specific patterns (prioritized)
                r'(?:DOB\s*)(\d{2}\/\d{2}\/\d{4})',                         # "DOB 12/28/1989" format
                r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{4})',
                r'(?:3[\s\.]*DOB)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',
                
                # Generic patterns (fallback)
                r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
                r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{2,4})',
                r'(?:DBD|DOB)[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                r'(?:DBD|DOB)[\s\.]?(\d{2}\-\d{2}\-\d{4})',
                r'8[\s\.]?(\d{2}\/\d{2}\/\d{4})',
                r'8[\s\.]?(\d{2}\-\d{2}\-\d{4})'
            ]
            
            # Extract matches from full text
            for pattern in dl_patterns:
                matches = re.finditer(pattern, full_text, re.IGNORECASE)
                for match in matches:
                    dl_num = match.group(1).strip()
                    # Clean up spaces in DL number
                    dl_num = re.sub(r'\s+', '', dl_num)
                    # Georgia licenses contain 9 digits
                    if dl_num not in all_dl_matches:
                        all_dl_matches.append(dl_num)
                        print(f"  Found potential DL: {dl_num}")
            
            for pattern in exp_patterns:
                matches = re.finditer(pattern, full_text, re.IGNORECASE)
                for match in matches:
                    exp = match.group(1).strip()
                    if exp not in all_exp_matches:
                        all_exp_matches.append(exp)
                        print(f"  Found potential exp date: {exp}")
            
            for pattern in dob_patterns:
                matches = re.finditer(pattern, full_text, re.IGNORECASE)
                for match in matches:
                    dob_val = match.group(1).strip()
                    if dob_val not in all_dob_matches:
                        all_dob_matches.append(dob_val)
                        print(f"  Found potential DOB: {dob_val}")
            
            # For Georgia licenses: filter to valid GA format (9 digits)
            valid_dl_matches = []
            for dl in all_dl_matches:
                # Clean up separators but keep digits
                clean_dl = re.sub(r'[\s\-]', '', dl)
                # Check if it's valid GA format: 9 digits
                if is_valid_ga_dl(clean_dl):
                    valid_dl_matches.append(clean_dl)
                    print(f"  Valid GA license: {clean_dl}")
                elif len(clean_dl) >= 9:  # Still keep reasonably long numeric strings as backups
                    valid_dl_matches.append(clean_dl)
                    print(f"  Potential license (non-standard length): {clean_dl}")
            
            # Use valid GA licenses if found
            if valid_dl_matches:
                all_dl_matches = valid_dl_matches
                print(f"  Found {len(valid_dl_matches)} valid GA license numbers")
                
                # Compare with reference data if available
                if ref_match:
                    ref_dl_clean = re.sub(r'[\s\-]', '', ref_dl) if ref_dl else ''
                    
                    # Now we'll prioritize our extracted data but report on matches/mismatches
                    # Set our best extracted DL as the primary value
                    if valid_dl_matches:
                        # First check if any match the reference data
                        match_found = False
                        for extracted_dl in valid_dl_matches:
                            if extracted_dl == ref_dl_clean:
                                print(f"  AUDIT: Extracted DL {extracted_dl} MATCHES reference {ref_dl}")
                                dl_number = extracted_dl  # Use the matching DL number
                                match_found = True
                                break
                        
                        # If no match found, use the first one
                        if not match_found:
                            dl_number = valid_dl_matches[0]
                            print(f"  AUDIT: Extracted DL {dl_number} DIFFERS from reference {ref_dl}")
                            # Check if the reference is even valid GA format
                            if ref_dl and not is_valid_ga_dl(ref_dl_clean):
                                print(f"  AUDIT WARNING: Reference DL '{ref_dl}' is not a valid GA format (9 digits)")
                    
                    # Handle expiration dates - compare but use extracted when available
                    if all_exp_matches:
                        # First check if any match the reference data
                        exp_match = False
                        for extracted_exp in all_exp_matches:
                            norm_extracted = extracted_exp.replace('/', '-')
                            norm_ref = ref_exp.replace('/', '-')
                            if norm_extracted == norm_ref:
                                print(f"  AUDIT: Exp date {extracted_exp} MATCHES reference {ref_exp}")
                                exp_date = extracted_exp  # Use the matching expiration date
                                exp_match = True
                                break
                        
                        # If no match found, use the first one
                        if not exp_match:
                            exp_date = all_exp_matches[0]
                            print(f"  AUDIT: Exp date {exp_date} DIFFERS from reference {ref_exp}")
                    
                    # Handle DOB - compare but use extracted when available
                    if all_dob_matches:
                        # First check if any match the reference data
                        dob_match = False
                        for extracted_dob in all_dob_matches:
                            norm_extracted = extracted_dob.replace('/', '-')
                            norm_ref = ref_dob.replace('/', '-')
                            if norm_extracted == norm_ref:
                                print(f"  AUDIT: DOB {extracted_dob} MATCHES reference {ref_dob}")
                                dob = extracted_dob  # Use the matching DOB
                                dob_match = True
                                break
                        
                        # If no match found, use the first one
                        if not dob_match:
                            dob = all_dob_matches[0]
                            print(f"  AUDIT: DOB {dob} DIFFERS from reference {ref_dob}")
                
            # Use OCR results - this is now our primary source
            if all_dl_matches and dl_number == "Not found":
                dl_number = all_dl_matches[0]
                print(f"  Using extracted DL: {dl_number}")
                
            if all_exp_matches and exp_date == "Not found":
                exp_date = all_exp_matches[0]
                print(f"  Using extracted exp date: {exp_date}")
                
            if all_dob_matches and dob == "Not found":
                dob = all_dob_matches[0]
                print(f"  Using extracted DOB: {dob}")
        
        except Exception as e:
            print(f"Error processing {img_path}: {e}")
        
        # Update the stats
        if dl_number != "Not found":
            found_dl += 1
        if exp_date != "Not found":
            found_exp += 1
        if dob != "Not found":
            found_dob += 1
            
        # Save this result to CSV immediately
        with open(output_path, 'a', newline='') as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow([operator_name, dl_number, exp_date, dob])
        print(f"  Result saved to CSV: {operator_name}, {dl_number}, {exp_date}, {dob}")
    
    # Clean up temporary directory
    if os.path.exists(temp_dir):
        try:
            shutil.rmtree(temp_dir)
        except Exception as e:
            print(f"Could not remove temp directory: {e}")
    
    # Print summary
    print(f"\nResults saved to {output_path}")
    print(f"Found {found_dl} out of {total} driver's license numbers ({found_dl/total*100:.1f}%)")
    print(f"Found {found_exp} out of {total} expiration dates ({found_exp/total*100:.1f}%)")
    print(f"Found {found_dob} out of {total} dates of birth ({found_dob/total*100:.1f}%)")

def extract_dl_images():
    """Create a copy of driver's license images for manual inspection"""
    # Get project paths
    paths = get_project_paths()
    docs_dir = paths['docs_dir']
    
    # Check if docs directory exists
    if not os.path.exists(docs_dir):
        print(f"ERROR: The Documents directory does not exist at: {docs_dir}")
        print("Please verify the path and try again.")
        return
    
    # Get list of image files
    image_files = [f for f in os.listdir(docs_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.pdf'))]
    
    # Create a CSV template for manual entry
    output_dir = os.path.join(paths['data_dir'], 'output')
    os.makedirs(output_dir, exist_ok=True)
    
    with open(os.path.join(output_dir, 'driver_license_numbers_template.csv'), 'w', newline='') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['Operator Name', 'Driver License Number'])
        
        for image_file in image_files:
            operator_name = os.path.splitext(image_file)[0].replace('_DriversLicense', '')
            writer.writerow([operator_name, ''])
    
    print(f"Created template file '{os.path.join(output_dir, 'driver_license_numbers_template.csv')}'")
    print("Please manually extract driver's license numbers and fill in the template.")
    
    # Create a directory to copy files for manual inspection
    extract_dir = os.path.join(output_dir, 'dl_images')
    if os.path.exists(extract_dir):
        shutil.rmtree(extract_dir)
    os.makedirs(extract_dir)
    
    print(f"Copying driver's license images to '{extract_dir}' folder for manual inspection...")
    
    # Copy files for manual inspection
    for image_file in image_files:
        src_path = os.path.join(docs_dir, image_file)
        dst_path = os.path.join(extract_dir, image_file)
        
        try:
            shutil.copy2(src_path, dst_path)
        except Exception as e:
            print(f"Error copying {image_file}: {e}")
    
    print(f"Copied driver's license images to {extract_dir}")

def main():
    """Main function to run the extraction process"""
    if len(sys.argv) > 1 and sys.argv[1] == "--extract-images":
        extract_dl_images()
    else:
        # Check for required packages
        try:
            import easyocr
            print("EasyOCR is already installed.")
        except ImportError:
            install_dependencies()
            
        try:
            import cv2
            print("OpenCV is already installed.")
        except ImportError:
            print("Installing OpenCV...")
            import pip
            pip.main(['install', 'opencv-python'])
            print("OpenCV installed successfully.")
        
        # Check for pdf2image for PDF support
        try:
            import pdf2image
            print("pdf2image is already installed.")
        except ImportError:
            print("pdf2image is not installed. PDF files will be skipped.")
            print("To install, run: pip install pdf2image")
            print("You may also need to install poppler: https://github.com/Belval/pdf2image#windows")
        
        extract_dl_info()

if __name__ == "__main__":
    main()