#!/usr/bin/env python
# Simple test script for Abada Efeogor

import os
import zipfile
import re
import csv
import easyocr
from PIL import Image, ImageEnhance

# Load reference data
def get_reference_data():
    csv_file = 'Operator_20250619.csv'
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['LastName'].lower() == 'abada' and row['FirstName'].lower() == 'efeogor':
                print(f"Reference data: DL={row['LicenseNbr']}, Exp={row['LicenseExp']}")
                return row
    return None

# Extract and process images
def process_abada():
    # Initialize OCR
    print("Initializing EasyOCR...")
    reader = easyocr.Reader(['en'], gpu=False)
    
    # Path to zip file
    zip_path = "zip_files/Abada_Efeogor-6.17.2025.zip"
    
    # Create temp directory
    temp_dir = "temp_extract"
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
    
    # Extract and process images
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        # Get all image files
        image_files = [f for f in zip_ref.namelist() if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        print(f"Found {len(image_files)} images")
        
        for img_file in image_files:
            print(f"\nProcessing {img_file}")
            
            # Extract file
            zip_ref.extract(img_file, temp_dir)
            img_path = os.path.join(temp_dir, img_file)
            
            # Process image
            try:
                # Original image
                result = reader.readtext(img_path)
                text = " ".join([r[1] for r in result])
                print(f"Extracted text length: {len(text)}")
                
                # Try to find DL number
                dl_patterns = [
                    r'(\d{8})',  # 8 digits
                    r'DL(?:[\s#:.]*?)([A-Z0-9]{7,14})',
                    r'LICENSE(?:[\s#:.]*?)([A-Z0-9]{7,14})'
                ]
                
                for pattern in dl_patterns:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    if matches:
                        for match in matches:
                            print(f"Potential DL: {match}")
                
                # Save text to file
                with open(os.path.join(temp_dir, f"{os.path.basename(img_file)}.txt"), 'w') as f:
                    f.write(text)
            
            except Exception as e:
                print(f"Error processing image: {e}")

if __name__ == "__main__":
    ref_data = get_reference_data()
    process_abada() 