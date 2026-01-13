# Script to check for missing operator files
# Import CSV data
$csvFile = "In-service Div 3 operators(Operators).csv"
$operators = Import-Csv $csvFile

Write-Host "Checking for missing operator ZIP files..." -ForegroundColor Cyan
Write-Host "Total operators in CSV: $($operators.Count)" -ForegroundColor Cyan

# Get all ZIP files
$zipFiles = Get-ChildItem -Filter "*.zip"
Write-Host "Total ZIP files found: $($zipFiles.Count)" -ForegroundColor Cyan

# Create lists to track operators
$missingOperators = @()
$extraFiles = @()
$matchedFiles = @()

# Create a lookup dictionary for ZIP files
$zipFileLookup = @{}
foreach ($zip in $zipFiles) {
    # Extract the last name and first name from the filename
    # Format is LastName_FirstName-date.zip
    if ($zip.Name -match "^(.+)_(.+)-") {
        $lastName = $matches[1]
        $firstName = $matches[2]
        
        # Create a key that combines last name and first name
        $key = "$lastName $firstName".ToLower()
        $zipFileLookup[$key] = $zip.Name
    }
}

# Check each operator in the CSV
foreach ($op in $operators) {
    $lastName = $op.LastName.Trim()
    $firstName = $op.FirstName.Trim()
    
    # Create the key to search for in the ZIP lookup
    $key = "$lastName $firstName".ToLower()
    
    # Check if we have a ZIP file for this operator
    if ($zipFileLookup.ContainsKey($key)) {
        $zipFileName = $zipFileLookup[$key]
        $matchedFiles += [PSCustomObject]@{
            OperatorId = $op.Operator
            Name = "$lastName, $firstName"
            ZipFile = $zipFileName
            Status = "MATCHED"
        }
        
        # Remove this entry from the lookup to track unmatched ZIP files
        $zipFileLookup.Remove($key)
    }
    else {
        $missingOperators += [PSCustomObject]@{
            OperatorId = $op.Operator
            Name = "$lastName, $firstName"
            ZipFile = "MISSING"
            Status = "NOT FOUND"
        }
    }
}

# Any remaining entries in the ZIP file lookup are extra files
foreach ($key in $zipFileLookup.Keys) {
    $zipFileName = $zipFileLookup[$key]
    $extraFiles += [PSCustomObject]@{
        OperatorId = "N/A"
        Name = $key
        ZipFile = $zipFileName
        Status = "EXTRA FILE - Not in CSV"
    }
}

# Display results
Write-Host "`nOperators missing ZIP files: $($missingOperators.Count)" -ForegroundColor Yellow
if ($missingOperators.Count -gt 0) {
    $missingOperators | Format-Table -AutoSize
}

Write-Host "Extra ZIP files not matching any operator: $($extraFiles.Count)" -ForegroundColor Yellow
if ($extraFiles.Count -gt 0) {
    $extraFiles | Format-Table -AutoSize
}

Write-Host "Matched operators with ZIP files: $($matchedFiles.Count)" -ForegroundColor Green

# Export results to CSVs for review
$missingOperators | Export-Csv -Path "missing_operators.csv" -NoTypeInformation
$extraFiles | Export-Csv -Path "extra_files.csv" -NoTypeInformation
$matchedFiles | Export-Csv -Path "matched_files.csv" -NoTypeInformation

Write-Host "`nReports have been saved to:"
Write-Host "  - missing_operators.csv"
Write-Host "  - extra_files.csv"
Write-Host "  - matched_files.csv" 