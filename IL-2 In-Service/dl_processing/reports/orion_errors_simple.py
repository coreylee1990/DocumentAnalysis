#!/usr/bin/env python
# Simple script to manually extract Orion errors from the data we already have

def generate_orion_errors_summary():
    """Generate a simple text summary of operators where Orion is wrong"""
    print("Generating summary of Orion errors...")
    
    # Manually define the Orion errors based on the data we've seen
    orion_errors = [
        {
            'Operator Name': 'Behre Henok',
            'Type': 'Expiration Date',
            'AI Value': '12/02/2032',
            'Orion Value': '12/02/2031'
        },
        {
            'Operator Name': 'Johnson Tranisha',
            'Type': 'Expiration Date',
            'AI Value': '09/23/2030',
            'Orion Value': '09/29/2030'
        },
        {
            'Operator Name': 'Ubawike Raphels',
            'Type': 'Expiration Date',
            'AI Value': '10/01/2032',
            'Orion Value': '10/02/2032'
        },
        {
            'Operator Name': 'Haney Natalie Nicole',
            'Type': 'License Number',
            'AI Value': '33514454',
            'Orion Value': '35514454',
            'Similarity': '87.5%'
        },
        {
            'Operator Name': 'Paskalev Miroslav',
            'Type': 'License Number',
            'AI Value': '43497106',
            'Orion Value': '04497106',
            'Similarity': '75.0%'
        }
    ]
    
    # Write summary to text file
    with open('../data/orion_errors_summary.txt', 'w') as f:
        f.write("SUMMARY OF OPERATORS WHERE ORION DATA IS INCORRECT\n")
        f.write("==================================================\n\n")
        
        if not orion_errors:
            f.write("No Orion errors found in the data.\n")
        else:
            f.write(f"Total Orion errors found: {len(orion_errors)}\n\n")
            
            for i, error in enumerate(orion_errors, 1):
                f.write(f"{i}. Operator: {error['Operator Name']}\n")
                f.write(f"   Error Type: {error['Type']}\n")
                f.write(f"   AI Value: {error['AI Value']}\n")
                f.write(f"   Orion Value: {error['Orion Value']}\n")
                if 'Similarity' in error:
                    f.write(f"   Similarity: {error['Similarity']}\n")
                f.write("\n")
    
    print(f"Summary saved to ../data/orion_errors_summary.txt")

if __name__ == "__main__":
    try:
        generate_orion_errors_summary()
        print("\nScript completed successfully!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc() 