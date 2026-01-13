#!/usr/bin/env python
# Test script for Abada Efeogor's Texas driver's license

import os
import re
import sys
from PIL import Image, ImageEnhance, ImageFilter
import easyocr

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

def extract_texas_dl_info(image_path):
    """Extract Texas driver's license information using EasyOCR"""
    print(f"Processing image: {image_path}")
    
    # Initialize EasyOCR reader
    reader = easyocr.Reader(['en'], gpu=False)
    
    try:
        # Open and preprocess the image
        img = Image.open(image_path)
        processed_img = preprocess_image(img)
        processed_path = "processed_" + os.path.basename(image_path)
        processed_img.save(processed_path)
        
        # Process both original and processed images
        results_original = reader.readtext(image_path)
        results_processed = reader.readtext(processed_path)
        
        # Combine results
        result = results_original + results_processed
        
        # Concatenate all text from the image
        text = " ".join([item[1] for item in result])
        print(f"Extracted text length: {len(text)} chars")
        print(f"Extracted text: {text}")
        
        # Define patterns specific to Texas driver's licenses
        dl_patterns = [
            r'(?:4d\.?\s*DL:?)(?:[\s#:.]*?)([0-9]{7,8})',  # Texas DL format with "4d. DL:" prefix
            r'DL(?:[\s#:.]*?)([0-9]{7,8})',
            r'(?:DRIVER|DRIVERS|DRIVER\'S)(?:[\s#:.]*?)(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,8})',
            r'(?:LICENSE|LIC)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,8})',
            r'(?:DL|LICENSE)(?:[\s#:.]*?)([0-9]{7,8})',
            r'(?:CLASS|CLS)(?:[\s#:.]*?)(?:[A-Z])(?:[\s#:.]*?)([0-9]{7,8})',
            r'(?:ID|IDENTIFICATION)(?:[\s#:.]*?)(?:NO|NUM|NUMBER|#)?(?:[\s#:.]*?)([0-9]{7,8})',
            r'(\d{8})'  # Texas DL pattern (8 digits)
        ]
        
        exp_patterns = [
            r'(?:4b\.?\s*Exp:?)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',  # Texas format with "4b. Exp:" prefix
            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\/\d{2,4})',
            r'(?:EXP|EXPIRES|EXPIRATION|EXP DATE)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{2,4})',
            r'(?:VALID|EXP)(?:[\s\.]*?)(?:UNTIL|THRU)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'(?:DD|EXP)[\s\.]?(\d{2}\/\d{2}\/\d{4})',
            r'(?:DD|EXP)[\s\.]?(\d{2}\-\d{2}\-\d{4})',
            r'(\d{2}\/\d{2}\/20\d{2})',
            r'(\d{2}\-\d{2}\-20\d{2})'
        ]
        
        dob_patterns = [
            r'(?:3\.?\s*DOB:?)(?:[\s\.]*?)(\d{2}\/\d{2}\/\d{4})',  # Texas format with "3. DOB:" prefix
            r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'(?:DOB|BIRTH|BIRTHDAY|DATE OF BIRTH|BORN)(?:[\s\.]*?)(\d{2}\-\d{2}\-\d{2,4})',
            r'(?:DBD|DOB)[\s\.]?(\d{2}\/\d{2}\/\d{4})',
            r'(?:DBD|DOB)[\s\.]?(\d{2}\-\d{2}\-\d{4})',
            r'8[\s\.]?(\d{2}\/\d{2}\/\d{4})',
            r'8[\s\.]?(\d{2}\-\d{2}\-\d{4})'
        ]
        
        # Extract all potential DL numbers
        all_dl_matches = []
        for pattern in dl_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                dl_num = match.group(1).strip()
                if dl_num not in all_dl_matches:
                    all_dl_matches.append(dl_num)
                    print(f"Found potential DL: {dl_num}")
        
        # Extract all potential expiration dates
        all_exp_matches = []
        for pattern in exp_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                exp = match.group(1).strip()
                if exp not in all_exp_matches:
                    all_exp_matches.append(exp)
                    print(f"Found potential exp date: {exp}")
        
        # Extract all potential DOBs
        all_dob_matches = []
        for pattern in dob_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                dob_val = match.group(1).strip()
                if dob_val not in all_dob_matches:
                    all_dob_matches.append(dob_val)
                    print(f"Found potential DOB: {dob_val}")
        
        # Print summary of findings
        print("\nSummary of findings:")
        print(f"DL numbers found: {len(all_dl_matches)}")
        for dl in all_dl_matches:
            print(f"  - {dl}")
        
        print(f"Expiration dates found: {len(all_exp_matches)}")
        for exp in all_exp_matches:
            print(f"  - {exp}")
        
        print(f"DOBs found: {len(all_dob_matches)}")
        for dob in all_dob_matches:
            print(f"  - {dob}")
        
        # Known correct values from the image
        correct_dl = "11113222"
        correct_exp = "08/19/2030"
        correct_dob = "08/19/1956"
        
        print("\nChecking against known correct values:")
        
        # Check DL number
        dl_matched = False
        for dl in all_dl_matches:
            if dl == correct_dl:
                print(f"✓ MATCH: Found correct DL number: {dl}")
                dl_matched = True
                break
        if not dl_matched:
            print(f"✗ ERROR: Did not find correct DL number: {correct_dl}")
        
        # Check expiration date
        exp_matched = False
        for exp in all_exp_matches:
            if exp == correct_exp:
                print(f"✓ MATCH: Found correct expiration date: {exp}")
                exp_matched = True
                break
        if not exp_matched:
            print(f"✗ ERROR: Did not find correct expiration date: {correct_exp}")
        
        # Check DOB
        dob_matched = False
        for dob in all_dob_matches:
            if dob == correct_dob:
                print(f"✓ MATCH: Found correct DOB: {dob}")
                dob_matched = True
                break
        if not dob_matched:
            print(f"✗ ERROR: Did not find correct DOB: {correct_dob}")
        
        # Return the best matches (first ones found)
        return {
            "dl_numbers": all_dl_matches,
            "exp_dates": all_exp_matches,
            "dobs": all_dob_matches
        }
    
    except Exception as e:
        print(f"Error processing image: {e}")
        return {"dl_numbers": [], "exp_dates": [], "dobs": []}

def main():
    """Main function to test extraction on Abada Efeogor's driver's license"""
    if len(sys.argv) < 2:
        print("Usage: python test_abada_texas.py <image_path>")
        return
    
    image_path = sys.argv[1]
    if not os.path.exists(image_path):
        print(f"Error: Image file not found: {image_path}")
        return
    
    extract_texas_dl_info(image_path)

if __name__ == "__main__":
    main() 